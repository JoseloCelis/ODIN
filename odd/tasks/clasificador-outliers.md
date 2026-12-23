# Tarea: clasificador robusto ante outliers del recorte (#239)

`clasificar_geometria` debe seguir decidiendo círculo cuando la nube tiene unos
pocos outliers aislados en los bordes del recorte (issue #239).

## Specs

- **S1** — «Un pequeño número de outliers aislados en los bordes del recorte no debe voltear la decisión automática de un círculo limpio.» (issue #239, verbatim)
- **S2** — «El ajuste del clasificador debe ser robusto (p. ej. refit iterativo descartando puntos a distancia excesiva del círculo ajustado), sin cambiar el residual de recta ni los criterios de admisibilidad existentes.» (issue #239, verbatim)
- **S3** — Regresión: la suite completa debe seguir verde, incluidos los tests de recta gruesa, arco superficial, colineales y círculo lejos del origen; el xfail strict de #197 no debe convertir su fallo en XPASS.
- **S4** — Verificación funcional: el recorte real de `img30.bmp` (X:1702, Y:1150, 1249×827) debe clasificar círculo con confianza ≥ 0.75 y radio ≈ 127.31 px.

## Tasks

| ID | Specs | Qué | Ruta | Estado | Commit |
| --- | --- | --- | --- | --- | --- |
| T1 | S1, S3 | RED: test de círculo limpio + 3 outliers en esquina que debe decidir círculo | `tests/unit/Procesamiento/test_geometria.py` | hecho | `1419312` |
| T2 | S1, S2 | Ajuste robusto del círculo en `clasificar_geometria`: reusa `circulo_robusto` (no refit nuevo, ver L3) | `src/odin/Procesamiento/models/geometria.py` | hecho | `1419312` |
| T3 | S3, S4 | Suite completa + verificación funcional con el recorte real | `tests/` | hecho | `1419312` |

## Log

- **L1** — «terminemos con 237 y luego el issue nuevo + rama» (usuario, 2026-12-22): issue #239 creado con labels `plan`, `bug`; rama `fix/clasificador-outliers` desde `github/main` (`79b961e`).
- **L2** — Diagnóstico verificado headless: con los 3 puntos del rincón la confianza es 0.161 (residual círculo 40.015 px, radio ajustado 150.2 px); sin ellos, círculo con confianza 0.99 y radio 127.31 px (residual 0.314 px).
- **L3** — Giro de implementación (decisión del usuario: «los ajustes de circulos eliminaban esos outliers»): el worker había inventado un refit nuevo de 117 líneas; se revirtió y se reusa el ajuste robusto existente `circulo_robusto` (port de `Circulo2.m`, alias público de `odin.Ajustes`). El residual sigue siendo la mediana sobre TODA la nube (la mediana ya era robusta; lo distorsionado era el ajuste).
- **L4** — Suite 840 passed, 1 xfailed (base `main` 839 + test nuevo; esta rama nació de `79b961e`, antes de los tests de #237). Verificación funcional en el recorte real de `img30.bmp`: CÍRCULO, confianza 0.991, residual círculo 0.315 px, radio 127.30 px, 9.2 ms. Tests re-anclados: `test_residual_circulo_es_la_mediana_no_la_media` y `test_el_modelo_consume_el_ajuste_por_el_alias_publico` (LSC → circulo_robusto); el xfail strict de #197 sigue xfalleando. PR #240 abierto y verde.
- **L5** — Decisión final del usuario (opción A): **mantener #240 y descartar el filtro burdo de componentes**. Evidencia del corpus (10 imágenes, 2 por categoría): hay outliers aislados de hasta 44–57 px (en `0.050_1.bmp`, 9 componentes chicas todas fuera del bounding box del círculo) que un filtro de componentes con umbral seguro (~10 px) no elimina y que Kåsa sí distorsiona; `circulo_robusto` los poda por residual a cualquier tamaño, así que el filtro quedaría redundante y sumaría riesgo de etapa compartida. La Fase 3 (`circulo_robusto` reemplazando a LSC en ⑨, seleccionable/comparable) va en issue aparte.
