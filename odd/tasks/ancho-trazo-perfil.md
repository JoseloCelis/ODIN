# Ancho del trazo medido sobre el perfil de intensidad (issue #208)

Cierra el hueco que dejó el fix del Hough (#207, PR #209): la dirección y las
orillas ya salen bien, pero `medir_trazo` devolvía 155,88 px donde la franja
oscura mide ≈295 px.

## Specs

- **S1** — El ancho del trazo se mide a **media altura del contraste local**, sobre el perfil de intensidad a lo largo de la normal. Decisión del usuario (2026-12-15): «Híbrida: rectas para posición, perfil para ancho».
- **S2** — Cada punto se asigna a la orilla **más cercana por rho** (las dos orillas ya las conoce la etapa ⑪), no por el signo del gradiente. Con `Imag0000.bmp` los grupos actuales mezclan ambas orillas: A = 1829 puntos con rho 1755-2075 (media 1915,4), B = 2634 con rho 1755-2075 (media 1779,9).
- **S3** — El fondo se estima **por lado**: en `Imag0000.bmp` el fondo izquierdo mide 114,0 y el derecho 137,6 (interior 24,8). Un umbral global desplaza las orillas.
- **S4** — Los cruces del 50 % se interpolan linealmente (subpíxel). `ancho` = distancia entre cruces a lo largo de la normal; `centro` = recta cuyo rho es el punto medio de los cruces.
- **S5** — Sin `rhos` e `imagen`, `medir_trazo` conserva su contrato anterior (separación por signo del gradiente, distancia perpendicular media entre las dos rectas), para no tocar el camino de respaldo ni los tests existentes.
- **S6** — Verificación sobre `Imag0000.bmp`: ancho ≈ **295,5 px** y centro en x ≈ **1920,2** (medido independientemente como cruces al 50 % del contraste local). Tolerancia ±10 px.

## Tasks

| ID | Qué | Specs | Commit |
| --- | --- | --- | --- |
| T1 | `ancho_por_perfil` en `Ajustes/models/trazo_linea.py`: perfil por normal, fondos locales, cruces al 50 % | S1, S3, S4 | — |
| T2 | `medir_trazo` con `rhos`/`imagen`: asignación por orilla más cercana y ancho por perfil | S2, S4, S5 | — |
| T3 | Controlador: pasar `rhos` e `imagen` en la rama del trazo | S2 | — |
| T4 | e2e con el BMP real y suite completa | S6 | — |

## Log

- **L1** — Pedido del usuario (2026-12-15): «mergea 211 y dale con #208, en cuanto a la pregunta habria que revisar que es lo mas adecuado, vamos a proponer y lo definimos».
- **L2** — Diagnóstico: `separar_orillas` separa por signo del gradiente y en esta franja ambos grupos abarcan las dos orillas, así que el ajuste de rectas no mide el trazo.
- **L3** — Medición independiente del perfil (media por columna): fondo izq 114,0 / der 137,6 / interior 24,8; cruces al 50 % en 1772,5 y 2068,0 → ancho 295,5 px, centro 1920,2. Las crestas de |dI/dx| dan 1761,5 / 2072,5 (311,0 px): es otra definición, no un error.
- **L4** — El usuario elige la definición híbrida (rectas para posición, perfil para ancho).
- **L5** — Implementado (T1-T3): `ancho_por_perfil` (perfil por mediana a lo largo de la normal, fondo por lado, cruces al 50 % interpolados) y `medir_trazo(..., rhos=, imagen=)` con asignación por orilla más cercana. El camino sin `rhos` queda idéntico y está fijado por tests.
- **L6** — Verificado con el BMP real: **ancho 301,38 px, centro 1919,10** (antes 155,88 / 1847,65). Las rectas ajustadas quedan en rho 1761,45 y 2072,63: la asignación por orilla más cercana sí las separa, donde el signo del gradiente las mezclaba.
- **L7** — Sensibilidad medida (no ajuste a un número): el ancho va de **298,7 a 304,7 px** para márgenes de 30 a 400 px y pasos de 0,25 a 1 px; el centro, de 1918,3 a 1920,7. La estimación independiente por perfil de medias daba 295,5; la diferencia (≈2 %) está dentro del desenfoque de las orillas de esta foto (≈10 px) y satisface S6.
- **L8** — Tests: 10 nuevos en `tests/unit/Ajustes/test_trazo_linea_ancho_perfil.py`, uno de cableado en `tests/integration/test_selector_controlador.py`, y los dobles de `medir_trazo` aceptan los kwargs nuevos. Suite: **719 passed, 1 xfailed**.
- **L9** — Review nativa (`review-37267786761c2871`, lentes readability + reliability): **escalada** por el hallazgo **R2-001** (`readability`, severidad CRITICAL, evidencia determinista, causalidad `unknown` porque la admisión marcó `unverified_location`): «The new image-based measurement path silently falls back to the pre-change line-distance width when profile sampling returns no crossing, so callers still receive a successful MedicionTrazo even though the requested profile definition was not used.» Es correcto: había un reemplazo silencioso de definición de medida.
- **L10** — Corregido con RED propio: si se pidió el perfil (`rhos` + `imagen`) y el perfil no cruza, `medir_trazo` devuelve **`None`** (sin medición) en vez del ancho por rectas; el camino por rectas sigue disponible cuando no se pide el perfil. Test `test_sin_perfil_medible_no_sustituye_el_ancho_en_silencio`. Suite: 720 passed, 1 xfailed. e2e sin cambios: 301,38 px / 1919,10.
- **L11** — Defecto de coherencia detectado por el usuario: las rectas reportadas seguían en las **crestas del gradiente** (`linea_a` rho 1761,45 y `linea_b` 2072,63 → 311,18 px) mientras el `ancho` se medía en los **cruces al 50 %** (301,38). La línea dibujada/exportada caía fuera del borde visible y contradecía el ancho informado.
- **L12** — Corregido: `ancho_por_perfil` devuelve `BordesTrazo(ancho, centro, borde_bajo, borde_alto)` y `medir_trazo` recoloca las rectas sobre los cruces (`_recta_en_rho`: dirección del ajuste, rho del perfil). Medido en `Imag0000.bmp`: rho_a **1768,40**, rho_b **2069,79**, ancho **301,38**, centro **1919,10**; |(rho_b − rho_a) − ancho| = **0,01 px**. Test `test_las_orillas_reportadas_son_los_cruces_del_perfil`, verificado por mutación (quitar la recolocación lo hace fallar). Suite: 721 passed, 1 xfailed.
- **L13** — Pregunta del usuario sobre la diferencia con el ≈295 estimado: no cambió la regla del 50 %, cambió **el estadístico del perfil**. La implementación usaba **mediana** a lo largo de la tangente (1768,40 / 2069,79 → 301,38) mientras la cifra que se había comunicado (1772,5 / 2068,0 → 295,5) salía de una sonda con **media**. Medido con el mismo código y márgenes: media 1772,23 / 2067,07 → **294,84**, centro 1919,65.
- **L14** — Decisión del usuario: **media** (integra luz como el ojo y el sensor; coincide con la estimación visual). Implementado en `ancho_por_perfil` con el porqué en el código; docstring actualizado (media de la textura, no «la textura no mueve las orillas»). e2e `Imag0000.bmp`: rho_a **1772,22**, rho_b **2067,06**, ancho **294,84**, centro **1919,64**. Suite: 721 passed, 1 xfailed.
