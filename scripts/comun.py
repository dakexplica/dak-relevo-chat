"""Piezas compartidas de dak-relevo-chat (solo biblioteca estándar de Python, sin red).

Funciona en Mac, Linux y Windows. Respeta CLAUDE_CONFIG_DIR si la persona movió la
configuración de Claude Code a otra carpeta.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata

CASA = os.path.expanduser("~")
CLAUDE = os.path.expanduser(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(CASA, ".claude"))
RELEVOS = os.path.join(CLAUDE, "relevos")
HISTORIAL = os.path.join(RELEVOS, ".historial")
ESTADO = os.path.join(RELEVOS, ".medidor")
PROYECTOS = os.path.join(CLAUDE, "projects")
CONFIG = os.path.join(CASA, ".dakexplica", "dak-relevo-chat.json")
HISTORIAL_MAX = 10  # notas viejas que se guardan por proyecto (más la actual)

# Los niveles se miden contra el punto donde Claude Code COMPACTA SOLO el chat (lo resume y pierde
# detalle), no contra el tamaño máximo del modelo. Desde dic 2026 Claude Code compacta los chats de
# 1 millón cerca de 400 mil («auto»); quien lo cambió con /autocompact compacta en otro punto, y los
# modelos de 200 mil cerca de ~167 mil. La skill lo detecta sola (ver compacta_en).
# Nivel 1: va a la mitad larga del camino Y cambiar ahorra de verdad en ESTA cuenta (según sus conectores).
# Nivel 2: está por compactarse. Lo que aprende de la persona («ahora no» / «sí») mueve el nivel 1.
# Después de cada compactación empieza un ciclo nuevo: puede volver a avisar (antes no lo hacía).
# Cada persona los puede cambiar en su config ("aviso_1_pct" / "aviso_2_pct" / "compacta_en").
AVISO_1_PCT = 0.55   # del punto de compactación; además debe ahorrar de verdad y se ajusta con lo que aprende
AVISO_1_VECES = 1.5  # cada mensaje cuesta 1.5 veces o más que en un chat nuevo de esta cuenta
AVISO_2_PCT = 0.75   # tope: está por compactarse (deja margen: una tarea larga sube 100 mil de golpe)
MIN_CRECIMIENTO = 50_000  # un chat que arranca pesado no avisa hasta haber trabajado algo
MIN_ACTUAL = 100_000      # nunca avisa antes de ~100 mil
COMPACTA_1M = 400_000     # «auto» de Claude Code para modelos de 1 millón (dic 2026)
COMPACTA_200K = 167_000   # modelos de 200 mil
MARCA = "🔄"


def utf8_en_pantalla():
    """En Windows la consola no siempre es UTF-8: sin esto, un ✓ o una ñ tumba el script."""
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def leer_entrada_hook():
    """El JSON que manda Claude Code al hook, siempre como UTF-8 (en Windows stdin no lo es)."""
    datos = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read().encode()
    return json.loads(datos.decode("utf-8", "replace") or "{}")


def decir_al_hook(evento, texto):
    """Mete una línea en el contexto de Claude. Solo ASCII en la salida (emoji como \\u...): nunca falla."""
    print(json.dumps({"hookSpecificOutput": {"hookEventName": evento, "additionalContext": texto}}))


def ventana(maximo_visto, cfg):
    """Cuánto cabe en el modelo (200 mil o 1 millón). Ojo: el chat se compacta ANTES (ver compacta_en)."""
    if cfg.get("ventana"):
        return int(cfg["ventana"])
    return 1_000_000 if maximo_visto and maximo_visto > 200_000 else 200_000


def compacta_en(m, cfg):
    """(tokens, de dónde salió) del punto donde Claude Code resume solo ESTE chat.
    Orden: lo que puso la persona en su config · lo que avisó Claude Code en este chat («auto-compact
    window … 408.7k») · donde ya se compactó este chat · lo aprendido en otros chats · lo normal."""
    try:
        if cfg.get("compacta_en"):
            return int(cfg["compacta_en"]), "tu configuración"
    except (TypeError, ValueError):
        pass
    if m.get("auto_win"):
        return int(m["auto_win"]), "Claude Code"
    if m.get("pre_comp"):
        return int(m["pre_comp"]), "este chat"
    aprendido = cfg.get("aprendido") if isinstance(cfg.get("aprendido"), dict) else {}
    if aprendido.get("compacta_en"):
        return int(aprendido["compacta_en"]), "tus chats anteriores"
    grande = (m.get("maximo") or 0) > 200_000 or int(cfg.get("ventana") or 0) > 200_000
    return (COMPACTA_1M, "lo normal hoy") if grande else (COMPACTA_200K, "lo normal (200 mil)")


def recordar_compacta_en(valor):
    """Guarda dónde compacta Claude Code los chats de esta persona, para los chats nuevos."""
    if not valor:
        return
    cfg = leer_config()
    aprendido = cfg.get("aprendido") if isinstance(cfg.get("aprendido"), dict) else {}
    if aprendido.get("compacta_en") != int(valor):
        aprendido["compacta_en"] = int(valor)
        guardar_config({"aprendido": aprendido})


def leer_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_config(cambios):
    datos = leer_config()
    datos.update(cambios)
    for k in [k for k, v in cambios.items() if v is None]:
        datos.pop(k, None)
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CONFIG)
    return datos


# ---------- proyecto y nota ----------

def raiz_proyecto(carpeta):
    """La raíz del repo de git si hay uno; si no, la carpeta tal cual."""
    try:
        r = subprocess.run(["git", "-C", carpeta, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            return os.path.normpath(r.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return os.path.normpath(carpeta)


def _nombre(raiz):
    """'Mi Proyecto 🎬' -> 'mi-proyecto'; 'mi-app.nosync' -> 'mi-app'."""
    base = os.path.basename(os.path.normpath(raiz))
    base = re.sub(r"\.nosync$", "", base, flags=re.I)
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-zA-Z0-9]+", "-", base).strip("-").lower()
    return base or "proyecto"


def nombre_proyecto(carpeta):
    return _nombre(raiz_proyecto(carpeta))


def _norm(ruta):
    ruta = unicodedata.normalize("NFC", os.path.normpath(os.path.expanduser(ruta.strip().strip("`'\""))))
    return os.path.normcase(ruta).rstrip("\\/").casefold()


def carpeta_de_nota(nota):
    """La carpeta que dice la línea 2 de una nota («… · carpeta: /ruta · modelo: …»), o None."""
    try:
        with open(nota, encoding="utf-8") as f:
            cabeza = f.read(2000)
    except OSError:
        return None
    m = re.search(r"carpeta:\s*(.+?)(?:\s+·\s+|\s*$)", cabeza, flags=re.M)
    return m.group(1).strip().strip("`'\"") if m else None


def mismo_proyecto(a, b):
    """Igual, o una dentro de la otra (subcarpeta del mismo proyecto)."""
    a, b = _norm(a), _norm(b)
    return a == b or a.startswith(b + os.sep) or b.startswith(a + os.sep) or \
        a.startswith(b + "/") or b.startswith(a + "/")


def ruta_nota(carpeta):
    """Una nota por proyecto en ~/.claude/relevos/<proyecto>.md (fuera del proyecto: no se cuela en git).
    Si ya hay una nota con ese nombre que es de OTRA carpeta (dos proyectos que se llaman igual,
    p. ej. dos carpetas «web»), esta usa <proyecto>-<código>.md para no pisarla ni confundirlas."""
    raiz = raiz_proyecto(carpeta)
    nombre = _nombre(raiz)
    base = os.path.join(RELEVOS, nombre + ".md")
    otra = carpeta_de_nota(base) if os.path.exists(base) else None
    if otra and not mismo_proyecto(otra, raiz):
        codigo = hashlib.sha1(_norm(raiz).encode("utf-8")).hexdigest()[:6]
        return os.path.join(RELEVOS, f"{nombre}-{codigo}.md")
    return base


def historial_de(nota):
    return os.path.join(HISTORIAL, os.path.basename(nota)[:-3])


# ---------- medir un chat ----------

def _contexto(linea):
    """Tokens que carga un mensaje de Claude del chat principal, o None."""
    if b'"usage"' not in linea or b'"assistant"' not in linea:
        return None
    try:
        j = json.loads(linea)
    except ValueError:
        return None
    if j.get("type") != "assistant" or j.get("isSidechain"):
        return None
    msg = j.get("message")
    u = msg.get("usage") if isinstance(msg, dict) else None
    if not isinstance(u, dict):
        return None
    total = sum(u.get(k) or 0 for k in
                ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    return total or None


def _es_compactacion(linea):
    """None si no es compactación; si sí, (es_automatica, tokens que tenía justo antes)."""
    if b"compact_boundary" not in linea:
        return None
    try:
        j = json.loads(linea)
    except ValueError:
        return None
    if j.get("subtype") != "compact_boundary" or j.get("type") != "system":
        return None
    meta = j.get("compactMetadata") if isinstance(j.get("compactMetadata"), dict) else {}
    return meta.get("trigger") == "auto", meta.get("preTokens")


_VENTANA_AUTO = re.compile(r"(?:to|near|a|en)\s+~?([\d.]+)\s*([kKmM])\b")


def _aviso_ventana(linea):
    """Tokens del aviso de Claude Code sobre dónde compacta este chat
    («…autocompacts near 400k…», «Raised … auto-compact window from 400k to 408.7k tokens»), o None."""
    if b"ompact" not in linea or b'"system"' not in linea:
        return None
    try:
        j = json.loads(linea)
    except ValueError:
        return None
    texto = str(j.get("content") or "")
    if j.get("type") != "system" or not re.search(r"auto-?compact", texto, re.I):
        return None
    numeros = _VENTANA_AUTO.findall(texto)
    if not numeros:
        return None
    n, u = numeros[-1]  # «from 400k to 408.7k»: vale el último
    try:
        return int(float(n) * (1_000_000 if u.lower() == "m" else 1000))
    except ValueError:
        return None


def medir_incremental(transcript, previo=None):
    """Mide el chat leyendo SOLO lo nuevo desde la última vez (rápido aunque el chat pese cientos de MB).
    previo/regresa: {"off", "inicial", "actual", "maximo", "comp", "base", "pre_comp", "auto_win"}.
    base = con cuánto arranca un chat nuevo de esta cuenta (lo más bajo entre el inicio y cada reinicio
    tras compactarse); pre_comp = dónde se compactó solo; auto_win = lo que avisó Claude Code."""
    m = dict(previo or {})
    tam = os.path.getsize(transcript)
    if m.get("off", 0) > tam:  # el archivo cambió desde cero
        m = {}
    off = m.get("off", 0)
    resto = b""
    with open(transcript, "rb") as f:
        f.seek(off)
        while True:
            bloque = f.read(8 * 1024 * 1024)
            if not bloque:
                break
            bloque = resto + bloque
            lineas = bloque.split(b"\n")
            resto = lineas.pop()  # la última puede estar a medias: se lee la próxima vez
            for linea in lineas:
                off += len(linea) + 1
                c = _contexto(linea)
                if c:
                    if not m.get("inicial"):
                        m["inicial"] = c
                        m["base"] = c
                    if m.pop("recien", False):  # primer mensaje tras compactarse
                        m["base"] = min(m.get("base") or c, c)
                    m["actual"] = c
                    m["maximo"] = max(m.get("maximo", 0), c)
                    continue
                comp = _es_compactacion(linea)
                if comp:
                    auto, antes = comp
                    m["comp"] = m.get("comp", 0) + 1
                    m["recien"] = True
                    m["actual"] = None  # el tamaño de antes ya no vale: se sabe en la siguiente respuesta
                    if auto and antes:
                        # El más alto: una compactación «mientras no estabas» puede pasar antes del tope.
                        m["pre_comp"] = max(int(antes), m.get("pre_comp") or 0)
                    continue
                v = _aviso_ventana(linea)
                if v:
                    m["auto_win"] = v
    m["off"] = off
    return m


def medir(transcript):
    """(inicial, actual, compactaciones) de un chat a partir de su transcript."""
    m = medir_incremental(transcript)
    return m.get("inicial"), m.get("actual"), m.get("comp", 0)


def maximo(transcript):
    return medir_incremental(transcript).get("maximo", 0)


def _textos_de_claude(j):
    """Solo el texto que Claude le escribió a la persona (no herramientas ni pensamiento)."""
    if j.get("type") != "assistant" or j.get("isSidechain"):
        return ""
    contenido = (j.get("message") or {}).get("content")
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        return "\n".join(b.get("text", "") for b in contenido if isinstance(b, dict) and b.get("type") == "text")
    return ""


def _texto_humano(j):
    """Lo que escribió la persona (None si la línea es un resultado de herramienta u otra cosa)."""
    if j.get("type") != "user" or j.get("isSidechain") or j.get("isMeta"):
        return None
    contenido = (j.get("message") or {}).get("content")
    if isinstance(contenido, str):
        return contenido
    if isinstance(contenido, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in contenido):
            return None
        return "\n".join(b.get("text", "") for b in contenido if isinstance(b, dict) and b.get("type") == "text")
    return None


def leer_cola(transcript, desde_byte=None, maximo_bytes=400_000):
    """Las líneas (offset, json) del final del chat, desde desde_byte o los últimos maximo_bytes."""
    tam = os.path.getsize(transcript)
    inicio = max(tam - maximo_bytes, 0) if desde_byte is None else max(min(desde_byte, tam), 0)
    with open(transcript, "rb") as f:
        f.seek(inicio)
        datos = f.read()
    salida = []
    pos = inicio
    for i, linea in enumerate(datos.split(b"\n")):
        ini = pos
        pos += len(linea) + 1
        if i == 0 and inicio and desde_byte is None:
            continue  # primera línea cortada a la mitad
        if not linea.strip():
            continue
        try:
            salida.append((ini, json.loads(linea)))
        except ValueError:
            continue
    return salida


def oferta_ultima(transcript, prompt_actual=""):
    """(offset de la última oferta 🔄 de Claude o None, ¿este mensaje de la persona le contesta a esa oferta?).
    Contesta si la oferta fue lo último que dijo Claude: sin botones contestados ni otro mensaje después."""
    lineas = leer_cola(transcript)
    oferta, despues = None, False
    actual = (prompt_actual or "").strip()
    for ini, j in lineas:
        if MARCA in _textos_de_claude(j):
            oferta, despues = ini, False
            continue
        if oferta is None:
            continue
        humano = _texto_humano(j)
        if humano is not None:
            if humano.strip() and humano.strip() != actual:
                despues = True  # la persona ya escribió otra cosa después de la oferta
        elif j.get("type") == "user":
            despues = True      # respondió con botones (resultado de herramienta): eso lo registra «respuesta»
    return oferta, (oferta is not None and not despues)


def ya_ofrecido(transcript, desde_byte):
    """¿Claude escribió una oferta con la marca 🔄 (en su texto, no en herramientas) después de desde_byte?"""
    return any(MARCA in _textos_de_claude(j) for _, j in leer_cola(transcript, desde_byte=desde_byte))


def miles(n):
    if not n:
        return "?"
    if n < 1000:
        return f"~{n}"
    if n >= 995_000:
        m = round(n / 1_000_000, 1)
        return "~1 millón" if m == 1 else f"~{m:g} millones"
    return f"~{round(n / 1000)} mil"


def estado_sesion(sesion):
    try:
        with open(os.path.join(ESTADO, f"{sesion}.json"), encoding="utf-8") as f:
            datos = json.load(f)
            return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_estado_sesion(sesion, datos):
    os.makedirs(ESTADO, exist_ok=True)
    destino = os.path.join(ESTADO, f"{sesion}.json")
    tmp = f"{destino}.{os.getpid()}.tmp"  # atómico: el medidor puede correr en dos pasos a la vez
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f)
    os.replace(tmp, destino)


def _limpiar_estados():
    """Borra el estado de chats de hace más de 30 días (una vez al día como mucho)."""
    marca = os.path.join(ESTADO, ".limpieza")
    try:
        if os.path.exists(marca) and time.time() - os.path.getmtime(marca) < 86400:
            return
        limite = time.time() - 30 * 86400
        for n in os.listdir(ESTADO):
            p = os.path.join(ESTADO, n)
            if n.endswith(".json") and n != "carpetas.json" and os.path.getmtime(p) < limite:
                os.remove(p)
        with open(marca, "w") as f:
            f.write("")
    except OSError:
        pass


def recordar_carpeta(carpeta, sesion, transcript):
    """Qué chat habló por última vez en cada carpeta (para medirlo al hacer relevo)."""
    archivo = os.path.join(ESTADO, "carpetas.json")
    try:
        with open(archivo, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        datos = {}
    datos[os.path.normpath(carpeta)] = {"sesion": sesion, "transcript": transcript, "t": time.time()}
    # Que no crezca para siempre: solo las 50 carpetas más recientes.
    datos = dict(sorted(datos.items(), key=lambda kv: kv[1].get("t", 0))[-50:])
    os.makedirs(ESTADO, exist_ok=True)
    tmp = archivo + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    os.replace(tmp, archivo)
    _limpiar_estados()


def _carpeta_claude_code(carpeta):
    """El nombre que Claude Code le da a la carpeta en projects/ (cada carácter raro → «-»)."""
    return "".join(c if (c.isascii() and c.isalnum()) else ("--" if ord(c) > 0xFFFF else "-")
                   for c in os.path.normpath(carpeta))


def chat_de_carpeta(carpeta):
    """El chat que habló por última vez en esta carpeta. Si el medidor aún no lo registró (recién instalado),
    lo busca en ~/.claude/projects: el transcript más reciente cuya carpeta de trabajo es esta."""
    carpeta = os.path.normpath(carpeta)
    try:
        with open(os.path.join(ESTADO, "carpetas.json"), encoding="utf-8") as f:
            dato = json.load(f).get(carpeta)
            if dato and os.path.exists(dato.get("transcript", "")):
                return dato
    except (OSError, ValueError):
        pass
    claves = {('"cwd":' + json.dumps(carpeta, ensure_ascii=False)).encode(),
              ('"cwd":' + json.dumps(carpeta)).encode()}

    def buscar(dirs):
        mejor = None
        for dd in dirs:
            try:
                nombres = os.listdir(dd)
            except OSError:
                continue
            for n in nombres:
                if not n.endswith(".jsonl"):
                    continue
                p = os.path.join(dd, n)
                try:
                    t = os.path.getmtime(p)
                    if mejor and t <= mejor[0]:
                        continue
                    with open(p, "rb") as f:
                        cabeza = f.read(200_000)
                except OSError:
                    continue
                if any(c in cabeza for c in claves):
                    mejor = (t, p)
        return mejor

    # Primero la carpeta que Claude Code usa para este proyecto (rápido); si no, todas.
    mejor = buscar([os.path.join(PROYECTOS, _carpeta_claude_code(carpeta))])
    if not mejor:
        try:
            mejor = buscar([os.path.join(PROYECTOS, d) for d in os.listdir(PROYECTOS)])
        except OSError:
            mejor = None
    return {"transcript": mejor[1], "sesion": os.path.basename(mejor[1])[:-6], "t": mejor[0]} if mejor else None


def aprender(sesion, respuesta, oferta=None):
    """Aprende de la persona UNA vez por oferta: «ahora no» = esperar más la próxima vez; «sí» = iba bien.
    Regresa True si contó."""
    est = estado_sesion(sesion)
    clave = oferta if oferta is not None else f"nivel-{est.get('nivel', 0)}"
    if est.get("contada") == clave:
        return False
    cfg = leer_config()
    aprendido = cfg.get("aprendido") if isinstance(cfg.get("aprendido"), dict) else {}
    paciencia = int(aprendido.get("paciencia", 0))
    paciencia = paciencia + 1 if respuesta == "no" else max(paciencia - 1, 0)
    aprendido["paciencia"] = min(paciencia, 4)
    guardar_config({"aprendido": aprendido})
    m = est.get("m") or {}
    if respuesta == "no":
        # Decidió seguir en ESTE chat: se respeta. No se vuelve a preguntar hasta que algo cambie de verdad
        # (creció bastante desde aquí, o Claude Code ya lo resumió solo), y cada «no» pide más cambio.
        est["rechazos"] = int(est.get("rechazos", 0)) + 1
        est["rechazo_en"] = m.get("actual") or est.get("rechazo_en") or 0
        est["rechazo_comp"] = m.get("comp", 0)
    else:
        est["rechazos"] = 0
    est["contada"] = clave
    est["ofrecido"] = True
    guardar_estado_sesion(sesion, est)
    return True
