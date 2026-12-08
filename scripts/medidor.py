#!/usr/bin/env python3
"""Medidor de dak-relevo-chat (hooks UserPromptSubmit y PostToolUse de Claude Code).

En cada mensaje mide en silencio cuánto pesa el chat leyendo su transcript (solo lo
nuevo desde la vez anterior: no tarda aunque el chat sea enorme). Mientras no
convenga cambiar no imprime nada (cero costo).

No pregunta en un punto fijo. Pregunta en el MOMENTO justo, y solo si de verdad conviene:
- Conviene: cambiar ahorra mucho (cada respuesta lee bastante más que un chat nuevo).
- Momento justo: acabas de cerrar algo, cambias de tema, o vuelves después de un rato.
  Nunca a media tarea ni cuando contestas algo corto («sí», «dale») a lo que va.
- Quien decide al final es Claude, que ve la conversación: el medidor solo le avisa que
  ahora PODRÍA ser buen momento, con los números.
- Si dices «ahora no», se respeta: no vuelve a preguntar hasta que algo cambie de verdad
  (el chat creció bastante desde ahí, o Claude Code ya lo resumió solo), y cada «no»
  pide más cambio. Si decides quedarte pasados los 400 mil, no te persigue.
- Aprende de ti entre chats: cada «ahora no» lo hace más paciente; cada «sí», menos.

Solo lee archivos locales; no usa red. Ante cualquier error se queda callado (nunca
estorba a Claude Code).
"""
import os
import re
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402

SI = re.compile(r"^(si|sip|simon|va|vale|dale|ok|okay|okey|claro|hazlo|pasalo|adelante|sale|yes)\b")
NO = re.compile(r"^(no|nop|nel|ahorita no|ahora no|todavia no|aun no|despues|luego|mas tarde|sigamos aqui|aqui sigo)\b")
# Frases con las que la gente abre algo nuevo (cambio de tema o de tarea).
TEMA_NUEVO = re.compile(
    r"^(ahora|ahorita|oye|otra cosa|otra pregunta|cambiando de tema|cambio de tema|por cierto|aparte|"
    r"nuevo|nueva|siguiente|lo siguiente|pasemos|vamos con|ya que|tambien quiero|tambien necesito|"
    r"(listo|perfecto|genial|bien|bueno|ok|va|gracias)\s+(ahora|oye|otra|y ahora|pasemos|vamos))\b")
# Lo que suele decir Claude cuando cerró algo.
CIERRE = re.compile(r"(100 ?%|\blisto\b|\bquedo\b|\bquedaron\b|\btermine\b|\bterminado\b|\bpublicad[oa]s?\b|"
                    r"\bya esta\b|\bhecho\b|\bdesplegad[oa]\b|\ben produccion\b|\bcommit\b)")
PAUSA_MIN = 20          # volver después de este rato = buen momento (empiezas otra sesión de trabajo)
AHORRO_MIN = 80_000     # cambiar tiene que ahorrar al menos esto por respuesta
CASI = 0.93             # a media tarea solo avisa si Claude Code está a punto de resumirlo
URGENTE = 0.88          # cerca del resumen automático: basta con que no sea una respuesta corta


