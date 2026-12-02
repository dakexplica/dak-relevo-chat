# Qué cambió

## 1.1.1
- **Aviso de versión más transparente:** solo lee el `version.json` público de esta skill en github.com/dakexplica, no manda ningún dato tuyo y lo explica al principio del script. Ya no guarda nada más que la fecha de revisión (y la versión a la que dijiste «ahora no»), sin tocar lo demás de tu archivo de ajustes. Los escáneres de seguridad ya no lo marcan como fuga de datos.
- El comando de instalación lleva versión fija (`npx skills@1.9.1 add …`).

## 1.1.0
- **Windows:** el medidor y el arranque automático ya avisan (antes se quedaban callados por los acentos y el emoji 🔄), y se instalan con la ruta exacta de tu Python.
- **Chats enormes:** el medidor solo lee lo nuevo de cada mensaje. Antes releía todo el chat en cada mensaje (en uno de 460 MB: 1 s y casi 1 GB de memoria); ahora, centésimas de segundo.
- **Aprende de tus botones:** si contestas «Ahora no» con un botón, también lo anota. Y ya no confunde un mensaje normal («vamos con lo siguiente», «después de eso…») con una respuesta a la oferta.
- **Dos proyectos con el mismo nombre** (por ejemplo dos carpetas «web») ya no comparten nota: cada uno tiene la suya y el chat nuevo nunca recoge la de otro.
- En la app de escritorio, Claude ya sabe todo lo que la app pide para abrir el chat nuevo (antes el primer intento podía fallar).
- «¿Qué hicimos la vez pasada?» incluye la nota actual; «¿en qué íbamos?» dice claro si todavía no hay ninguna.
- Si pides tu primer relevo con el chat pesado y usas la terminal, la guía se ofrece en el chat nuevo también después de `/clear`.
- Respeta `CLAUDE_CONFIG_DIR`, no toca un `settings.json` mal escrito (tampoco al desinstalar) y guarda respaldo también al quitar los avisos.
- Si falta Python, te explica cómo ponerlo gratis (con tu permiso).

## 1.0.3
- Si pides un relevo y tu chat todavía está ligero, te lo dice con números y te pregunta si lo hace igual.
- La guía en un chat recién abierto: avisa «ya sé que no está pesado» y te enseña cómo funciona con un relevo de práctica.
- Si pides un relevo la primera vez y tu chat sí pesa, lo hace primero; la guía se ofrece después.
- El medidor no avisa antes de ~100 mil tokens.

## 1.0.2
- Mide tu chat desde el primer momento, aunque los avisos se acaben de instalar.
- Si tu chat todavía está ligero (por ejemplo, al hacer la guía en un chat nuevo), te lo dice tal cual y te enseña un ejemplo real de uno pesado.

## 1.0.1
- Se instala bien con `npx skills add dakexplica/dak-relevo-chat` (la 1.0.0 no la reconocía el instalador).

## 1.0.0
- Primera versión pública: pasa tu trabajo a un chat nuevo y limpio sin perder el hilo. Medidor inteligente que se adapta a tu cuenta, aprende de tus «ahora no» y te avisa con números solo cuando conviene, arranque automático que recoge la nota en el chat nuevo, historial de las últimas 10 notas, pregunta de archivar con botones, mini guía de ~5 min y aviso silencioso de versiones nuevas.

> Cada vez que subimos una versión, cambian dos cosas: el número en `version.json` y este archivo. La skill avisa de una versión nueva **solo si existe**; si no hay, no dice nada.
