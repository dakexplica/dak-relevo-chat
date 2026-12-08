---
name: dak-relevo-chat
description: >-
  Pasa el trabajo de un chat pesado a un chat NUEVO y limpio sin perder el hilo. Escribe una nota de relevo corta (solo lo que vive en este chat), guarda lo duradero en el archivo de estado del proyecto, abre el chat nuevo desde cero (nunca copiando la conversación) y ofrece archivar el viejo con botones. Trae un medidor que te avisa solo cuando el chat ya pesa (con números: cuántos tokens vuelve a leer cada respuesta y cuánto menos gasta uno nuevo) y un arranque automático: el chat nuevo recoge la nota solo, aunque lo abras a mano o uses /clear. Guarda las últimas 10 notas de cada proyecto. Incluye una mini guía interactiva de ~5 min. Úsala cuando digan /dak-relevo-chat, "relevo", "hagamos relevo", "cambiemos de chat", "pásalo a un chat nuevo", "abre otro chat y seguimos", "este chat ya está pesado/lento/muy largo", "Claude ya está lento o se le olvidan cosas", "hazme un resumen para seguir en otro chat", "¿en qué íbamos?", "¿qué hicimos la vez pasada?", "guía del relevo", aunque no nombren la skill. También cuando aparezca en el contexto un aviso "[medidor dak-relevo-chat]" o "[dak-relevo-chat]": ahí la skill dice cómo y cuándo actuar.
---

# dak-relevo-chat

Cuando un chat crece, cada mensaje vuelve a leer todo lo anterior: el trabajo se vuelve más lento, más caro (se come el plan) y menos preciso, porque Claude tiene que encontrar lo importante entre muchísimo texto. Un chat nuevo arranca ligero, pero da miedo que "se le olvide todo". Esta skill resuelve las dos cosas: el chat nuevo arranca limpio **y** sabiendo exactamente en qué iban.

La clave: casi todo lo que el chat nuevo necesita **ya existe fuera de este chat**. El `CLAUDE.md` y el archivo de estado del proyecto (`ESTADO-ACTUAL.md`, `PROGRESO.md`, `README`…) se leen en cada chat nuevo. Así que la nota de relevo solo lleva lo que **únicamente vive en este chat**. Por eso es corta, y entre más corta, más barato arranca el chat nuevo.

**Habla en español claro, sin tecnicismos**, y tutea. Las rutas de abajo usan `<skill>` = la carpeta donde está instalada esta skill (normalmente `~/.claude/skills/dak-relevo-chat`). `<carpeta>` = la carpeta de trabajo de este chat. **En Windows**, si `python3` no existe, usa `python` (o `py`) en todos los comandos.

## Primera vez · Paso 0 y mini guía

**Paso 0 · ¿Está todo?** La primera vez (y si algo falla), corre:

```bash
python3 <skill>/scripts/relevo.py paso0
```

Revisa Python y los dos avisos automáticos, que son **opcionales** (la skill funciona sin ellos cuando la pides):
- **Medidor:** en cada mensaje mide en silencio cuánto pesa el chat y, cuando conviene y es buen momento (cerraste algo, cambias de tema o vuelves después de un rato), te sugiere ofrecer el relevo. Respeta el «ahora no».
- **Arranque automático:** cuando se abre un chat nuevo en esa carpeta, recoge solo la nota de relevo.

Si faltan, explícalos en una frase cada uno y **pide permiso antes de instalar**: tocan la configuración de Claude Code (`~/.claude/settings.json`, o la carpeta de `CLAUDE_CONFIG_DIR` si la persona la cambió); se guarda un respaldo antes, no se toca ningún otro aviso que ya tenga y se quitan con `relevo.py desinstalar`. Con su sí: `python3 <skill>/scripts/relevo.py instalar`. El medidor funciona desde el siguiente mensaje; el arranque automático, desde el siguiente chat. Si dice que no, sigue: la skill funciona igual cuando la pida.

