#!/usr/bin/env python3
"""Herramienta de dak-relevo-chat. Uso:

  python3 relevo.py paso0               ¿Está todo? (Python, medidor, arranque automático)
  python3 relevo.py instalar            Instala los 2 avisos automáticos (con respaldo de settings.json)
  python3 relevo.py desinstalar         Los quita (con respaldo)
  python3 relevo.py preparar [carpeta]  Guarda la nota anterior en el historial y dice dónde va la nueva
  python3 relevo.py ruta [carpeta]      Solo dice dónde está la nota de este proyecto (no toca nada)
  python3 relevo.py peso [carpeta]      Cuánto pesa el chat actual y con cuánto arrancaría uno nuevo
  python3 relevo.py historial [carpeta] La nota actual y las anteriores de este proyecto (hasta 10)
  python3 relevo.py respuesta si|no [carpeta]  Lo que contestó a la oferta con botones (para que aprenda)

En Windows, si «python3» no existe, usa «python» o «py». Solo biblioteca estándar; no usa red
(salvo el aviso de versión nueva: una consulta a GitHub al día como mucho, y se calla sin internet).
"""
import json
import os
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import comun  # noqa: E402

import atexit as _atexit


def _aviso_version():
    """Al terminar, revisa en silencio si hay versión nueva de la skill (máx. 1 vez al día)."""
    try:
        import importlib.util, os as _os
        ruta = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "version.py")
        spec = importlib.util.spec_from_file_location("dak_version", ruta)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        modulo.avisar()
    except Exception:
        pass


_atexit.register(_aviso_version)


SETTINGS = os.path.join(comun.CLAUDE, "settings.json")
HOOKS = {
    "UserPromptSubmit": os.path.join(AQUI, "medidor.py"),
    "PostToolUse": os.path.join(AQUI, "medidor.py"),
    "SessionStart": os.path.join(AQUI, "al_abrir.py"),
}
NOMBRES = {"UserPromptSubmit": "Medidor (te avisa cuando el chat ya pesa)",
           "PostToolUse": "Medidor durante el trabajo (por si una sola tarea larga lo llena antes de que escribas)",
           "SessionStart": "Arranque automático (el chat nuevo recoge la nota solo)"}


def _comando(script):
    """La línea que corre Claude Code. En Windows, con la ruta exacta de este Python (ahí «python3»
    suele no existir o abrir la tienda) y con «/» para que funcione en cualquier consola."""
    if os.name == "nt":
        return '"{}" "{}"'.format(sys.executable.replace("\\", "/"), script.replace("\\", "/"))
    return f'python3 "{script}"'


def _leer_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            datos = json.load(f)
    except FileNotFoundError:
        return {}
    if not isinstance(datos, dict):
        raise ValueError("settings.json no es un objeto")
    return datos


def _instalado(settings, evento, script):
    nombre = os.path.basename(script)
    hooks = settings.get("hooks") if isinstance(settings.get("hooks"), dict) else {}
    for grupo in hooks.get(evento) or []:
        for h in (grupo.get("hooks") or []) if isinstance(grupo, dict) else []:
            cmd = h.get("command", "") if isinstance(h, dict) else ""
            if "dak-relevo-chat" in cmd and nombre in cmd:
                return cmd
    return None


def _respaldo():
    if not os.path.exists(SETTINGS):
        return None
    copia = SETTINGS + f".respaldo-dak-relevo-chat-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copy2(SETTINGS, copia)
    # Solo los 3 respaldos más nuevos de esta skill (los demás de la persona no se tocan).
    carpeta = os.path.dirname(SETTINGS)
    mios = sorted(n for n in os.listdir(carpeta) if n.startswith("settings.json.respaldo-dak-relevo-chat-"))
    for viejo in mios[:-3]:
        try:
            os.remove(os.path.join(carpeta, viejo))
        except OSError:
            pass
    return copia


def _escribir_settings(s):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    tmp = SETTINGS + ".tmp-dak-relevo-chat"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, indent=2)
    os.replace(tmp, SETTINGS)


