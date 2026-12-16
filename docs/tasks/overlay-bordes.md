# Overlay de geometría medida sobre la pestaña «bordes» (issue #215)

Pintar sobre la pestaña `bordes` lo que la medición ya calcula: orillas y centro
del trazo, cota de ancho y círculos, en una capa de dibujo separada del ráster.

## Specs

- **S1** — «Sobre la pestaña «bordes», en coordenadas de imagen: 1. **Orillas** del trazo: `linea_a` y `linea_b`, recortadas al trazo medido (no de borde a borde de la foto). 2. **Línea de centro** de la medición. 3. **Cota de ancho**: segmento perpendicular a las orillas, con el valor numérico y su procedencia (`por perfil` / `por rectas`, ver #214). El valor mostrado debe ser exactamente `medicion.ancho`. 4. **Círculos**: centro y radio (`MedicionCirculo`), con la misma regla: el valor dibujado es el medido.»
- **S2** — «La geometría va en una **capa de dibujo separada** sobre el ráster de la pestaña, nunca pintada dentro del ráster: el ráster es la evidencia y se regenera en cada corrida.»
- **S3** — «Se dibuja en el hilo principal, con el mismo patrón que el resto de la UI (`GLib.idle_add`, AGENTS.md §6.3); el hilo de fondo no toca GTK.»
- **S4** — «**Sin medición**: no se dibuja nada. Nunca una geometría de respaldo presentada como si fuera la medición.»
- **S5** — «**Zoom y pan**: si la vista los tiene, la capa se transforma con ella. Si se dibuja en coordenadas de widget, en zoom 1 coincide y al acercarse se despega. Criterio de aceptación con test de la transformación, no «se ve bien».»
- **S6** — «**Re-procesar**: al cambiar de imagen o de parámetros, la capa se limpia junto con las vistas.»
- **S7** — «Con una medición de trazo real, la cota dibujada mide lo mismo que el valor que muestra (`|texto − medicion.ancho| < 0,01 px`), y las dos líneas de orilla coinciden con `linea_a` / `linea_b` proyectadas sobre la normal (± 0,5 px).»
- **S8** — «Con una medición de círculo, el círculo dibujado pasa por el mismo centro y radio que `MedicionCirculo` (± 0,5 px).»
- **S9** — «Un test cubre la transformación de vista (un punto de imagen conocido se dibuja en la posición esperada para dos zoom distintos).»
- **S10** — «Suite completa verde; ningún test existente de export o de medición cambia de resultado.»

## Tasks

| ID | Qué | Specs | Commit |
| --- | --- | --- | --- |
| T1 | Capa de dibujo (`Gtk.DrawingArea`) con orillas, centro, cota y círculos en coordenadas de imagen | S1, S2, S4, S7, S8 | — |
| T2 | Transformación de vista (imagen → widget) con test de dos zoom distintos | S5, S9 | — |
| T3 | Cableado en `main_window`: publicar la capa sobre la pestaña `bordes` por `GLib.idle_add` y limpiarla al re-procesar | S2, S3, S6 | — |
| T4 | Tests de capa (trazo, círculo, sin medición, limpieza) y suite completa | S4, S7, S8, S10 | — |

## Log

- **L1** — Pedido del usuario (2026-12-16): «ya lo borre, actualiza primero y despued dale con la tarea 5».
- **L2** — Alcance tomado de la issue #215 (título «Pintar la geometría medida sobre la pestaña «bordes» (orillas, centro, cota de ancho, círculos)»); specs S1–S10 citadas textualmente de esa issue.
- **L3** — Fuera de alcance (issue): panel numérico de resultados y dashboard (épica #140, boards `02` / `07`); cambiar el algoritmo de medición, el export o el formato de archivo.
- **L4** — Implementado T1–T4 por `gentle-ai-worker` + revisión del padre: `src/odin/views/overlay_medicion.py` (funciones puras `transformar_contain`, `tramo_medido`, `extremos_cota`, `geometria_circulo`, `texto_cota`/`texto_procedencia`/`texto_radio`, `dibujar_medicion`; widget `CapaMedicion` como overlay del `Gtk.Picture` de «bordes») y `main_window.py` (`actualizar_capa_mediciones` lee `controller.ultima_medicion`, se llama desde `_actualizar_export_sensible` y `mostrar_resultados`). El orden real verificado: `mostrar_resultados` (idle de etapa ⑥) corre antes de `_guardar_medicion`, así que la capa se actualiza desde el canal idle de `_actualizar_export_sensible`; no hizo falta tocar `main_controller.py`.
- **L5** — Decisión de implementación: con recorte «Rectángulo» la medición (marco de imagen completa) se baja al marco del ráster mostrado con `recorte_actual.desplazamiento`, porque la pestaña «bordes» muestra la matriz recortada.
- **L6** — Verificación (2026-12-16): `python3 -m pytest tests -q` → **765 passed, 1 xfailed**, exit 0. Tests nuevos: 22 puros + 6 de widget + 6 de integración = 34; la transformación CONTAIN se cubre con dos tamaños de widget.