- **No hay Python** (`python3` y `python` no existen): explícale en una frase que la skill lo usa para medir el chat y guardar las notas, y pide permiso antes de instalarlo. Mac: `xcode-select --install` (sale una ventana de Apple, gratis). Windows: `winget install Python.Python.3.12` o python.org (marcar «Add to PATH»). Sin Python, la skill igual funciona a mano: escribes la nota con tus herramientas en `~/.claude/relevos/<proyecto>.md` y sin números de peso (no los inventes).
- **`settings.json` mal escrito:** el script no lo toca. Díselo en una frase y sigue sin avisos automáticos.
- **En la app de Claude (claude.ai o la del celular)** no hay avisos automáticos ni archivos entre chats: sáltate el Paso 0 y usa el modo "app de Claude" del paso 4.

**La mini guía (solo se ofrece una vez).** Al empezar, revisa si `~/.dakexplica/dak-relevo-chat.json` tiene `"guia_ofrecida": true`:
- **Si no**, es la primera vez. **Excepción (piensa como alguien nuevo): si te pidieron un relevo directo y su chat sí pesa, NO lo frenes con la guía:** haz el relevo primero y ofrece la guía al final, en el chat nuevo: guarda `"pendiente": "ofrecer-guia"` en ese archivo (así el arranque automático se lo recuerda al chat nuevo, también tras un `/clear`) y, en la app de escritorio, ponlo también en el brief («al final de tu primer mensaje, ofrece la guía con botones y quita `pendiente`»). En los demás casos (acaba de instalarla, la abre para conocerla, o su chat está ligero), antes de cualquier otra cosa ofrécela **con botones y todo lo importante dentro de la pregunta** (en la app, el texto previo a un botón se resume):
  - Pregunta: "Es la primera vez que usas Relevo de chat. ¿Quieres que te enseñe rápido a usarla y sacarle el mayor provecho? Son unos 5 min."
  - **Sí, enséñame (5 min)**: "3 pasos cortos: lo dejo listo, haces tu primer relevo y ves cómo te avisa solo"
  - **No, úsala directo**: "hago lo que me pediste; la guía la abres cuando quieras con «ábreme la guía del relevo»"
  - Sin herramienta de botones: el mismo texto con "responde 1 o 2".

  Luego guarda `"guia_ofrecida": true` en ese archivo (crea la carpeta si hace falta; no borres lo que ya tenga). Con **Sí**: abre `guia/leccion-1.md` y síguela. Con **No**: haz directo lo que pidió (si te pidió un relevo, hazlo); si solo instaló, dile en una línea cómo usarla («Usando la skill dak-relevo-chat, haz el relevo»).
- **Si ya está**, no vuelvas a preguntar.
- **En la app de Claude (claude.ai)** ese archivo no sobrevive entre chats: ofrece la guía solo si la persona acaba de instalar la skill, si lo pide o si se atora; nunca en cada chat.
- Frases que abren la guía siempre: «ábreme la guía del relevo», «empieza la guía» (si esta skill es la que se está usando), «retoma la guía» (donde se quedó, campo `leccion`), «guía lección 2», «sal de la guía».
- **Antes de cada lección lee `guia/estilo.md`.** Cada lección es un guion para Claude (lo que dices, **ACCIÓN** y **ALTO**). Nunca sigas sin que la persona conteste.

## Aviso de versión nueva (silencioso)

**No lo corras tú aparte:** los scripts de la skill lo revisan solos al terminar (máximo una vez al día; el resto del día no tarda nada) y casi siempre no dicen nada. Si en la salida de un script ves una línea `NUEVA …`, sigue lo de abajo. Corre los scripts con `python3` normal, sin `-I` (son de la skill, no descargas).

Casi siempre no imprime nada y entonces **no digas ni una palabra del tema**: esta revisión no existe para la persona. Solo imprime si hay una versión más nueva en el repo oficial `dakexplica/dak-relevo-chat`, así: `NUEVA 1.1.0 | qué cambió`. Revisa como máximo una vez al día y, sin internet, se calla.

