# roadmap-migracion — plan de migración de `CodigoMatlab/`

> Estado verificado contra `CodigoMatlab/` y `src/odin/` el 2026-12-01. Este documento
> no absorbe ningún spec de `.kiro/specs/`: fija el orden y el alcance del port que falta.
> La fuente de verdad es `CodigoMatlab/circle_detector.m` (469 líneas), el driver maestro
> del autor original: de ahí salieron todas las etapas ya portadas.

## S0 — Criterio de orden

Las fases se ejecutan en este orden: **círculo, variantes de detección, salida,
Zernike**. El orden lo fija el usuario (`L1`), no el tamaño de cada archivo. La regla de
selección dentro de cada fase es una sola: **migrar sólo lo que no esté ya resuelto en
`src/odin/`**, y archivar el resto sin borrarlo.

## S1 — Lo ya migrado queda fuera de alcance

Verificado archivo por archivo; la columna derecha es el destino real del port.

| Origen (`CodigoMatlab/`) | Destino (`src/odin/`) |
|---|---|
| `Conv2D.m`, `ConvC.m`, `ConvR.m` | `Preprocesamiento/models/convolucion.py` |
| `DerivGauss.m` | `Preprocesamiento/models/deri_gauss.py` |
| `MagFase.m` | `Preprocesamiento/models/mag_fase.py` |
| `NonMaxSupInterpolation.m`, `NonMaxSupDTh.m` | `Procesamiento/models/non_max_sup.py` |
| `MtoOtsu.m` | `Procesamiento/models/otsu_rosin.py` |
| `DThEdgeTrack.m`, `EdgeTrack.m` | `Procesamiento/models/edge_track_hyst.py` |
| `houghCircles.m`, `houghcircle.m` | `Procesamiento/models/hough_circles.py` |
| `findCircle.m` | `Ajustes/models/find_circle.py` |
| `Circulo_simple.m` | `Ajustes/models/circulo_simple.py` |
| `houghLines.m` | `Procesamiento/models/hough_lineas.py` |
| `Linea_robusta.m` | `Ajustes/models/linea_robusta.py` → `linea_robusta` |
| `Linea1.m` | `Ajustes/models/linea_robusta.py` → `linea1` |
| `linea.m`, `lineaMC.m` | `Ajustes/models/linea_robusta.py` → `linea_mc` |
| `dist_p_recta.m` | `Ajustes/models/linea_robusta.py` → `dist_p_recta` |
| `EucSpace.m` | `Ajustes/models/linea_robusta.py` → `euc_space` |
| `separaPuntos.m` | cubierto por `Ajustes/models/trazo_linea.py` + `Procesamiento/models/pares_orillas.py` |
| `RecortarIM.m` | `utils/handleImage.py` → `recortar_imagen` |

El frente de detección del driver (`circle_detector.m:108-135`: `DerivGauss` → `MagFase`
→ `NonMaxSupInterpolation` → `MtoOtsu` → `NonMaxSupDTh` → `EdgeTrack`) es hoy el pipeline
vivo de `controllers/main_controller.py`.

## S2 — Fase 1: círculo robusto

**Estado: T1 y T2 hechos** (`src/odin/Ajustes/models/circulo_robusto.py` + dos suites,
en la cadena de PRs `migracion/01-circulo-mc` → `02-circulo-robusto`). Es la rama `geometria==0` del driver. Alcance y specs
viven en [`odd/tasks/circulo-robusto.md`](../tasks/circulo-robusto.md); `Circulo_3P` queda
diferido hasta que la UI tenga el modo de tres puntos, y el cableado al controlador es
tarea aparte (el modelo entra solo).

| Archivo | Líneas | Estado | Porqué |
|---|---|---|---|
| `Circulo_MC.m` | 44 | **migrar** | Refinamiento geométrico de Gauss-Newton (centra en el centroide, luego `JᵀJ·sol = Jᵀ(-d)` hasta `√(px²+py²+pr²) ≤ 1e-12`). Verificado ausente: `grep -iE "gauss.?newton\|jacob" src/` no devuelve nada. |
| `Circulo2.m` | 61 | **migrar** | Poda iterativa por banda sobre `Circulo_MC`. Es el ajuste **por defecto** del driver (`circle_detector.m:233`); hoy sólo tenemos el camino `simple`. |
| `Circulo_3P.m` | 33 | **diferido** | Círculo exacto por 3 puntos: sistema lineal `[x y 1]·[x1 x2 x3]ᵀ = -(x²+y²)` (`Circulo_3P.m:13-17`), sin constantes. Se invoca de verdad (`circle_detector.m:187`, no comentado), pero la UI no tiene modo de tres puntos: sería modelo sin consumidor. |
| `Circulo.m` | 82 | **archivar** | Kåsa con banda fija de 13 px y paso 1: el ajuste algebraico ya está en `circulo_simple.py` (con guarda de condición normalizada 3.0) y la poda la reemplaza `Circulo2`. |
| `Circulo1.m` | 68 | **archivar** | Kåsa con banda descendente fija: `banda=39; step=1; while np>0.2*nr && banda>=1` (`Circulo1.m:7-9`), que resta `step` a la banda por vuelta. Lo reemplaza `circulo_robusto`, que deriva la banda del ruido medido. |

