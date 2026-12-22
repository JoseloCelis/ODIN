# Tarea: multi-trazo en imagen completa (#237)

Medir todos los trazos rectilíneos presentes en una imagen completa (no sólo uno
por corrida), y publicar/pintar/exportar una medición por trazo.

## Specs

- **S1** — «Detectar **todos** los trazos presentes en la imagen y medir ancho y centro de cada uno.» (issue #237)
- **S2** — «Modelo/controlador: resultado con N trazos (lista de `MedicionTraza`), sin perder la medición única actual cuando hay uno solo.» (issue #237)
- **S3** — «Overlay: pintar orillas, línea de centro y cota de cada trazo.» (issue #237)
- **S4** — «Export xlsx/csv y panel del operador: un registro por trazo.» (issue #237)
- **S5** — «Tests: un caso con dos trazos sintéticos que verifique ambos anchos/centros, más la regresión de un solo trazo.» (issue #237)
- **S6** — «Mantener el aislamiento de modelos (sin `gi`/`Gtk`/`cairo` en `models/`) y los alias de `Ajustes/__init__.py` / `Procesamiento/__init__.py`.» (issue #237)
- **S7** — «Los trazos paralelos comparten θ y sus orillas conviven en los picos de `picos_de_rho`; hay que emparejar y filtrar pares solapados sin duplicar trazos.» (issue #237)

## Tasks

| ID | Specs | Qué | Ruta | Estado | Commit |
| --- | --- | --- | --- | --- | --- |
| T1 | S1, S5, S6, S7 | Selección de N pares por trazo en `Procesamiento` (nueva función pública; un trazo sigue devolviendo el mismo par) | `src/odin/Procesamiento/` | pendiente | |
| T2 | S1, S2, S5 | `_rama_recta` mide todos los trazos y guarda la lista; resultado/subtítulo y export con N | `src/odin/controllers/main_controller.py`, `src/odin/utils/salida_mediciones.py` | pendiente | |
| T3 | S3, S4 | Overlay pinta lista de trazos; panel del operador y ventana con N | `src/odin/views/overlay_medicion.py`, `src/odin/views/operador_compacto.py`, `src/odin/views/main_window.py` | pendiente | |
| T4 | S5 | Verificación funcional en `600mm_Imag0000.bmp` (dos trazos) y suite completa | `tests/` | pendiente | |

## Log

- **L1** — «Dale con multi-trazo, no olvides usar las skills, todo esta en ~/.agentes/skills» (usuario, 2026-12-22)
- **L2** — «Y no olvides el issue» (usuario, 2026-12-22); issue #237 creado con labels `plan`, `mejora`.
- **L3** — «no haz creado rama para el PR?» (usuario, 2026-12-22); rama `feat/multi-trazo` desde `main` (`79b961e`).
