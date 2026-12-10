# Recorte: quitar el polígono no implementado y la fila muerta

Estado: en curso (2026-12-10). Alcance: sólo `src/odin/views/main_window.py`,
`src/odin/utils/handleImage.py` y los tests que toquen el selector de recorte.

## Specs

S1 — **«Por Puntos (Polígono)» se elimina del selector.** `OPCIONES_RECORTE`
queda en dos etiquetas: `("Imagen Completa", "Rectángulo")`. Motivo: no está
implementado — `handleImage.recortar_imagen` sólo distingue `modo_recorte == 0`
y los modos 1 y 2 recorren exactamente el mismo camino de rectángulo, así que
el radio promete algo que no hace.

S2 — **La fila «Memoria de trazado» se elimina.** `row_limpiar` y
`btn_limpiar_recorte` son UI muerta: el botón se crea con
`set_sensitive(False)` y nadie lo conecta a un handler ni lo vuelve a
habilitar (verificado con `grep` en `src/` y `tests/`).

S3 — **El contrato de índice queda 0/1.** `modo_recorte` (propiedad de la
vista) devuelve la posición de la opción activa; `recortar_imagen` sigue
tratando `0` como «Imagen Completa» y cualquier otro valor como rectángulo.
No se agrega comportamiento nuevo: se alinea la documentación con lo que el
código ya hace.

S4 — **Nada más cambia.** Los radios de geometría, el resto del grupo de
recorte y la medición quedan intactos. Suite completa verde.

## Tasks

- T1 — S1, S3: recortar `OPCIONES_RECORTE` a dos etiquetas, eliminar
  `fila_recorte_poligono` y `chk_recorte_poligono`, y ajustar los tests que
  cuentan tres opciones o fijan `modo_recorte = 2`.
- T2 — S2: eliminar `row_limpiar` y `btn_limpiar_recorte`, y sus referencias.
- T3 — S4: correr `python3 -m pytest tests -q` completo.

## Log

L1 (2026-12-10, usuario, verbatim): «habria que intentar cambiar nuevamente
alguno de los comborows. por ejemplo el de selecciòn / recorte y aprovechamos
para quitar "Por Puntos (Polìgono)" Actualmente no tiene uso y "Memoria de
trazado" tampoco tiene uso. ¿Sugieres quitarlo tambien? o nos puede ser de
utilidad?»
L2 (2026-12-10, usuario, verbatim): «si. casi no hay contexto. Considera
delegar»
L3 (2026-12-10, hallazgo de la sesión): el selector de recorte **ya** usa
radios desde el PR #174; no queda ningún `ComboRow` en la vista. El polígono
no existe en el código y el botón «Limpiar» nunca se conectó.
