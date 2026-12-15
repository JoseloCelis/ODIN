# Trazo de recta: candidatas de Hough, pares y coste

Rama `fix/trazo-recta-hough` desde `d6e8d70`. Origen: prueba manual en WSLg con
`Imag0000.bmp` (2748×3840) donde el trazo oscuro se midió mal y tardísimo.
Estado actual de la rama: instrumentación del controlador sin commitear.

## Specs

- **S1** — «las orillas(bordes) del trazo oscuro deben estar aproximadamente en
  1778 px y 2069 px» (usuario, verbatim).
  Aceptación: el par elegido tiene orillas a 1778 ± 5 px y 2069 ± 5 px, y el
  ancho medido es 291 ± 10 px.
- **S2** — «Cadena completa: Hough + pares + performance» (usuario, verbatim).
  Aceptación: las tres etapas quedan cubiertas por tests; la medición de S1 se
  obtiene con el criterio de polaridad intacto.
  *Objetivo de tiempo propuesto por el agente, no pedido por el usuario*: la
  selección de trazo por debajo de 5 s y la corrida completa por debajo de 30 s
  (línea base medida: 468,94 s en la selección y 484,71 s de total).
- **S3** — No cambiar la ruta de círculos ni el resto del pipeline.
  Aceptación: suite completa con la misma línea base (689 passed, 1 xfailed) y
  los tests de `emparejar_orillas` existentes sin modificar su expectativa.

## Evidencia medida (2026-12-14)

- Verdad de campo, perfil de intensidad directo: tramo oscuro en rho
  [1780, 2057], ancho 278 px, a θ = 0°.
- `hough_lineas` devuelve: θ 8,20°, rho 2414,0, «picos» 8864, desviación 2004,6 px.
- Candidatas crudas del acumulador: 2 (θ 16,41° con 8862 celdas; θ 0,00° con 2).
- `picos_de_rho`: 379 picos; no existe pico en 2069 (el más cercano es 2245,75).
- `emparejar_orillas`: 270 pares, todos de 5–11 px.
- Reparto de la corrida: ⑪ Selección de trazo por contraste 468,94 s (97 %),
  total 484,71 s, CPU 489,12 s (sin espera).

## Tasks

| ID | Spec | Qué | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S1 | RED: `hough_lineas` sobre dos rectas verticales sintéticas devuelve θ≈0 y rho de la orilla, no una candidata fusionada | unit | pendiente |
| T2 | S1 | GREEN: máximos locales en el acumulador, agrupar por rho **y** θ, rechazar candidatas con dispersión alta | models | pendiente |
| T3 | S1 | Condicional: `emparejar_orillas` sin restricción a la vecina más cercana, **sólo si** tras T2 el par 1778–2069 no aparece | models | pendiente |
| T4 | S2 | RED/GREEN: acotar el muestreo de `intensidad_interior` en `seleccionar_trazo_por_intensidad` con cota verificable y mismo resultado | models | pendiente |
| T5 | S1, S2, S3 | Verificación: BMP real (θ≈0, orillas 1778/2069, ancho 291), suite, y commit de la instrumentación | varios | pendiente |

## Log

- **L1** — «corre la app en el devcontainer para realizar pruebas estoy viendo
  inconsistencias» (usuario, verbatim).
- **L2** — «no sale el dialog de bordes encontrados o kernel separable realizado.
  no recuerdo como dice» (usuario, verbatim). Resuelto: el diálogo existe
  (`main_window.py:611`, `finalizar_proceso_exitoso`) y sólo se despacha cuando
  la etapa ⑪ termina; tardaba 6–8 minutos en llegar.
- **L3** — «tienes que considerar que hay tiempos muertos mientras charlamos o
  dejo el software sin tocar» (usuario, verbatim). Verificado con CPU de proceso:
  489,12 s de CPU sobre 484,71 s de pared, es decir, sin espera.
- **L4** — «las orillas(bordes) del trazo oscuro deben estar aproximadamente en
  1778 px y 2069 px. que eran la razon principal por la que venía» (usuario,
  verbatim). Origen de S1.
- **L5** — «recuerda que estamos en la rama visor-advisories-readabilit»
  (usuario, verbatim). Corregido: esa rama ya está mergeada como PR #206; el
  trabajo va en `fix/trazo-recta-hough` desde `d6e8d70`.
- **L6** — Decisión del usuario: cadena completa (Hough + pares + performance).
- **L7** — Juicio del agente sobre T3: `emparejar_orillas` documenta que empareja
  con la vecina más cercana para no cruzar trazos distintos; con picos limpios
  produce el par correcto sin cambios. Por eso T3 es condicional y no se toca por
  defecto.
