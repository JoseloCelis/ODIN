# Mover la conversión a pixbuf fuera de `utils/`

`utils/handleImage.py` ya no contiene widgets, pero sigue conteniendo presentación:
`matriz_a_pixbuf` devuelve un `GdkPixbuf.Pixbuf`, que es GTK. El controlador la llama
nueve veces a través de `self.handle`, y cinco archivos de test la simulan por ese mismo
camino.

## Specs

**S1.** `matriz_a_pixbuf` vive en `src/odin/views/` y `src/odin/utils/handleImage.py`
deja de importar `GdkPixbuf`: el módulo de utilidades no depende de GTK en absoluto.

**S2.** El comportamiento observable no cambia: mismo nombre, misma firma
(`np.ndarray -> GdkPixbuf.Pixbuf | None`), mismo resultado para matrices de 2 y 3
dimensiones, y la misma llamada a `registro` sin escribir en stdout.

**S3.** Los nueve llamadores del controlador y las cinco simulaciones de test siguen
funcionando: se actualiza el punto de importación, no la forma de invocarlos, y ningún
test queda monkeypatcheado contra un símbolo inexistente.

**S4.** La suite queda verde con el mismo total previo más los tests nuevos que agregue
la tarea, y el smoke de GTK sigue pasando.

## Tasks

- T1 (S2) — mover la función y sus imports; actualizar llamadores y simulaciones.
- T2 (S2) — test de equivalencia: el mismo arreglo produce el mismo `pixbuf` desde la
  ubicación nueva que desde la vieja (o, si la vieja ya no existe, fijar el contrato:
  dimensiones, canales y contenido de una matriz conocida).
- T3 (S4) — suite completa y smoke; registrar totales.

## Log

L1: usuario: «Dale con los 4» — de los cuatro pendientes anotados, este es el
arquitectónico que queda: `matriz_a_pixbuf` en `utils/` es presentación fuera de su capa.
