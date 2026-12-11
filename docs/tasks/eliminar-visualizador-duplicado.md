# Eliminar la clase `VisualizadorInteractivo` duplicada

Hallazgo colateral del hook GGA en el commit `992fe23`: hay dos clases con el mismo nombre.
**Premisa corregida por T1 (el documento original la tenía invertida):** la copia **viva** es la de
`utils/handleImage.py:167`, instanciada en `main_window.py:340` vía `bootstrap.py:384` →
`main_controller.py:156/169` → `main_window.py:73`. La de `views/interactive_viewer.py:18`
sólo la consumen tests, y su import en `main_window.py:36` está huérfano.

Decisión (opción A): la copia que sobrevive es la de `views/`, que es su lugar arquitectónico;
`utils/handleImage.py` deja de contener widgets GTK.

## Specs

**S1.** `src/odin/utils/handleImage.py` deja de definir `VisualizadorInteractivo`. Ningún
símbolo del archivo puede quedar sin usar por efecto del borrado.

**S2.** `handleImage` conserva exactamente su comportamiento observable actual: mismos
nombres públicos, mismas firmas, mismo resultado. `views/interactive_viewer.VisualizadorInteractivo`
es la única definición de esa clase en `src/`.

**S5.** `main_window.py:340` instancia la clase de `views/` usando el import ya existente, y
**una prueba debe afirmar que el visor real quedó instalado**: la suite sola no lo demuestra
porque `main_window.py:341` traga la excepción y cae a `Gtk.Picture` en silencio.

**S3.** Los imports de `gi`/`Gtk`/`Gdk`/`cairo` que sólo servían a la clase borrada se van con
ella; los que siguen en uso (`GdkPixbuf` en `matriz_a_pixbuf`) se quedan.

**S4.** Antes de borrar se verifica que nadie importe ni instancie la versión de `utils/`
(`grep` sobre `src/` y `tests/`), y que la suite quede verde.

## Tasks

- T1 (S4) — verificar que la clase de `utils/` no tiene consumidores; registrar la evidencia.
- T2 (S1, S3) — borrar la clase y los imports que queden huérfanos; commit.
- T3 (S2) — correr la suite completa y el smoke de GTK; anotar totales.

## Log

L1: «`VisualizadorInteractivo` está definida dos veces — `utils/handleImage.py:167` (código
muerto) y `views/interactive_viewer.py:18` (la que usa `main_window`). ¿Abro issue bajo #151,
o lo borro directo en un PR?» — usuario: «Borra el código muerto directo en un PR. Corrige la
duplicación».

L2 (evidencia T1): la premisa de L1 era falsa. `main_window.py:340` hace
`self.handle.VisualizadorInteractivo()`, y `self.handle` es `odin.utils.handleImage`
(`bootstrap.py:384`). El import de `views/interactive_viewer` en `main_window.py:36` no se usa
(AST: 0 usos). Las dos clases son funcionalmente idénticas (diff sólo cosmético).

L3 (decisión del padre): opción A. Se reengancha `main_window.py:340` a la clase de `views/`,
se borra la de `utils/` y se agrega S5 para que el fallback silencioso no oculte la regresión.