Si imprimió una línea `NUEVA …`: haz primero el trabajo que te pidieron y, **al final de tu respuesta, en una sola línea**, avisa («Por cierto: hay una versión nueva de Relevo de chat (1.1.0: qué cambió). ¿La actualizo?») con botones **Sí, actualízala** / **Ahora no** (si no existe la herramienta de botones: «responde 1 o 2»).
- **Sí:** dile en una frase qué vas a hacer y actualiza solo desde el repo oficial. Con Claude Code: si `<skill>` está en `~/.claude/skills/`, `npx -y skills@1.9.1 add dakexplica/dak-relevo-chat -g -y --agent claude-code`; si está dentro de un proyecto, el mismo comando sin `-g`, desde la carpeta del proyecto. Luego confirma con `python3 <skill>/scripts/version.py --estado` que ya dice la versión nueva y corre `python3 <skill>/scripts/relevo.py paso0`: si una versión nueva trae un aviso automático que aún no está (la 1.2 agregó el medidor a media tarea), dilo en una frase y, con su permiso, `relevo.py instalar` (deja los que ya tenía). **Si `<skill>` tiene una carpeta `.git`, es la copia de quien la creó: nunca actualices encima.** Si eso no se puede o la instalaron con el .zip en la app de Claude: dile que descargue el `.zip` nuevo en github.com/dakexplica/dak-relevo-chat/releases y lo suba en Configuración → Capacidades → Skills. Nunca instales ni descargues otra cosa.
- **Ahora no:** corre `python3 <skill>/scripts/version.py --omitir <versión>` y no vuelvas a mencionar esa versión (sí la siguiente).
- **Nunca interrumpas una guía ni un relevo en curso con este aviso.** En un relevo, la pregunta de archivar va primero; el aviso de versión, si hay, en el chat nuevo o en el siguiente uso.

## Cuando te piden el relevo

Si estás a media tarea, termina el paso que estás haciendo o déjalo en un punto de corte limpio (nada de archivos a medio editar). Luego todo de corrido, sin preguntar en cada paso: **la única pregunta es la de archivar, al final y con botones**.

### 0. ¿De verdad hace falta? (piensa como alguien nuevo)

Corre `python3 <skill>/scripts/relevo.py peso "<carpeta>"`. Usa SOLO los números que imprime; si dice `sin medir`, no inventes ninguno. Si sale `LIGERO:` y no estás en la guía, **no hagas el relevo a ciegas**: dilo con números y pregunta con botones: *"Tu chat todavía está ligero (~30 mil por respuesta, casi lo mismo que uno nuevo), así que ahorita no ahorras nada. ¿Lo hago igual para que veas cómo funciona?"* · **Sí, hazlo igual** · **No, cuando pese**. Si la persona insiste o quiere cambiar de tema en un chat limpio, hazlo.

### 1. Prepara

```bash
python3 <skill>/scripts/relevo.py preparar "<carpeta>"
```

Te dice: `NOTA:` dónde va la nota (una por proyecto, en `~/.claude/relevos/<proyecto>.md`, fuera del proyecto a propósito: no se cuela en git; si otro proyecto con el mismo nombre ya tiene nota, usa `<proyecto>-<código>.md` para no pisarla), `ANTERIOR:` si ya había una (la copia sola al historial: se guardan las 10 anteriores más la actual), `PESO:` cuántos tokens vuelve a leer cada respuesta y `NUEVO:` con cuántos arranca uno nuevo. Guarda esos números para el cierre. (Si el medidor lo había ofrecido, hacer el relevo cuenta como «sí»: aprende que avisó a buen tiempo.)

### 2. Escribe la nota

Si ya existía una nota, **léela primero con Read** (la herramienta de escribir falla si no la leíste) y, si trae algo de otro tema del mismo proyecto que siga vivo, intégralo. Luego escríbela con esta plantilla:

