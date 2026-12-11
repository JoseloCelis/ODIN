# Barrido de radio de la etapa ⑦ (#191)

El barrido de `estimar_radio_dominante` se lleva 38-48 s de cada corrida de círculo
(87-89 %) y el arco lo paga sin poder medir. Este documento entrega primero el desglose
interno del barrido y después la reducción, sin cambiar ninguna medición.

## Specs

**S1 — El desglose interno del barrido es visible como sub-etapas propias.**
Criterio de cierre del issue, verbatim: «El informe de #184, sobre las mismas siete
imágenes, muestra ⑦ por debajo de su valor actual **y con el desglose interno ya visible**
como sub-etapas propias.»

Las sub-etapas las informa `CronometroEtapas` (`utils/tiempos.py`) por
`with cronometro.etapa(nombre)`, de modo que aparecen en la misma línea de `registro.info`
y se acumulan si el barrido se repite. Nombres: `⑦.1 Bordes del barrido`,
`⑦.2 Barrido grueso`, `⑦.3 Refinado fino`.

`models/` no importa `utils/`: el cronómetro entra como parámetro opcional y se usa por
pato (sólo necesita `.etapa(nombre)` como manejador de contexto). Sin cronómetro, el
barrido funciona igual. Lo exige §6.1 de `AGENTS.md` (aislamiento puro del modelo) y
mantiene el reloj inyectable para los tests.

**S2 — Las mediciones no cambian.**
Criterio de cierre del issue, verbatim: «**Las mediciones no cambian**: mismo radio
ajustado, mismo centro, mismo `pv` y misma cobertura en las imágenes que hoy miden,
comparados numéricamente contra `main`.»

Compromiso verificable: el triple `(radio, pico, ambigüedad)` de
`estimar_radio_dominante` y los centros `(x0, y0, n)` de `hough_circles_vectorizado`
salen **idénticos** a los medidos en `main` antes del cambio, sobre las siete imágenes de
#184 y sobre las imágenes sintéticas de la suite.

**S3 — Los casos que hoy fallan siguen fallando por el mismo motivo y con el mismo valor.**
Criterio de cierre del issue, verbatim: «Los casos que hoy fallan siguen fallando por el
mismo motivo y con el mismo valor de ambigüedad (S15 intacto).»

`0.508_1.bmp` (arco DICLECI) debe seguir dando ambigüedad **0,86** y quedar rechazado por
`UMBRAL_AMBIGUEDAD = 0.5`. La constante no se toca.

**S4 — Suite completa en verde; `MEMORY.md` y Engram actualizados.**
Criterio de cierre del issue, verbatim: «Suite completa en verde; `MEMORY.md` y Engram
actualizados.»

**S5 — Non-goals del issue, verbatim:**
«- No cambiar el criterio de ambigüedad S15 ni la semántica de `resolver_radio`.»
«- No tocar la ruta de diámetro declarado por el operador, que ya omite el barrido por
completo.»

## Tasks

| ID | Tarea | Spec | Ruta | Commit |
|---|---|---|---|---|
| T1 | Sub-etapas internas del barrido (`⑦.1`-`⑦.3`) con cronómetro inyectado por pato | S1, S5 | inline | — |
| T2 | Un solo constructor de acumulador: `np.bincount` y ruta magra que sólo devuelve el máximo | S2 | inline | — |
| T3 | Equivalencia numérica: triple y centros idénticos a `main` | S2, S3 | inline | — |
| T4 | Medición de las 7 imágenes, `MEMORY.md`, Engram y PR | S1, S4 | inline | — |

## Log

**L1** — «Checate el handoff en #145, #190 ya quedo mergeado y vamos a darle con #191»

**L2** — «el #145 esta en engram» → handoff leído en Engram (obs 145 sesión de #184, obs
144 tema `odin/tiempos-por-etapa`, obs 121 PR #145). Confirmado en git: `main` estaba un
commit atrás y quedó en `7a9e663` (release 0.13.3, PR #190 mergeado).

**L3** — Plan presentado; el usuario eligió **«A — Plan completo (T1-T4) en una rama»**.

**L4** — «Dale» → autoriza arrancar.

**L5** — El rol `gentle-ai-explore` quedó inutilizable: dos intentos fallaron con «the
relay exited before listening (code 1) — port 8788 is already in use», porque el hijo
arranca su propio relay y el del padre ya ocupa el puerto. Se leyó el código inline como
fallback acotado, reportado al usuario.

**L6** — Hallazgo de lectura que fija el alcance de T2: la etapa ⑦ sólo conserva
`accumulator.max()`, pero cada una de las ~80 llamadas construye además el
`maximum_filter(size=20)` sobre 15,1 Mpx y la máscara de picos, que se descartan.

**L7** — Equivalencia verificada contra `main` real, no contra una expectativa escrita a
mano: se importó `git show main:.../hough_circles.py` en un directorio temporal y se
comparó radio por radio sobre los bordes reales de las 4 imágenes de círculo
(`/tmp/equiv_191.py`). Resultado: **47 radios por imagen, 0 máximos distintos**, acumulador
completo idéntico, centros `(x0, y0, n)` idénticos y triple `(radio, pico, ambigüedad)`
idéntico en las cuatro. `0.508_1` conserva 0,8571 y sigue rechazado por S15 (S3).

**L8** — Suite completa: **678 passed, 1 skipped, 1 xfailed**.

**L9** — El golden del controlador de `/tmp/golden_barrido.py` contó 74 acumuladores por
barrido (la estimación de lectura era ~80) y confirmó los triples de `main`
(`img200` 857,99/151/0,1788 = 1716,0 px de diámetro, `0.127_1` 1084,16, `0.508_1` 0,8571,
`img150` 0,5424). Ese contador cayó a 1 tras el cambio **por diseño**: el barrido ya no
pasa por `hough_circles_vectorizado`. Por eso la prueba de equivalencia de L7 no usa ese
golden: compara las dos implementaciones directamente.
