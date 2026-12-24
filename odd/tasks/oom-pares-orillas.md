# ODD: fix OOM matriz (N,K) en pares_orillas (⑩–⑪)

Fix de memoria: `distancias_perpendiculares` materializa la matriz (N, K) de distancias y con
Imag0000.bmp completa (733.393 bordes, K=2.370 picos) pide 13,9 GB; el kernel mata el proceso.
Diagnóstico completo en Engram obs 169 (topic `odin-oom-pares-orillas-imag0000`). Flujo: issue →
rama `fix/oom-pares-orillas` → PR.

## Specs

- S1: «el fix va en pares_orillas.py (evitar N×K completa o procesar por bloques)» — ninguna ruta
  de selección/asignación (`seleccionar_trazo_por_intensidad`,
  `seleccionar_trazos_por_intensidad`, `intensidad_interior`, `mejor_direccion_trazo`,
  `mejor_direccion_trazos`, `_desviaciones_de_pares`, `asignar_puntos_a_orillas`) materializa la
  matriz (N, K); `distancias_perpendiculares` queda intacta como API pública.
- S2: «con test de regresión» — (a) test que hace fallar cualquier llamada a
  `distancias_perpendiculares` desde las rutas de selección/asignación; (b) test de igualdad
  exacta (`np.array_equal`) de la asignación de vecino más cercano contra `np.argmin` de la
  matriz, para theta única (ordenada y desordenada), thetas mezclados, empate equidistante, rhos
  repetidos, K=1 y N=0; (c) `asignar_puntos_a_orillas` e `intensidad_interior` con y sin matriz
  dan exactamente lo mismo.
- S3: «verificación de que 600mm_Imag0000.bmp siga en 58,3x px» — el test de fixture 600mm
  (ancho 58,2/58,4 px según MEMORY.md) sigue pasando tras el fix.
- S4: suite completa `python3 -m pytest tests` sin fallos nuevos.
- S5: «¿No hay un issue para este fix, rama y PR?» — issue en GitHub que el PR cierra
  (`Closes #N`), rama `fix/oom-pares-orillas`, PR a `main` con checks `test`/`security`.

## Tasks

- T1 (S1): refactor sin matriz en pares_orillas.py — worker (gentle-ai-worker), commit `fix(procesamiento)`.
- T2 (S2): tests de regresión e igualdad en tests/unit/Procesamiento/test_pares_orillas.py — worker, mismo commit que T1.
- T3 (S3): verificación con fixtures 600mm/Imag0000 — parent, HEADLESS (no es pytest): 600mm → 58,24/58,38 px exacto (multi-trazo L6).
- T4 (S4): suite completa — parent: 885 passed, 1 xfailed.
- T5 (S5): issue + push + PR — parent.

## Log

- L1 (petición original, verbatim): «Fix de memoria en ⑩–⑪ — odin-oom-pares-orillas-imag0000 (obs 169): distancias_perpendiculares arma la matriz (733393, 2370) = 13,9 GB en Imag0000.bmp completa con Recta; el fix va en pares_orillas.py (evitar N×K completa o procesar por bloques) con test de regresión y verificación de que 600mm_Imag0000.bmp siga en 58,3x px.»
- L2: «estamos trabajando en main, ¿No hay un issue para este fix, rama y PR?» → se agrega el flujo issue/rama/PR (S5) y se ramifica desde `4843af6` (v0.21.0).
- L3: «Todo lo estas haciendo inline es necesario?» → descubrimiento delegado a `gentle-ai-explore` e implementación a `gentle-ai-worker`; el padre conserva issue/rama/PR/verificación.
- L4 (verificación S3/S4/S5, 2026-12-23): suite completa 885 passed, 1 xfailed; 48 tests de `test_pares_orillas.py` + `test_pares_orillas_prop.py` (incluye S2a/S2b/S2c: 0 llamadas a `distancias_perpendiculares` en selección/asignación, igualdad bit-exacta vs `np.argmin` de matriz, igualdad con/sin matriz). Fixtures headless ①–⑪: 600mm → θ=0, 2 pares, contraste 78,14, anchos **58,24/58,38 px** (igual que multi-trazo L6); 500mm → 37,45 px; HL3-1000 → 171,71/172,79 px; HL3-1000_Imag0047 → 171,74/172,84 px. Repro OOM con `ulimit -v 6.5G`: antes moría con `_ArrayMemoryError` 13 GiB en la matriz; ahora completa en 3–4 s con RSS pico 2,2 GB.
