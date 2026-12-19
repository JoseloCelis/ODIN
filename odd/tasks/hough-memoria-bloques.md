# Hough de rectas por bloques: memoria acotada en la etapa ⑪

Rama `fix/hough-memoria-bloques` desde `main` (`ef4366d`). Origen: issue #221
abierta tras reproducir que la rama «recta» sobre una imagen de 3840×2748
(10,6 MP, 733.393 bordes tras histéresis) mata el proceso por OOM o deja WSL
colgado en swap sobre el disco de Windows.

## Specs

- **S1** — «En esta ocación murio, sin embargo, en corridas anteriores se quedaba
  colgado, al grado de bloquerte y no poder cerrar la app ni usando el
  administrador de tareas de windows. solo reiniciando» (usuario, verbatim).
  Aceptación: la etapa ⑪ (`acumulador_lineas` + `direcciones_candidatas`) con la
  imagen real de 10,6 MP tiene pico de memoria del proceso < 300 MiB (medido:
  ≈3,95 GiB con dos matrices (N, 361) de 8 bytes), y el proceso no muere ni entra
  en swap masivo.
- **S2** — «Sí, con tests de equivalencia y memoria» (usuario, verbatim, opción
  elegida). «Test que fija el resultado idéntico (rho/θ/conteo/masa)
  antes/después y otro que mide el pico de memoria.» (descripción de la opción).
  Aceptación: mismas candidatas (rho, θ, conteo, masa, desviación, dispersión y
  orden) antes y después del cambio; el test de pico falla si vuelve a crecer.
- **S3** — No cambiar el algoritmo ni los umbrales: sólo el orden de acumulación.
  Aceptación: `tests/unit/Procesamiento/test_etapa10_hough_lineas.py` y su `_prop`
  pasan sin modificar sus expectativas, y la suite completa mantiene la línea
  base (780 passed, 1 xfailed).

## Evidencia medida (2026-12-17)

- Imagen del usuario: `/mnt/c/.../Med1-1/Imag0000.bmp`, 3840×2748, uint8; lectura
  `cv.imread` 0,24 s (el I/O no es el cuello).
- Frase ①–⑥: 2,67 s → **733.393 bordes** tras histéresis.
- `acumulador_lineas` (`src/odin/Procesamiento/models/hough_lineas.py:193`):
  `rho_real` (N, 361) float64 = 1,97 GiB + `idx_rho` (N, 361) int64 = 1,97 GiB →
  pico ≈3,95 GiB. El acumulador en sí es 18889×361 int64 = 52 MiB.
- Etapa ⑪ aislada: 14,82 s. Pipeline completo: 17,76 s.
- Referencia del repo (616×480, 5.647 bordes): 0,06 s en la etapa ⑪.
- Tabla del pico: 1.880 bordes → 0,01 GiB; 100 k → 0,54 GiB; 370 k → 2 GiB;
  733 k → 3,95 GiB.
- Propuesta aprobada: votar por bloques de 32.768 puntos reutilizando el mismo
  `acumulador` con `np.add.at`; pico por bloque 32768×361×8×2 ≈ 180 MiB.

## Tasks

| ID | Spec | Qué | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S2 | RED: test de equivalencia (mismas candidatas que la versión sin bloques, con datos sintéticos y reales) + test de pico de memoria (tracemalloc/RSS) | tests | pendiente |
| T2 | S1 | GREEN: `acumulador_lineas` acumula por bloques de 32.768 puntos | models | pendiente |
| T3 | S3 | Suite completa y comparación de tiempo sin regresión | tests | pendiente |

## Log

- L1 (usuario, verbatim): «En esta ocación murio, sin embargo, en corridas
  anteriores se quedaba colgado, al grado de bloquerte y no poder cerrar la app
  ni usando el administrador de tareas de windows. solo reiniciando»
- L2 (usuario, decisión): eligió «Sí, con tests de equivalencia y memoria» para
  el fix de #221: rama nueva desde `main`, tests de equivalencia y de pico, y
  cerrar #221 al mergear.
- L3 (medición, 2026-12-17): ver Evidencia medida; issue #221 creada con la
  tabla y los criterios.
