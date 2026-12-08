# Relevo de chat · dak-relevo-chat

¿Tus chats largos con Claude te gastan tokens, se ponen lentos o se le olvidan cosas? Es porque **cada vez que Claude responde vuelve a leer todo el chat**: entre más largo, más tokens gasta cada mensaje. Esta skill pasa tu trabajo a un **chat nuevo y limpio** sin perder el hilo: deja una nota de relevo corta (solo lo que importa), abre el chat nuevo y ese chat arranca sabiendo exactamente en qué ibas.

- **Te avisa antes de que Claude "compacte" tu chat:** Claude Code ya resume solo los chats largos (desde diciembre de 2026, cerca de los 400 mil tokens) y en ese resumen automático se pierden detalles. El medidor sabe dónde lo hace en TU cuenta, mide cuánto ahorrarías (según tus conectores), aprende de tus «ahora no» y te lo ofrece en el momento justo, no en un punto fijo: cuando acabas de cerrar algo, cambias de tema o vuelves después de un rato, nunca a media tarea, y con números ("cada respuesta vuelve a leer ~300 mil tokens; uno nuevo arranca con ~60 mil. ¿Lo paso a un chat nuevo?"). Si le dices «ahora no», lo respeta: no te persigue aunque sigas pasados los 400 mil, y solo vuelve a preguntar si algo cambió de verdad. No tarda nada aunque tu chat sea enorme.
- **Arranque automático:** el chat nuevo recoge la nota solo, aunque lo abras a mano o uses `/clear`.
- **Historial:** guarda las últimas 10 notas de cada proyecto (cada proyecto la suya, aunque dos se llamen igual). Pregunta «¿qué hicimos la vez pasada?».
- En la app de escritorio abre el chat nuevo y te pregunta con botones si archiva el viejo.

Incluye una **mini guía interactiva** de unos 5 minutos (3 pasos): mides tu chat, haces tu primer relevo y ves que el chat nuevo sabe todo.

Hecha por [@dakexplica](https://www.tiktok.com/@dakexplica) · Gratis.

## Lo que necesitas
- **Claude Code** (app de escritorio o terminal), en Mac, Windows o Linux. También sirve en la app de Claude (claude.ai), sin los avisos automáticos: ahí te deja la nota lista para pegar.
- **Python 3.7 o más nuevo.** En Mac viene con las herramientas de Apple; si te falta (en Mac o en Windows), la skill te dice cómo ponerlo gratis y te pide permiso antes.
- Nada más. La skill revisa si tienes todo y **te pide permiso** antes de instalar los avisos automáticos.

## Instálala

**Con Claude Code**, pega esto:

```
Instala la skill dakexplica/dak-relevo-chat con `npx skills@1.9.1 add dakexplica/dak-relevo-chat`, revisa con su Paso 0 si me falta algo (pídeme permiso antes de instalar) y cuando esté lista, pregúntame si quiero la guía.
```

O el comando directo:

```bash
npx skills@1.9.1 add dakexplica/dak-relevo-chat
```

**En el chat normal de Claude** (claude.ai o la app, pestaña Chat): descarga el `.zip` de la última versión (Releases, a la derecha). En Claude, **Configuración → Capacidades** → enciende **Crear y editar archivos**; luego **Personalizar → Skills → + → Subir una skill** y elige el .zip. Ahí no te avisa sola: te deja la nota lista para pegar en el chat nuevo.

## Actualizaciones
Esta skill **no se actualiza sola**, pero te avisa. Cuando empiezas a usarla, mira (en silencio, máximo una vez al día) si hay una versión nueva en este repositorio. **Si no la hay, no dice nada.** Si la hay, al final de lo que le pediste te avisa en una línea y te pregunta si la actualiza; si dices «ahora no», no vuelve a mencionar esa versión. Nunca descarga nada sin tu permiso. Lo que cambia en cada versión está en [CHANGELOG.md](CHANGELOG.md).

También puedes actualizarla tú cuando quieras: dile a Claude «actualiza la skill dak-relevo-chat» o vuelve a correr `npx skills@1.9.1 add dakexplica/dak-relevo-chat`, o descarga el `.zip` más reciente en **Releases**.

## Úsala

```
Usando la skill dak-relevo-chat, haz el relevo
```

También entiende «relevo», «cambiemos de chat» o «este chat ya está pesado».

## Qué es gratis y qué cuesta
La skill es gratis. Corre en tu compu y no usa internet (solo mira una vez al día, en silencio, si hay una versión nueva). Al contrario: te **ahorra** plan, porque cada mensaje en un chat nuevo cuesta mucho menos que en uno largo.

## ¿Algo falla?
- **No me avisa solo:** dile a Claude «corre el Paso 0 del relevo» y acepta instalar los avisos (si venías de la 1.1, vuelve a instalarlos: ahora son 3). Solo avisa cuando cambiar ahorra de verdad (nunca antes de ~100 mil tokens) y en un buen momento (cerraste algo, cambiaste de tema o volviste después de un rato), así que en un chat corto, o a media tarea, es normal que no diga nada.
- **Claude me dijo que ahora compacta cerca de 400 mil en vez de 1 millón:** es normal (Claude Code lo cambió en diciembre de 2026 para gastar menos). No tienes que hacer nada: la skill lo detecta sola y te avisa antes de ese punto.
- **En Windows dice que no encuentra `python3`:** dile a Claude «usa python en vez de python3» y vuelve a correr el Paso 0: los avisos se instalan con la ruta exacta de tu Python.
- **Me avisa muy pronto o muy tarde:** dile «ahora no» cuando te lo ofrezca: lo respeta en ese chat y la próxima vez espera más (y si dices que sí, sabe que iba bien). También se ajusta a mano en `~/.dakexplica/dak-relevo-chat.json`, o pon `"medidor": false` para apagarlo.
- **Quitar los avisos:** dile a Claude «quita los avisos del relevo» (o corre `python3 ~/.claude/skills/dak-relevo-chat/scripts/relevo.py desinstalar`). Antes guarda un respaldo de tu configuración.
- **Quiero la guía otra vez:** «ábreme la guía del relevo».

## Licencia
MIT.

Más herramientas gratis: **[dakexplica.derekavelar.com](https://dakexplica.derekavelar.com)** · [github.com/dakexplica](https://github.com/dakexplica)
