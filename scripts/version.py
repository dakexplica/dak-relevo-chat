#!/usr/bin/env python3
"""Aviso SILENCIOSO de versión nueva para skills de @dakexplica.

QUÉ HACE (y qué NO hace), para quien revise el código:
  - Lee UN archivo público: el version.json de esta skill en GitHub
    (https://raw.githubusercontent.com/dakexplica/<skill>/main/version.json). Es una petición GET sin cuerpo.
  - NO manda ningún dato: ni archivos, ni variables de entorno, ni claves, ni quién eres. La dirección se arma
    solo con el nombre de la skill (validado: letras, números y guiones) y es siempre de github.com/dakexplica.
  - NO descarga ni instala nada: si hay versión nueva, solo lo dice. Actualizar lo decide la persona.
  - Guarda solo dos datos en tu compu, en ~/.dakexplica/<skill>.json: la fecha de la última revisión (para no
    revisar más de una vez al día) y la versión a la que dijiste «ahora no». No toca nada más de ese archivo.

  python3 version.py              → revisa (máx. 1 vez al día). NO imprime nada si: está al día, no hay internet,
                                    ya revisó hoy o la persona dijo «ahora no» a esa versión. Solo imprime
                                    cuando hay una versión nueva:  NUEVA <versión> | <qué cambió>
  python3 version.py --omitir X   → la persona dijo «ahora no» a la versión X: no se vuelve a avisar de X
  python3 version.py --estado     → muestra la versión instalada (para depurar; imprime siempre)
  python3 version.py --forzar     → ignora el «máx. 1 vez al día» (para probar)
  python3 version.py --probar <ruta/version.json>  → prueba sin internet: compara con ese archivo LOCAL
                                    (no usa la red; sirve también en la copia del autor)
Sin dependencias (solo librería estándar de Python).
"""
import json, os, re, sys, time, urllib.request

for _s in (sys.stdout, sys.stderr):   # Windows: la consola es cp1252; que un acento no tumbe el aviso
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ORG = "dakexplica"                                   # solo se consulta el GitHub de @dakexplica
MIAS = ("ultima_revision", "version_omitida")         # las únicas claves que este script escribe


def num(v):
    try:
        return tuple(int(x) for x in str(v).strip().lstrip('v').split('.'))
    except ValueError:
        return None


def direccion_publica(skill):
    """La única dirección a la que se conecta: el version.json público de la skill en GitHub."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", skill or ""):
        return None
    return f"https://raw.githubusercontent.com/{ORG}/{skill}/main/version.json"


def version_publicada(skill):
    """GET de solo lectura a GitHub. No envía nada (sin cuerpo, sin cookies, sin datos de la compu)."""
    url = direccion_publica(skill)
    if not url:
        return None
    pedido = urllib.request.Request(url, headers={"Cache-Control": "no-cache"})   # sin copia vieja de GitHub
    with urllib.request.urlopen(pedido, timeout=3) as r:
        return json.loads(r.read(20000).decode('utf-8'))


def archivo_estado(skill):
    return os.path.join(os.path.expanduser("~"), ".dakexplica", f"{skill}.json")


def leer(estado):
    try:
        with open(estado, encoding='utf-8') as fh:
            datos = json.load(fh)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar(estado, cambios):
    """Escribe SOLO sus dos claves. Lo demás del archivo (la guía, ajustes de la skill) se deja tal cual."""
    if os.path.exists(estado):
        try:
            with open(estado, encoding='utf-8') as fh:
                actual = json.load(fh)
        except (OSError, ValueError):
            return                               # archivo que no se pudo leer: no se toca
        if not isinstance(actual, dict):
            return
    else:
        actual = {}
    actual.update({k: v for k, v in cambios.items() if k in MIAS and isinstance(v, str)})
    try:
        os.makedirs(os.path.dirname(estado), exist_ok=True)
        with open(estado, 'w', encoding='utf-8') as fh:
            json.dump(actual, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


def main():
    try:
        with open(os.path.join(RAIZ, 'version.json'), encoding='utf-8') as fh:
            local = json.load(fh)
    except (OSError, ValueError):
        return                                   # sin version.json no hay nada que revisar
    skill = str(local.get('skill', ''))
    if '--estado' in sys.argv:
        print(f"{skill} {local.get('version')}"); return
    probar = sys.argv[sys.argv.index('--probar') + 1] if '--probar' in sys.argv[:-1] else None
    if os.path.isdir(os.path.join(RAIZ, '.git')) and not probar:
        return                                   # copia del autor (es el repo): nunca se avisa ni se actualiza encima
    estado = archivo_estado(skill)
    est = leer(estado)
    if '--omitir' in sys.argv[:-1]:
        guardar(estado, {'version_omitida': sys.argv[sys.argv.index('--omitir') + 1]}); return
    hoy = time.strftime('%Y-%m-%d')
    if est.get('ultima_revision') == hoy and '--forzar' not in sys.argv and not probar:
        return
    try:
        if probar:
            with open(probar, encoding='utf-8') as fh:
                remoto = json.load(fh)
        else:
            remoto = version_publicada(skill)
    except Exception:
        return                                   # sin internet o GitHub no responde: silencio, y se reintenta mañana
    if not isinstance(remoto, dict):
        return
    guardar(estado, {'ultima_revision': hoy})
    nueva, actual = num(remoto.get('version')), num(local.get('version'))
    if not nueva or not actual or nueva <= actual:
        return                                   # al día: no se dice nada
    if est.get('version_omitida') == str(remoto.get('version')):
        return                                   # dijo «ahora no» a esta versión
    print(f"\nNUEVA {remoto['version']} | {str(remoto.get('novedades', '')).strip()[:200]}"
          " (aviso de versión: haz lo que te pidieron y al final pregunta si la actualiza; ver SKILL.md)")


def avisar():
    """Lo llaman los scripts principales al terminar: así el aviso no depende de acordarse de correrlo."""
    guardado = sys.argv
    try:
        sys.argv = [guardado[0]]
        main()
    except Exception:
        pass
    finally:
        sys.argv = guardado


if __name__ == '__main__':
    main()