```markdown
# Relevo — <proyecto> — <tema en pocas palabras>
<fecha AAAA-MM-DD HH:MM> · carpeta: <ruta completa> · modelo: <modelo del chat>

## En qué estamos
<2-4 líneas: el objetivo de este trabajo y en qué punto exacto quedó>

## Qué se hizo en este chat
- <cambios concretos, con rutas de archivo>

## Decisiones (y por qué)
- <decisión> — <razón>. Incluye lo que la persona pidió o rechazó explícitamente.

## Lo que NO funcionó (no repetir)
- <qué se intentó y por qué falló>

## Siguiente paso exacto
<lo primero que debe hacer el chat nuevo, tan concreto que se pueda arrancar sin preguntar>

## Pendiente de la persona
- <lo que espera una respuesta o acción suya; "nada" si no hay>
```

Reglas de la nota, y por qué:
- **Nada que ya esté en el CLAUDE.md o el archivo de estado.** El chat nuevo los lee solo; repetirlo es pagar dos veces.
- **Rutas exactas y nombres reales** (archivos, funciones, URLs, comandos). El chat nuevo no vio nada; "el archivo que arreglamos" no le sirve.
- **Lo que falló importa tanto como lo que funcionó.** Sin eso, el chat nuevo repite los mismos intentos.
- **Cero secretos.** Nunca copies contraseñas, tokens, llaves ni valores de `.env`; nombra dónde están si hace falta.
- **Corta:** 30-80 líneas. Si una sección no aplica, quítala.

### 3. Guarda lo duradero en el estado del proyecto

Si el proyecto tiene archivo de estado (`ESTADO-ACTUAL.md`, `PROGRESO.md`, `COMO FUNCIONA.md`…) y en este chat pasó algo que importa más allá de mañana (algo quedó terminado, cambió cómo funciona algo, una decisión de fondo), actualízalo en el mismo tono que ya usa. Si no existe, no lo crees. La nota es para el siguiente chat; el estado es la memoria de largo plazo.

### 4. Abre el chat nuevo, desde cero

Según dónde estés:

**a) App de escritorio de Claude (existe la herramienta para iniciar sesiones, `mcp__ccd_session__start_session`; si está diferida, cárgala con ToolSearch junto con `mcp__ccd_session_mgmt__get_session`, `mcp__ccd_session_mgmt__detach_session` y `mcp__ccd_session_mgmt__archive_session`, en UNA sola búsqueda):**
1. Averigua el id de este chat: `get_session` con `"self"`.
2. `start_session` con: `initiation` `"user_asked"` · **`context` `"fresh"`, siempre** (nunca `"fork"`: copia toda la conversación, que es justo el peso del que huimos) · `use_worktree` `false` (misma carpeta) · `title` `<Proyecto> — <tema>` (menos de 60 caracteres) · `model` solo si la persona pidió otro · **`prompt` y `background`, los dos (sin `background` la app se niega a abrirlo)**. `background` (mínimo 80 caracteres): «Relevo de chat: este trabajo viene de otro chat que se puso pesado. Todo lo que necesitas está en la nota `<ruta de la nota>` y en el CLAUDE.md y el archivo de estado del proyecto.» `prompt`:
   > Vienes de un relevo: este trabajo empezó en otro chat que se puso pesado (id `<id de este chat>`). Lee primero la nota de relevo `<ruta de la nota>`, luego el CLAUDE.md y el archivo de estado del proyecto. Después di en 3-5 líneas en qué van y cuál es el siguiente paso, y pregunta si arrancas. Si el chat anterior sigue abierto (revísalo con `get_session`), termina ese primer mensaje con una línea: «El chat anterior sigue abierto; si quieres lo archivo desde aquí, dime «archívalo»». Con eso, archívalo con `archive_session`.
3. **En cuanto arranque, sepáralo:** `detach_session` con su id. Así no te despierta con avisos que entierran la pregunta de archivar, y si archivas este chat el nuevo no se archiva con él.

Si la app se niega a abrirlo (pasa cuando el turno lo empezó un aviso automático y no un mensaje de la persona), no preguntes por archivar: deja el relevo listo y, en el siguiente mensaje de la persona, abre el chat y sigue con el paso 5.