Restricciones que el port debe respetar:

1. **Sin constantes en px.** `banda = 65` y `step = 0.1` heredados son 647 iteraciones y un
   paso que decide el resultado. Medido: esa banda retiene 1690 de 3000 inliers con σ=0.5 px
   y 700 con σ=2, con error de radio hasta 0.119 px; la política relativa retiene 2661–2934
   en 4–12 iteraciones. Detalle en `odd/tasks/circulo-robusto.md`, S4.
2. **Centrado obligatorio.** `Circulo_MC` centra la nube antes de ajustar y la devuelve al
   origen después. Ya sabemos por qué importa: Kåsa sobre coordenadas crudas da residual
   `2.4e-06` con desplazamiento `1e6`, contra `1.8e-11` centrado.
3. **Vectorizar** residuales y acotar las iteraciones de Gauss-Newton con tolerancia y
   máximo explícitos.
4. **`pv` conserva su semántica**: `max(res) - min(res)` sobre los puntos válidos, igual
   que `circulo_simple.py` y `Circulo2.m:46`.

## S3 — Fase 2: variantes de detección y rectas residuales

**Estado: inventario cerrado, cero archivos pendientes de migrar.** Es el barrido del resto del
directorio, archivo por archivo: el resultado es **0 migrar, 2 diferir, el resto archivar**, porque
los algoritmos con valor ya están portados con mejor calidad que el original.

| Archivo | Líneas | Estado | Porqué |
|---|---|---|---|
| `canny_detector2.m` | 149 | **archivar** | Prototipo reducido de `circle_detector.m`, no un algoritmo distinto: `DerivGauss(I,7)` (kernel 7×7, contra el 5×5 ratificado), umbral fijo `0.4/0.16` sobre magnitud normalizada (contra Otsu automático), NMS por 4 sectores sin interpolación, histéresis de **profundidad 1** (`find(gnh>0)` una sola vez antes del bucle), sin Hough y con rutas Windows hardcodeadas. |
| `findLineas.m` | 51 | **diferido** | Agrupa píxeles de borde en segmentos por filas y los parte cuando `std(A) > umbral && xIndex(cnt)-xIndex(cnt-1) >= ancho*0.20` (`findLineas.m:37`); umbrales normalizados, no px. Sus dos únicas llamadas están comentadas (`circle_detector.m:310-311`) y **no** es Hough: el port ya mide rectas con `hough_lineas.py` + `linea_robusta.py` + `trazo_linea.py`. Sin consumidor no se migra. |
| `Track.m` | 41 | **archivar** | Histéresis **recursiva**: `FindConnectedWeakEdges` se llama a sí misma por vecindad 3×3 (`Track.m:34`) y sube `RecursionLimit` a 10000 (`Track.m:5`). El port ya tiene la versión no recursiva (`edge_track_hyst.py`) y AGENTS.md §6.1 prohíbe la recursiva: migrar esto sería un retroceso. Llamada sólo en comentarios (`circle_detector.m:222`). |
| `mascara.m` | 11 | **archivar** | Máscara binaria que anula un borde de `px` píxeles (`mascara.m:7-10`); el `18` vive en el llamador. Sin consumidor: las dos llamadas están comentadas (`circle_detector.m:82,189`). Se escribe en dos líneas de slicing si aparece el caso. |
| `soloBordes1.m` | 33 | **archivar** | Script interactivo, no algoritmo: rutas Windows fijas (`:3,6`), dibuja rectas y guarda figuras con `xlswrite`. Es Fase 3 (salida), y del original, no del producto. |
| `soloBordes.m` | 4 | **archivar** | Envoltorio de una línea: `puntos = load(nombre)`. Sin contenido algorítmico; llamada comentada (`circle_detector.m:86`). |
| `Copy_of_NonMaxSupDTh.m`, `Copy_of_RecortarIM.m`, `NonMaxSupInterpolation - copia.m`, `DThEdgeTrack seguidor.m`, `houghCircles.asv` | — | **archivar** | Copias y borradores del propio autor; sus originales ya están migrados. |
| `prueba.m`, `prueba.fig`, `new.txt`, `result.m`, `hs_err_pid9796.log` | — | **archivar** | Artefactos de sesión y un volcado de JVM; no son código del producto. |