def paso0():
    ok = sys.version_info >= (3, 7)
    print(f"{'✓' if ok else '✗'} Python {sys.version.split()[0]}" + ("" if ok else " (necesita 3.7 o más nuevo)"))
    try:
        s = _leer_settings()
    except (ValueError, OSError):
        print(f"✗ No pude leer {SETTINGS} (está mal escrito). No lo toco; la skill funciona igual cuando la pidas.")
        return 1
    faltan = 0
    for evento, script in HOOKS.items():
        cmd = _instalado(s, evento, script)
        if cmd and _comando(script) == cmd:
            print(f"✓ {NOMBRES[evento]}")
        elif cmd and script.replace("\\", "/") in cmd.replace("\\", "/"):
            print(f"✓ {NOMBRES[evento]}")
        elif cmd:
            print(f"✗ {NOMBRES[evento]}: apunta a otra carpeta. Corre «instalar» para corregirlo.")
            faltan += 1
        else:
            print(f"✗ {NOMBRES[evento]}: no está instalado (opcional, se instala con permiso).")
            faltan += 1
    print(f"· Notas de relevo en {comun.RELEVOS}")
    if faltan:
        print(f"· Los avisos se guardan en {SETTINGS} (antes hago un respaldo; se quitan con «desinstalar»).")
    return 0 if ok and not faltan else 2


def instalar():
    try:
        s = _leer_settings()
    except (ValueError, OSError):
        print(f"✗ {SETTINGS} está mal escrito; no lo toco. Arréglalo y vuelve a intentar.")
        return 1
    copia = _respaldo()
    if copia:
        print(f"· Respaldo de tu configuración: {copia}")
    hooks = s.get("hooks")
    if not isinstance(hooks, dict):
        hooks = s["hooks"] = {}
    for evento, script in HOOKS.items():
        grupos = hooks.get(evento)
        if not isinstance(grupos, list):
            grupos = hooks[evento] = []
        # Quita versiones viejas de este mismo aviso (por si la skill cambió de carpeta). Lo demás no se toca.
        for g in grupos:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                g["hooks"] = [h for h in g["hooks"]
                              if not (isinstance(h, dict) and "dak-relevo-chat" in h.get("command", "")
                                      and os.path.basename(script) in h.get("command", ""))]
        grupos[:] = [g for g in grupos if not (isinstance(g, dict) and g.get("hooks") == [])]
        grupos.append({"hooks": [{"type": "command", "command": _comando(script), "timeout": 10}]})
    _escribir_settings(s)
    print("✓ Instalados el medidor y el arranque automático. El medidor funciona desde tu próximo mensaje; "
          "el arranque automático, desde el próximo chat.")
    return 0


def desinstalar():
    try:
        s = _leer_settings()
    except (ValueError, OSError):
        print(f"✗ {SETTINGS} está mal escrito; no lo toco.")
        return 1
    hooks = s.get("hooks") if isinstance(s.get("hooks"), dict) else {}
    if not any(_instalado(s, e, sc) for e, sc in HOOKS.items()):
        print("· No estaban instalados. No cambié nada.")
        return 0
    copia = _respaldo()
    for evento in HOOKS:
        grupos = hooks.get(evento) or []
        for g in grupos:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                g["hooks"] = [h for h in g["hooks"]
                              if not (isinstance(h, dict) and "dak-relevo-chat" in h.get("command", ""))]
        if evento in hooks:
            hooks[evento] = [g for g in grupos if not (isinstance(g, dict) and g.get("hooks") == [])]
            if not hooks[evento]:
                del hooks[evento]
    _escribir_settings(s)
    print(f"✓ Quitados (respaldo: {copia}). La skill sigue funcionando cuando la pidas; solo ya no avisa sola.")
    return 0


def _sesion_y_chat(carpeta):
    chat = comun.chat_de_carpeta(carpeta)
    if not chat or not os.path.exists(chat.get("transcript", "")):
        return None, None
    return chat.get("sesion"), chat["transcript"]


def preparar(carpeta):
    nota = comun.ruta_nota(carpeta)
    os.makedirs(comun.RELEVOS, exist_ok=True)
    print(f"NOTA: {nota}")
    if os.path.exists(nota):
        dest_dir = comun.historial_de(nota)
        os.makedirs(dest_dir, exist_ok=True)
        fecha = time.strftime("%Y-%m-%d-%H%M", time.localtime(os.path.getmtime(nota)))
        dest = os.path.join(dest_dir, f"{fecha}.md")
        shutil.copy2(nota, dest)
        viejas = sorted(n for n in os.listdir(dest_dir) if n.endswith(".md"))
        for v in viejas[:-comun.HISTORIAL_MAX]:
            os.remove(os.path.join(dest_dir, v))
        with open(nota, encoding="utf-8") as f:
            print(f"ANTERIOR (guardada en {dest}): {f.readline().strip('# ').strip()}")
        print("Léela con Read antes de escribir la nueva; si trae algo de otro tema que siga vivo, intégralo.")
    else:
        print("ANTERIOR: ninguna (es el primer relevo de este proyecto)")
    # Si el medidor lo había ofrecido, hacer el relevo cuenta como «sí» (aprende que avisó a tiempo).
    sesion, transcript = _sesion_y_chat(carpeta)
    if sesion:
        est = comun.estado_sesion(sesion)
        oferta, _ = comun.oferta_ultima(transcript)
        if est.get("sugerido") or est.get("nivel") or oferta is not None:
            comun.aprender(sesion, "si", oferta)
    peso(carpeta)
    return 0