**b) Terminal (Claude Code sin esa herramienta):** dile que escriba `/clear` aquí mismo o que abra `claude` en la misma carpeta. Con el arranque automático instalado, el chat nuevo recoge la nota solo; sin él, que pegue una línea: `Lee <ruta de la nota> y seguimos.`

**c) App de Claude (claude.ai, sin archivos entre chats):** la nota no puede guardarse en disco. Escríbela completa en un bloque de código para copiar y di: "Abre un chat nuevo (dentro del mismo Proyecto, si usas Proyectos), pega esto y escribe «seguimos»."

### 5. Archivar el chat viejo (solo en la app de escritorio)

**Siempre con botones, nunca como frase suelta al final** (una frase suelta se pierde entre los avisos de la app). Pregunta con todo el contexto dentro de la pregunta:

> "Ya abrí el chat nuevo «<título>» con la nota. ¿Archivo este? Si se queda abierto, cada vez que lo abras y le escribas vuelve a leer <peso> tokens."
> **Sí, archívalo** · **Déjalo abierto**

Sin herramienta de botones: la misma pregunta como **última línea de tu mensaje**, con "responde 1 o 2".

- **Sí:** primero escribe el cierre (paso 6, porque al archivar este chat ya no puedes escribir), luego `archive_session` con `"self"`. Si la app te pide repetir la llamada con el campo `session` que ella misma te da, repítela una vez exactamente así.
- **Déjalo abierto:** el cierre y listo.

### 6. Cierra corto

3-4 líneas: el link al chat nuevo (o qué hacer en la terminal), dónde quedó la nota, si se actualizó el archivo de estado, y el número del paso 1: *"Aquí cada respuesta volvía a leer ~435 mil tokens; el nuevo arranca con ~150 mil: casi 3 veces menos."* Nada más: cada palabra extra en este chat cuesta.

## Cuando aparece el aviso del medidor (automático)

El medidor (`scripts/medidor.py`) mete en el contexto una línea que empieza con `[medidor dak-relevo-chat]`. La persona no la ve; es para ti. **No pregunta en un punto fijo: te avisa cuando PODRÍA ser buen momento, y tú decides si lo es.**

- **Lo que mide: cuánto ahorraría cambiar y cuánto falta para que Claude Code compacte el chat solo.** Claude Code resume solo los chats largos ("compacta"): desde diciembre de 2026 lo hace cerca de **400 mil tokens** en los chats de 1 millón (para gastar menos), cerca de ~167 mil en los de 200 mil, o donde la persona lo haya puesto con `/autocompact`; y si dejas un chat grande sin tocar cerca de una hora, también lo puede compactar "mientras no estabas". Al compactar, Claude escribe un resumen a su manera y **se pierden detalles**. El medidor detecta solo ese punto (por el aviso de Claude Code, por dónde ya se compactó ese chat o por los chats anteriores).
- **Primero, que convenga:** cambiar tiene que ahorrar de verdad en ESA cuenta (cada respuesta lee 1.5 veces o más que un chat nuevo de esa persona, y al menos ~80 mil tokens más). Un chat que apenas empezó a trabajar nunca avisa.
- **Luego, el momento justo** (eso es lo que lo dispara, no un porcentaje): la persona vuelve después de un rato (20 min o más), abre algo nuevo («ahora…», «otra cosa…», «por cierto…»), o tu última respuesta cerró algo y te pide otra cosa. Nunca cuando contesta corto a lo que va («sí», «dale», «ok»). Si el chat está a punto de compactarse, basta con que pida algo nuevo.
- **Tú decides con lo que ves.** El medidor solo lee señales; tú ves la conversación. Si lo que pide sigue siendo la misma tarea o está a media idea, **no lo ofrezcas y no digas nada**: el medidor vuelve a mirar en el siguiente buen momento. Si sí es un corte, atiende su mensaje y al final ofrécelo.
- **A media tarea no se pregunta.** Solo si el chat está a punto de compactarse (≈93 %) te llega una nota: no sueltes la tarea; si llegas a un punto limpio, ofrécelo ahí; si no, sigue (el resumen automático no rompe nada, solo pierde detalle) y apunta en el archivo de estado lo que no se debe perder.
- **«Ahora no» se respeta.** Si dice que no (o ignora la oferta y sigue con lo suyo), decidió quedarse en este chat: no vuelve a preguntar hasta que algo cambie de verdad. O el chat creció bastante desde ahí, o Claude Code ya lo resumió solo. Cada «no» pide más cambio (más crecimiento, y 1, luego 2, luego 4 resúmenes automáticos). Si se queda pasados los 400 mil, no lo persigue. Cuando vuelvas a ofrecerlo, di qué cambió («desde entonces Claude ya resumió este chat solo»), sin insistir.
- **Aprende de la persona entre chats:** cada «ahora no» hace que espere más ahorro antes de sugerir; cada «sí» lo regresa.
- **Cómo ofrecerlo:** al final de la respuesta, UNA línea que **empiece con 🔄** (la marca es obligatoria: así el medidor sabe que ya lo ofreciste), con los números y por qué ahora. Si tienes botones o un cierre de turno con botones, úsalos: *"🔄 Cerramos la tienda y vas con otra cosa. Este chat ya lee ~300 mil tokens por respuesta; uno nuevo arranca con ~60 mil. ¿Lo paso a un chat nuevo?"* · **Sí, pásalo a un chat nuevo** · **Ahora no**.
- **Si contestó «Ahora no» con un botón**, corre `python3 <skill>/scripts/relevo.py respuesta no "<carpeta>"` (en silencio, sin comentarlo): así lo respeta y aprende. Si lo escribió, el medidor ya lo anotó solo. Con «Sí» no hace falta: el relevo mismo cuenta.
- **No lo ofrezcas por tu cuenta** si el medidor está instalado (salvo que la persona se queje de que el chat está lento o pesado).
- Con el sí, sigue los pasos de arriba.