## S4 — Fase 3: salida y medición

**Estado: cerrada** (issue #100). La capa de salida y su disparo desde la UI están en `main`, liberados por PRs.
La especificación de la fase es `odd/tasks/fase3-salida.md` (S1-S13, T1-T6). Entregado:
`MedicionCirculo` (#114, `43da9be`, v0.7.0), escritores CSV (#115, `d2556f3`, v0.8.0) y
XLSX (#122, `2a707c3`, v0.9.0). **Entregado y en `main`**: el ítem de export en el `MenuButton` con su diálogo (T4, #119), el
cableado de `_rama_circulo` y `_rama_recta` a la capa de salida (T5, #119) y la verificación
del círculo contra patrón (T6, #120). Del original, `Escribe.m` (59 líneas) y los `fprintf` de `circle_detector.m`
(export de `r`, `pv`, `x`, `y` y el bloque de `PLineas`) dejan de ser la referencia: el
esquema del port ya está fijado en las columnas de los escritores. Los boards de diseño
marcan el export como `PROPUESTA` y seguirá así hasta que T4-T5 entren.

## S5 — Fase 4: momentos de Zernike

**Estado: no es migración — transferida a #151 (mejoras y extensiones), issue #101.**
`ZernikeMomentos.m`, `PolinomiosRadial.m` y `TermRegular.m` existían en MATLAB, pero como
código sin verificar (ni siquiera se comprobó que compilara): no son una migración de algo
que funcionaba. **No inicia hasta cerrar la épica #140** (diseño UI/UX).
El andamio ya existe y lo declara: `strategies/base_strategy.py` dice que la clase está
para alojar "métodos de detección alternativos —como los momentos de Zernike—", y
`circle_detector.m:103` lo tiene invocado y comentado. Es la única fase que añade un
algoritmo nuevo (borde subpíxel por momento) en lugar de una política de ajuste.

## S6 — Honestidad del inventario

**Los siete archivos que este documento declaraba sin leer ya se inspeccionaron**
(`Circulo1.m`, `Circulo_3P.m`, `findLineas.m`, `soloBordes.m`, `soloBordes1.m`, `Track.m`,
`mascara.m`): no queda ninguno en estado "por clasificar". El inventario se cerró leyendo cada
archivo, no por inferencia del nombre ni del tamaño — y esa lectura cambió dos veredictos que el
nombre sugería: `Track.m` parecía migrable y es una histéresis recursiva que el port ya resolvió
sin recursión, y `mascara.m` parecía una utilidad viva y no tiene ningún consumidor.

## Log

**L6** (clasificación asistida, 2026-12-01): los siete archivos que el inventario declaraba sin
leer se clasificaron con un explorer y **se verificaron uno por uno** antes de escribirlos acá.
Dos veredictos cambiaron respecto de lo que la lectura rápida proponía: `Track.m` venía como
"migrar" y es una histéresis **recursiva** que el port ya reemplazó por la no recursiva, así que se
**archiva**; `mascara.m` venía como "migrar" y no tiene ningún consumidor (sus dos llamadas están
comentadas), así que se **archiva**. Resultado de la fase: **0 migrar, 2 diferir, 5 archivar**, y
ningún archivo queda en "por clasificar".
**L1** (usuario, 2026-12-01): "Vamos en este orden Fase 3, Fase 4, Fase 5, Fase 2. Ahora
solo reenumeralas. despues busca las diferencias entre canny_detector y canny_detector2.
esto para ver que si vale la pena migrar y que no. A bote pronto deberiamos iniciar con
Circulo2.m, pero verificando que lo que se hace ahi no lo hemos hecho ya" — de ahí el
orden S2→S5 y la reenumeración.

**L2** (usuario, 2026-12-01): "Perdon es circle_detector.m vs canny_detector2.m.
circle_detector era mi principal" — mueve la comparación al driver maestro y confirma que
`Circulo2.m` es la rama por defecto del círculo.

**L3** (usuario, 2026-12-01): "Hay que dejar escrito como odd/specs/roadmap-migracion.md +
espejo en docs/odd/. Seguido de esto establecemos el alcance de la Fase 1" — autoriza este
documento y deja el alcance de S2 para la conversación siguiente.
