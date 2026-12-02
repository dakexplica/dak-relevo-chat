#!/usr/bin/env python3
"""Medidor de dak-relevo-chat (hook UserPromptSubmit de Claude Code).

En cada mensaje mide en silencio cuánto pesa el chat leyendo su transcript (solo lo
nuevo desde la vez anterior: no tarda aunque el chat sea enorme). Mientras no
convenga cambiar no imprime nada (cero costo). Cuando cruza un nivel, mete una línea
en el contexto para que Claude ofrezca el relevo al cerrar lo que está haciendo.

- El aviso queda PENDIENTE hasta que Claude de verdad lo ofrece (su texto lleva la
  marca 🔄). Si se le pasó, en el siguiente mensaje se lo recuerda (corto).
- Aprende de la persona: si contesta «ahora no» a la oferta, la próxima vez espera
  más; si dice que sí, sabe que iba bien. (Si contesta con botones, lo registra
  `relevo.py respuesta`.)

Niveles: ver comun.py (AVISO_1_PCT, AVISO_1_VECES, AVISO_2_PCT) y la config en
~/.dakexplica/dak-relevo-chat.json. Solo lee archivos locales; no usa red. Ante
cualquier error se queda callado (nunca estorba a Claude Code).
"""
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun  # noqa: E402

SI = re.compile(r"^(si|sip|simon|va|vale|dale|ok|okay|okey|claro|hazlo|pasalo|adelante|sale|yes)\b")
NO = re.compile(r"^(no|nop|nel|ahorita no|ahora no|todavia no|aun no|despues|luego|mas tarde|sigamos aqui|aqui sigo)\b")


def _limpio(texto):
    t = unicodedata.normalize("NFKD", (texto or "").lower()).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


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