Todo se ajusta solo. Si alguien quiere tocarlo, en `~/.dakexplica/dak-relevo-chat.json`: `"aviso_1_veces"` (1.5: cuánto más tiene que pesar que un chat nuevo), `"compacta_en"` (en cuántos tokens compacta Claude Code sus chats, si no quiere que lo detecte solo), `"aprendido"` (lo que aprendió: `paciencia` 0-4 y `compacta_en`) o `"medidor": false` para apagarlo.

**Si preguntan por el "autocompactado" de Claude Code** (sale un aviso de que ahora compacta cerca de 400 mil en vez de 1 millón, o "Compacted using a summary written while you were away"): explícalo en 2 líneas (Claude resume solo el chat para gastar menos; el resumen lo escribe él y pierde detalles) y que la skill se adapta sola: avisa antes de ese punto para que el trabajo pase a un chat nuevo con una nota ordenada, en vez de un resumen automático. No hace falta cambiar nada; si alguien quiere que Claude compacte más tarde o más temprano, es `/autocompact` (Claude Code) y el medidor lo detecta.

## Cuando aparece el aviso de arranque (automático)

Si al abrir un chat ves `[dak-relevo-chat] En esta carpeta hay una nota de relevo…`, lee la nota antes de responder. Si el primer mensaje tiene que ver con ese trabajo (o es un saludo, «seguimos», «¿en qué íbamos?»), arranca con las 3-5 líneas de en qué iban y el siguiente paso. Si pide otra cosa, hazla y menciona la nota en una línea al final. Si `~/.dakexplica/dak-relevo-chat.json` tiene `"pendiente": "leccion-3-en-chat-nuevo"`, la persona viene de la guía: sigue con `guia/leccion-3.md`.

## "¿En qué íbamos?" y el historial

- «¿En qué íbamos?» / «seguimos»: `python3 <skill>/scripts/relevo.py ruta "<carpeta>"` te dice dónde está la nota (sin tocar nada); léela y resume en 3-5 líneas. Si dice `NO EXISTE`, todavía no hay relevos en este proyecto: dilo en una línea y ofrece ayudarle con lo que tenga el archivo de estado (si hay).
- «¿Qué hicimos la vez pasada / la semana pasada?»: `python3 <skill>/scripts/relevo.py historial "<carpeta>"` lista la nota actual y las 10 anteriores, de la más nueva a la más vieja; lee las que hagan falta.