def peso(carpeta):
    _, transcript = _sesion_y_chat(carpeta)
    if not transcript:
        print("PESO: sin medir (no encuentro el historial de este chat: pasa en la app de Claude o si este chat "
              "todavía no ha respondido nada). No inventes un número: explica la idea con palabras.")
        return 0
    m = comun.medir_incremental(transcript)
    actual, comp = m.get("actual"), m.get("comp", 0)
    inicial = m.get("base") or m.get("inicial")
    if not actual:
        print("PESO: sin medir (este chat todavía no ha respondido nada). No inventes un número.")
        return 0
    veces = actual / inicial if inicial else None
    compacto = (f"; Claude Code ya lo resumió solo {comp} {'vez' if comp == 1 else 'veces'} (pierde detalle cada vez)"
                if comp else "")
    tope, fuente = comun.compacta_en(m, comun.leer_config())
    print(f"COMPACTA: Claude Code resume este chat solo cerca de {comun.miles(tope)} tokens ({fuente}); "
          f"va al {round(actual / tope * 100)} %.")
    if veces is not None and (veces < 1.5 or actual - inicial < 30_000) and not comp:
        print(f"LIGERO: este chat todavía está ligero: cada respuesta lee {comun.miles(actual)} tokens y uno nuevo "
              f"arrancaría con {comun.miles(inicial)} (casi lo mismo). Es normal si acaba de empezar: el relevo "
              "conviene cuando un chat ya cargó mucho trabajo.")
        print(f"PESO: {comun.miles(actual)}")
        print(f"NUEVO: {comun.miles(inicial)}")
        return 0
    print(f"PESO: cada vez que respondo (o doy un paso) vuelvo a leer todo el chat: {comun.miles(actual)} tokens{compacto}.")
    if inicial:
        print(f"NUEVO: uno nuevo arranca con {comun.miles(inicial)} (lo de base) + la nota: "
              f"unas {veces:.1f} veces menos por paso.")
    return 0


def ruta(carpeta):
    nota = comun.ruta_nota(carpeta)
    print(nota)
    if not os.path.exists(nota):
        print("NO EXISTE: todavía no hay ningún relevo en este proyecto.")
    return 0


def historial(carpeta):
    nota = comun.ruta_nota(carpeta)
    hubo = False
    if os.path.exists(nota):
        with open(nota, encoding="utf-8") as f:
            print(f"ACTUAL: {nota} · {f.readline().strip('# ').strip()}")
        hubo = True
    d = comun.historial_de(nota)
    if os.path.isdir(d):
        for n in sorted((n for n in os.listdir(d) if n.endswith(".md")), reverse=True):
            with open(os.path.join(d, n), encoding="utf-8") as f:
                print(f"{os.path.join(d, n)} · {f.readline().strip('# ').strip()}")
            hubo = True
    if not hubo:
        print("Sin notas todavía: este proyecto no ha tenido ningún relevo.")
    return 0


def respuesta(valor, carpeta):
    valor = (valor or "").lower().replace("í", "i")
    if valor not in ("si", "no"):
        print("Uso: relevo.py respuesta si|no [carpeta]")
        return 1
    sesion, transcript = _sesion_y_chat(carpeta)
    if not sesion:
        print("· Anotado (sin medidor activo en este chat, no hay nada que ajustar).")
        return 0
    oferta, _ = comun.oferta_ultima(transcript)
    if comun.aprender(sesion, valor, oferta):
        print("✓ Anotado: " + ("la próxima vez espero un poco más para avisarte." if valor == "no"
                              else "avisé a buen tiempo."))
    else:
        print("· Ya estaba anotado.")
    return 0


def main():
    comun.utf8_en_pantalla()
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 0
    cmd = args[0]
    if cmd == "respuesta":
        return respuesta(args[1] if len(args) > 1 else "", args[2] if len(args) > 2 else os.getcwd())
    carpeta = args[1] if len(args) > 1 else os.getcwd()
    acciones = {"paso0": paso0, "instalar": instalar, "desinstalar": desinstalar,
                "preparar": lambda: preparar(carpeta), "ruta": lambda: ruta(carpeta),
                "peso": lambda: peso(carpeta), "historial": lambda: historial(carpeta)}
    if cmd not in acciones:
        print(__doc__)
        return 1
    return acciones[cmd]()


if __name__ == "__main__":
    sys.exit(main())