def main():
    entrada = comun.leer_entrada_hook()
    ruta = entrada.get("transcript_path")
    sesion = entrada.get("session_id") or "sin-id"
    carpeta = entrada.get("cwd") or os.getcwd()
    if not ruta or not os.path.exists(ruta):
        return
    comun.recordar_carpeta(carpeta, sesion, ruta)

    cfg = comun.leer_config()
    if cfg.get("medidor") is False:  # la persona lo apagó
        return

    est = comun.estado_sesion(sesion)
    m = comun.medir_incremental(ruta, est.get("m"))
    est["m"] = m
    inicial, actual, comp = m.get("inicial"), m.get("actual"), m.get("comp", 0)
    if not inicial or not actual:
        comun.guardar_estado_sesion(sesion, est)
        return
    crecimiento = max(actual - inicial, 0)
    cabe = comun.ventana(m.get("maximo"), cfg)
    lleno = actual / cabe
    # Cuántas veces más cuesta cada mensaje aquí que en un chat nuevo DE ESTA CUENTA
    # (la base cambia mucho según los conectores y herramientas de cada quien).
    veces = actual / inicial
    aprendido = cfg.get("aprendido") if isinstance(cfg.get("aprendido"), dict) else {}
    paciencia = int(aprendido.get("paciencia", 0))  # sube con cada «ahora no», baja con cada «sí»
    p1 = min(float(cfg.get("aviso_1_pct") or comun.AVISO_1_PCT) + 0.08 * paciencia, 0.78)
    v1 = float(cfg.get("aviso_1_veces") or comun.AVISO_1_VECES) + 0.5 * paciencia
    p2 = float(cfg.get("aviso_2_pct") or comun.AVISO_2_PCT)
    trabajo = crecimiento >= comun.MIN_CRECIMIENTO and actual >= comun.MIN_ACTUAL
    nivel = 0
    if (trabajo and veces >= v1 and lleno >= p1) or comp >= 1:
        nivel = 1  # ya conviene: cambiar ahorra de verdad y el chat va avanzado
    if (trabajo and lleno >= p2) or comp >= 2:
        nivel = 2  # tope: está por compactarse (resumirse solo y perder detalle)

    prompt = entrada.get("prompt") or ""
    oferta, contesta = comun.oferta_ultima(ruta, prompt)
    respuesta = clasificar(prompt) if contesta else None

    # Contestó a la oferta escribiendo: aprende (una vez por oferta) y ya no recuerda nada.
    if respuesta:
        comun.guardar_estado_sesion(sesion, est)
        comun.aprender(sesion, respuesta, oferta)
        est = comun.estado_sesion(sesion)
        est["ofrecido"] = True
        est["nivel"] = max(est.get("nivel", 0), nivel)
        comun.guardar_estado_sesion(sesion, est)
        return
    if pide_relevo(prompt):  # lo pidió por su cuenta: no hace falta ofrecerlo
        est["ofrecido"] = True
        est["nivel"] = max(est.get("nivel", 0), nivel)
        comun.guardar_estado_sesion(sesion, est)
        return

    avisado = est.get("nivel", 0)
    tam = os.path.getsize(ruta)
    if nivel > avisado:
        # Si Claude ya lo ofreció hace poco por su cuenta, no se repite.
        ya = oferta is not None and oferta >= max(tam - 150_000, 0)
        est.update({"nivel": nivel, "ofrecido": ya, "desde": tam})
        comun.guardar_estado_sesion(sesion, est)
        if ya:
            return
        if comp:
            dato = (f"se ha compactado {comp} {'vez' if comp == 1 else 'veces'} "
                    f"(cada respuesta vuelve a leer {comun.miles(actual)} tokens; uno nuevo de esta cuenta "
                    f"arrancaría con {comun.miles(inicial)})")
        else:
            dato = (f"está {round(lleno * 100)} % lleno ({comun.miles(actual)} de {comun.miles(cabe)}): "
                    f"cada respuesta vuelve a leer {comun.miles(actual)} tokens y uno nuevo de esta cuenta arrancaría con "
                    f"{comun.miles(inicial)}, o sea {veces:.1f} veces menos")
        fuerza = ("Ya está muy lleno y pronto se va a compactar (resumir solo y perder detalle): ofrécelo en "
                  "cuanto cierres lo que estás haciendo, explicando en una línea que aquí cada mensaje gasta "
                  "varias veces más tokens que en un chat nuevo. " if nivel == 2 else "")
        comun.decir_al_hook(
            "UserPromptSubmit",
            f"[medidor dak-relevo-chat] Este chat ya {dato}. {fuerza}"
            "Con criterio: no cortes lo que estás haciendo, y si lo que sigue es parte de la MISMA tarea "
            "(y aún cabe), espera a terminarla: un relevo por fase, no varios para el mismo tema. Cuando "
            "cierres una tarea o fase (o la persona cambie de tema), ofrece el relevo con la skill dak-relevo-chat en UNA línea que empiece con 🔄 "
            "(la marca es obligatoria: así el medidor sabe que ya lo ofreciste). Si tienes una "
            "herramienta de botones o de cierre de turno con botones, úsala: «🔄 Este chat ya está pesado "
            "(cada respuesta vuelve a leer ~X tokens; uno nuevo arranca con ~Y). ¿Lo paso a un chat nuevo?» "
            "con «Sí, pásalo a un chat nuevo» / «Ahora no» (si elige «Ahora no» con un botón, corre "
            "`relevo.py respuesta no` de la skill para que aprenda). Di los números: es lo que convence. "
            "Una sola vez por aviso."
        )
        return

    if avisado and not est.get("ofrecido"):
        if comun.ya_ofrecido(ruta, est.get("desde", 0)):
            est["ofrecido"] = True
            comun.guardar_estado_sesion(sesion, est)
            return
        comun.guardar_estado_sesion(sesion, est)
        comun.decir_al_hook(
            "UserPromptSubmit",
            "[medidor dak-relevo-chat] Sigue pendiente ofrecer el relevo (no se ha ofrecido). "
            f"Cada respuesta vuelve a leer {comun.miles(actual)} tokens. Si esta respuesta cierra algo, "
            "termina con la línea 🔄 (o los botones) ofreciéndolo; si estás a media tarea, al acabarla."
        )
        return
    comun.guardar_estado_sesion(sesion, est)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