def _limpio(texto):
    t = unicodedata.normalize("NFKD", (texto or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9% ]", " ", t)).strip()


def clasificar(texto):
    """'si' / 'no' / None para la respuesta de la persona a una oferta de relevo."""
    t = _limpio(texto)
    if not t:
        return None
    if NO.match(t) or "ahora no" in t:
        return "no"
    if SI.match(t) or "relevo" in t or "chat nuevo" in t:
        return "si"
    return None


def pide_relevo(texto):
    t = _limpio(texto)
    return "relevo" in t or "chat nuevo" in t or "cambiemos de chat" in t


def ultimo_de_claude(ruta):
    """Lo último que le escribió Claude a la persona (para saber si acaba de cerrar algo)."""
    texto = ""
    for _, j in comun.leer_cola(ruta, maximo_bytes=250_000):
        t = comun._textos_de_claude(j)
        if t.strip():
            texto = t
    return texto


def momento(prompt, est, ruta, ahora):
    """(¿es buen momento?, por qué, ¿es solo una respuesta corta a lo que va?)."""
    t = _limpio(prompt)
    corta = len(t.split()) <= 3 or clasificar(prompt) is not None
    previo = est.get("ultimo_msg")
    if previo and ahora - previo >= PAUSA_MIN * 60:
        return True, f"la persona vuelve después de {round((ahora - previo) / 60)} min (empieza otra tanda de trabajo)", corta
    if corta:
        return False, "", True
    if TEMA_NUEVO.match(t):
        return True, "la persona abre algo nuevo (cambio de tema o de tarea)", False
    if CIERRE.search(_limpio(ultimo_de_claude(ruta)[-600:])):
        return True, "tu última respuesta cerró algo y la persona pide otra cosa", False
    return False, "", False


def bloqueado(est, actual, comp):
    """¿Dijo «ahora no» en este chat y todavía no ha cambiado nada importante? (respeta su decisión)."""
    n = int(est.get("rechazos", 0))
    if not n:
        return False
    if comp - int(est.get("rechazo_comp", 0)) >= 2 ** (n - 1):
        return False  # Claude Code ya lo resumió solo desde que dijo que no (1, luego 2, luego 4 veces): eso sí cambió
    en = int(est.get("rechazo_en", 0))
    falta = max(AHORRO_MIN, 0.25 * en) * (2 ** (n - 1))
    return actual < en + falta


def main():
    entrada = comun.leer_entrada_hook()
    ruta = entrada.get("transcript_path")
    sesion = entrada.get("session_id") or "sin-id"
    carpeta = entrada.get("cwd") or os.getcwd()
    # Corre cuando la persona escribe (UserPromptSubmit) y después de cada paso de Claude (PostToolUse):
    # una sola tarea larga puede subir 100 mil tokens y resumirse antes del siguiente mensaje.
    evento = entrada.get("hook_event_name") or "UserPromptSubmit"
    durante = evento == "PostToolUse"
    if durante and entrada.get("agent_id"):
        return  # pasos de un subagente: no son el chat principal
    if not ruta or not os.path.exists(ruta):
        return
    if not durante:
        comun.recordar_carpeta(carpeta, sesion, ruta)

    cfg = comun.leer_config()
    if cfg.get("medidor") is False:  # la persona lo apagó
        return

    ahora = time.time()
    est = comun.estado_sesion(sesion)
    m = comun.medir_incremental(ruta, est.get("m"))
    est["m"] = m
    inicial, actual, comp = m.get("inicial"), m.get("actual"), m.get("comp", 0)
    prompt = entrada.get("prompt") or ""  # a media tarea no hay mensaje de la persona
    bueno, porque, corta = (False, "", False) if durante else momento(prompt, est, ruta, ahora)
    if not durante:
        est["ultimo_msg"] = ahora
    if not inicial or not actual:
        comun.guardar_estado_sesion(sesion, est)
        return

    # Con cuánto arranca un chat nuevo DE ESTA CUENTA (cambia mucho según conectores y herramientas).
    base = m.get("base") or inicial
    tope, _fuente = comun.compacta_en(m, cfg)
    if m.get("auto_win") or m.get("pre_comp"):
        comun.recordar_compacta_en(m.get("auto_win") or m.get("pre_comp"))
    lleno = actual / tope
    veces = actual / base
    aprendido = cfg.get("aprendido") if isinstance(cfg.get("aprendido"), dict) else {}
    paciencia = int(aprendido.get("paciencia", 0))  # sube con cada «ahora no», baja con cada «sí»
    veces_min = float(cfg.get("aviso_1_veces") or comun.AVISO_1_VECES) + 0.2 * paciencia
    conviene = (actual - base >= max(comun.MIN_CRECIMIENTO, AHORRO_MIN) and actual >= comun.MIN_ACTUAL
                and veces >= veces_min)
    urgente = lleno >= URGENTE

    # ¿Contesta a una oferta? Aprende (una vez por oferta) y ya.
    if not durante:
        oferta, contesta = comun.oferta_ultima(ruta, prompt)
        respuesta = clasificar(prompt) if contesta else None
        if contesta and not respuesta and prompt.strip() and not pide_relevo(prompt):
            respuesta = "no"  # la ignoró y siguió con lo suyo: decidió quedarse aquí, igual que «ahora no»
        if respuesta:
            comun.guardar_estado_sesion(sesion, est)
            comun.aprender(sesion, respuesta, oferta)
            return
        if pide_relevo(prompt):  # lo pidió por su cuenta: no hace falta ofrecerlo
            comun.guardar_estado_sesion(sesion, est)
            return
    else:
        oferta = None

    if not conviene or bloqueado(est, actual, comp):
        comun.guardar_estado_sesion(sesion, est)
        return

    # No repetir: después de sugerirlo, espera a que el chat crezca o se resuma antes de volver a sugerir.
    sug = est.get("sugerido") or {}
    repetido = sug.get("comp") == comp and actual < int(sug.get("en", 0)) + max(60_000, 0.2 * int(sug.get("en", 0)))

    dato = (f"Cada respuesta vuelve a leer {comun.miles(actual)} tokens; uno nuevo de esta cuenta arrancaría con "
            f"{comun.miles(base)} ({veces:.1f} veces menos). Claude Code lo resume solo cerca de "
            f"{comun.miles(tope)} y va al {round(lleno * 100)} %")
    if comp:
        dato += (f". Ya se resumió solo {comp} {'vez' if comp == 1 else 'veces'} (cada resumen automático pierde "
                 "detalle)")
    n = int(est.get("rechazos", 0))
    historia = ""
    if n:
        cambio = ("desde entonces Claude Code ya lo resumió solo" if comp > int(est.get("rechazo_comp", 0))
                  else f"desde entonces creció de {comun.miles(est.get('rechazo_en'))} a {comun.miles(actual)}")
        historia = (f" Ya dijo «ahora no» {n} {'vez' if n == 1 else 'veces'} en este chat; {cambio}. Si lo ofreces, "
                    "dilo así (qué cambió), sin insistir.")

    if durante:
        # A media tarea no se pregunta nada: solo si está a punto de resumirse, y una vez por ciclo.
        if lleno < CASI or est.get("casi_dicho") == comp:
            comun.guardar_estado_sesion(sesion, est)
            return
        est["casi_dicho"] = comp
        comun.guardar_estado_sesion(sesion, est)
        comun.decir_al_hook(
            evento,
            f"[medidor dak-relevo-chat] {dato}: está a punto de resumirse solo. No sueltes la tarea. Si llegas a un "
            "punto limpio antes, al cerrarlo ofrece el relevo con la skill dak-relevo-chat (línea que empiece con 🔄). "
            "Si no, sigue: el resumen automático no rompe nada, solo pierde detalle; anota en el archivo de estado lo "
            "que no se debe perder." + historia)
        return

    if repetido or not (bueno or (urgente and not corta)):
        comun.guardar_estado_sesion(sesion, est)
        return
    if not porque:
        porque = "está por resumirse solo y la persona pide algo nuevo"
    ya = oferta is not None and oferta >= max(os.path.getsize(ruta) - 150_000, 0)
    est["sugerido"] = {"en": actual, "comp": comp}
    comun.guardar_estado_sesion(sesion, est)
    if ya:
        return  # Claude ya lo ofreció hace poco por su cuenta
    comun.decir_al_hook(
        evento,
        f"[medidor dak-relevo-chat] Podría ser buen momento para ofrecer el relevo: {porque}. {dato}.{historia} "
        "TÚ decides con lo que ves en la conversación: si de verdad es un corte (lo que pide es otra cosa, o lo de "
        "antes ya quedó), atiende su mensaje y al final ofrécelo con la skill dak-relevo-chat; si lo que pide sigue "
        "siendo la misma tarea o está a media idea, NO lo ofrezcas y no digas nada (el medidor vuelve a mirar en el "
        "siguiente buen momento). Para ofrecerlo: UNA línea que empiece con 🔄 (la marca es obligatoria), con los "
        "números y por qué ahora, p. ej. «🔄 Cerramos X y vas con otra cosa. Este chat ya lee ~X tokens por "
        "respuesta y uno nuevo ~Y. ¿Lo paso a un chat nuevo?». Si tienes botones, «Sí, pásalo a un chat nuevo» / "
        "«Ahora no» (si elige «Ahora no» con un botón, corre `relevo.py respuesta no` de la skill para que lo "
        "respete y aprenda). Si no es momento, no lo menciones."
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