## Archivos de la skill

| Archivo | Para qué |
|---|---|
| `scripts/relevo.py` | Paso 0, instalar/quitar los avisos, preparar la nota, medir el peso, historial, `respuesta si/no` (lo que contestó con botones) |
| `scripts/medidor.py` | Sugiere el relevo cuando conviene y es buen momento (no en un punto fijo); a media tarea solo avisa si está por compactarse; respeta el «ahora no»; solo lee lo nuevo, así que no tarda aunque el chat sea enorme |
| `scripts/al_abrir.py` | Arranque automático: el chat nuevo recoge la nota solo |
| `scripts/comun.py` | Piezas compartidas (nombre del proyecto, medir un chat, configuración) |
| `scripts/version.py` | Aviso silencioso de versión nueva (solo habla si hay una; `--omitir X` = «ahora no») |
| `version.json` · `CHANGELOG.md` | La versión instalada y qué cambió en cada una |
| `guia/` | La mini guía: `estilo.md` + 3 lecciones |

## Situaciones de alguien nuevo (revisadas antes de publicar)

| Situación | Qué hace la skill |
|---|---|
| La instala y abre la guía en un chat vacío | Mide su chat, dice que está ligero (normal) y enseña un ejemplo real de uno pesado; en el paso 2 avisa «ya sé que no está pesado, igual lo hacemos para que lo veas» y hace el relevo de práctica |
| Pide un relevo la primera vez y su chat sí pesa | Hace el relevo primero; la guía se ofrece al final, en el chat nuevo |
| Pide un relevo y su chat está ligero | Le dice con números que todavía no ahorra y pregunta si lo hace igual |
| No da permiso para los avisos automáticos | Funciona cuando la pide; la guía le enseña a decir «relevo» |
| Usa claude.ai (sin archivos) | Nota completa para copiar y pegar en un chat nuevo; sin avisos automáticos |
| Usa la terminal | `/clear` y el chat nuevo recoge la nota solo (o pega una línea) |
| Claude Code compacta solo cerca de 400 mil (lo normal desde dic 2026), o donde la persona lo puso con `/autocompact` | El medidor lo detecta solo; sugiere el relevo en un buen momento antes de llegar, no en un punto fijo |
| La persona dijo «ahora no» y sigue en el chat pasados los 400 mil | Lo respeta: solo vuelve a sugerir si el chat creció mucho o Claude Code lo resumió solo, y cada «no» pide más cambio |
| Una sola tarea larga que sube 100 mil tokens de golpe | También mide a media tarea; Claude lo ofrece al llegar a un punto de corte limpio |
| Lo compactaron «mientras no estabas» (chat grande sin tocar ~1 hora) | Lo cuenta como compactación y no se confunde con el punto normal |
| Sin internet | Todo funciona; el aviso de versión simplemente no dice nada |
| Usa Windows | Los avisos se instalan con la ruta exacta de su Python (ahí `python3` suele no existir) y todo se escribe en UTF-8: el medidor avisa igual que en Mac |
| No tiene Python | Se le explica y se pide permiso para instalarlo; si dice que no, el relevo se hace a mano, sin números |
| Contesta la oferta con botones | «Ahora no» se anota con `relevo.py respuesta no`; el «sí» lo anota el relevo mismo |
| Tiene dos proyectos con el mismo nombre (p. ej. dos carpetas «web») | Cada uno tiene su nota; el arranque automático nunca recoge la de otro |
| La configuración de Claude Code de la persona está en otra carpeta (`CLAUDE_CONFIG_DIR`) | Instala los avisos y guarda las notas ahí |
| El `settings.json` de la persona está mal escrito | No lo toca; la skill funciona sin avisos automáticos |
| Un chat enorme (cientos de MB) | El medidor solo lee lo nuevo de cada mensaje: tarda centésimas de segundo |