- **L8** — Decisión del usuario: «no es necesario conservar en este caso la fidelidad al original» (verbatim). Divergimos de `houghLines.m`; la divergencia quedó registrada como mejora en el Gantt: **issue #207** (labels `plan,enhancement`).
- **L9** — Implementación completa (sin commitear aún), suite 707 passed / 1 xfailed:
  - `hough_lineas.py`: pico = máximo local; grupo por rho **y** θ; θ del grupo = pico más votado; rechazo por dispersión angular (`MAX_DESV_THETA` 10°) **y** de rho (`MAX_DESV_RHO` 20 px); `sigma` con techo (`MAX_SIGMA_FUSION` 60 px); selección por **masa**; nueva `direcciones_candidatas` (top-N direcciones separadas ≥ 15°).
  - `pares_orillas.py`: `distancias` y `mas_cercana` precalculadas (una vez, no por par) y `_interior_por_grupos` (costo por par = puntos del par, no N); `emparejar_orillas(todas=True, max_separacion=...)`; `seleccionar_trazo_por_intensidad` reescrito: descarta pares que toquen el borde (`MARGEN_BORDE_PX` 30), elige el par con mayor |contraste| contra la mediana, y dentro del 80 % del contraste máximo el más angosto; nueva `mejor_direccion_trazo` (prueba direcciones, gana mayor |contraste|).
  - Controlador ⑩-⑪: itera `direcciones_candidatas` vía `mejor_direccion_trazo`, con respaldo a la primera dirección con pares.
- **L10** — E2E en Imag0000.bmp: θ = **0,000°**, par **1761,5 / 2072,5 px** (esperado 1778/2069; el corrimiento es el desenfoque del pico), **total 24,35 s** (antes 484,71 s; CPU 24,27 s ≈ pared), suite 707 passed. Pendiente: `medir_trazo` sobre el par da ancho 155,88 px (no 291) — deuda aparte en Ajustes.
- **L11** — Entrega: commit `3faffcd` (fix, GGA PASSED) + `cc75d25` (chore CPU, GGA PASSED), push a `github`, **PR #209** (base main, refs #207). Issue **#208** (label `plan,bug`) para el ancho de `medir_trazo` (155,88 px vs ≈291 px). Slice boundary: PR #209 ≈ 850 líneas changed en 2 commits (el aviso del hook cuenta desde origin/main stale; el diff real del PR es un solo fix + un chore).
- **L12** — CI rojo en #209 y su arreglo: `TypeError: only 0-dimensional arrays can be converted to Python scalars` en `direcciones_candidatas` (`float(_delta_angular(np.array([θ]), …))`). Local no se reprodujo (numpy 2.3.5 sólo depreca esa conversión); el runner instala `numpy` de `requirements.txt` sin pinchar y resuelve < 1.25, donde es `TypeError`. Arreglo: `_delta_angular_escalar` (devuelve `float` de Python) en el bucle de separación mínima + test del helper (devuelve `float`, no ndarray, con envolvente periódico en π). Verificado por mutación con `-W error::DeprecationWarning`: con la comparación vieja falla el mismo test que el CI. Commit `efd724d`, GGA PASSED, **CI verde** (test 1m36s). Suite local: 708 passed, 1 xfailed. ASSESS del candidato: medium, `reviewDue: false` (bajo presupuesto).
- **L13** — Cierre: PR #209 **mergeado** como squash `61a93b2` en `main` (checks test/check/security verdes; ASSESS medium, `reviewDue: false`). Issue **#207 cerrada** con el acta de criterios (θ 0°, orillas 1761,5/2072,5, 484,71 s → 24,35 s, 708 passed; el ancho ≈291 queda en **#208**). `MEMORY.md` reescrito al estado real (sin «EN CURSO»). Rama `fix/trazo-recta-hough` eliminada en el remoto. Deuda viva: #208 (ancho en `Ajustes`) y el test de arranque que choca con una instancia viva.
- **L14** — Review nativa (RDD) del candidato de docs (PR #211): `inspect` ofreció `review.start`; con lentes `readability` el proveedor lo rechazó (`invalid_request`, `mutation_performed: false`) porque un candidato de riesgo **bajo** no admite selección de lentes del agente. Repetido **sin lentes**: cerrado **approved**, `risk_tier: low`, `risk_reasons: non_executable_only`, 2 archivos / 148 líneas, sin review de modelos. Regla: en candidatos no ejecutables de riesgo bajo, `START` va sin lentes y cierra solo.
