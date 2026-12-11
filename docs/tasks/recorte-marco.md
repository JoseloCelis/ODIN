# Deuda #137 — el marco del recorte deja de vivir en la vista

Rama `fix/137-recorte-marco` (desde `main` en `5b84c53`). Toca utils + controlador + tests.

## Specs

- **S1.** `recortar_imagen` **devuelve** un `Recorte(matriz, origen)`; no escribe estado en la ventana. Con la imagen completa el `origen` es `(0, 0)`; con recorte, la esquina `(x1, y1)` de la submatriz en la imagen cargada. (`#137` criterio de aceptación)
- **S2.** `_imagen_completa` devuelve `Recorte(self.image_loaded.copy(), (0, 0))` y es la **única** definición del marco en los cuatro caminos de imagen completa.
- **S3.** **Cero** `xRecorte`/`yRecorte` en `src/` y cero `getattr` asociado. (`#137`)
- **S4.** El controlador guarda la corrida en `self.recorte_actual: Recorte | None`; `_desplazamiento_recorte` devuelve su `desplazamiento`, y `[0.0, 0.0]` cuando todavía no hubo corrida.
- **S5.** Test de integración: recorte 50/30, medir **círculo y recta**, ambas mediciones en el marco de la imagen completa; volver a imagen completa y medir **sin desplazamiento**. El test no necesita que `_FakeVentana` lleve el marco. (`#137`)
- **S6.** Suite completa en verde y `python3 scripts/sync_docs.py --check` en 0.
- **S7.** El selector «Tipo de área» **no** recibe `connect`: agregar un handler que reaccione al cambio cambia comportamiento y es decisión de producto, no deuda. El modo se lee bajo demanda con la propiedad `modo_recorte` (0/1/2). Actualizado el 2026-12-10: el widget dejó de ser `Adw.ComboRow` y pasó a tres filas con radio (rama `feat/selector-recorte-radios`), sin handler, así que la restricción se mantiene y el consumidor es `handleImage.recortar_imagen`.

## Estado al tomar la tarea

Ya escrito en el árbol de trabajo (no commiteado), y **sin verificar con la suite**:

- `src/odin/utils/recorte.py` — `@dataclass(frozen=True, slots=True) Recorte(matriz, origen)` con propiedad `desplazamiento` (float64). Exportado como alias público en `src/odin/utils/__init__.py` (`__all__ = ['handle', 'Recorte']`).
- `src/odin/utils/handleImage.py` — `_imagen_completa` y `recortar_imagen` devuelven `Recorte`; se borraron las cuatro escrituras de `xRecorte`/`yRecorte`.
- `src/odin/controllers/main_controller.py` — import de `Recorte`, atributo `recorte_actual`, `on_process_clicked` guarda `recorte` y asigna `current_image = recorte.matriz`, `_desplazamiento_recorte` lee el valor (sin `getattr`).
- `tests/unit/utils/test_recorte.py` — nuevo, 5 casos, en verde.
- `tests/unit/utils/test_handle_image.py` — migrado a `.matriz`/`.origen` + test nuevo `test_recortar_imagen_no_escribe_el_marco_en_la_ventana`; en verde.
- `tests/integration/test_selector_controlador.py` — `_FakeVentana` ya no define el marco; los dos tests S14 usan `controlador.recorte_actual = Recorte(...)`; el test de corrida previa se renombró. **Sin verificar.**

## Tasks

- **T1** ● `Recorte` + alias + tests de contrato (S1) — hecho.
- **T2** ● puente devuelve `Recorte`, no muta la vista (S1, S2, S3) — hecho.
- **T3** ● controlador usa `recorte_actual` (S4) — hecho.
- **T4** ● verificar y completar la migración de tests, incluido el test de integración nuevo con `recortar_imagen` real (S5). Commit: `fix(utils): el recorte devuelve su marco en vez de escribirlo en la vista`.
- **T5** ● suite completa + `sync_docs.py --check` (S6). Commit en T4 si ya cubre todo.
- **T6** ○ PR + revisión nativa + `MEMORY.md` — lo hace el padre, no el worker.

## Log

- **L1** (usuario, verbatim): «Ahora si vamos con la deuda #137 y actualiza los todos de Fase 3 tanto aquí, como en GitHub»
- **L2** (usuario, verbatim): «estas codificando tu?? entonces para que tenemos un worker?» — el trabajo de implementación pasa al worker; el padre coordina.
- **L3** (decisión, aprobada por el usuario): `Recorte` vive en `src/odin/utils/recorte.py` con alias público, no dentro de `handleImage.py`.
