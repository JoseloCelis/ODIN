# ROI de recorte sobre el visor y etiqueta completa del overlay

Rama `feat/roi-recorte-overlay` desde `main`. Origen: decisión del usuario del
2026-12-19 al comparar el overlay con el board 06: implementar el ROI de recorte
real (dibujar y editar el rectángulo sobre el visor) y completar la etiqueta del
círculo con el centro, como muestra el board.

## Specs

- **S1** — «Etiqueta + implementar el ROI de recorte» (usuario, verbatim, opción
  elegida; su descripción: «Además de la etiqueta, implementar el ROI de recorte
  real en la app (dibujar y editar el rectángulo sobre el visor)»).
  Aceptación: el operador puede dibujar el rectángulo de recorte sobre el visor y
  **seguir viéndolo** después de soltar el mouse; puede moverlo y redimensionarlo
  con el mouse; el rectángulo se dibuja con `color.warning #F59E0B` a 2 px, como
  el board 06.
- **S2** — «320.418 , 240.105  |  r 150.223 px» (board 06, espejo
  `design/odin-desktop-dashboard/06-interactive-viewer.html:44`, verbatim).
  Aceptación: la etiqueta de la medición de círculo muestra
  `«<centro_x>.3f , <centro_y>.3f | r <radio>.3f px»` con el centro y el radio
  medidos, en `color.accent #3584E4` y `type.small 12 px`.
- **S3** — Un recorte viejo no puede sobrevivir a una imagen nueva: hoy
  `recorte_actual` y el arrastre del visor persisten al abrir otra imagen
  (`main_controller.py:256-290` sólo llama `_olvidar_medicion()`).
  Aceptación: al abrir una imagen se limpian el ROI dibujado y `recorte_actual`,
  y la siguiente corrida sin arrastre usa la imagen completa.
- **S4** — La conversión widget→imagen vive en un solo lugar: hoy la fórmula
  inversa de `transformar_contain` está escrita a mano dentro de
  `handleImage.recortar_imagen` (`src/odin/utils/handleImage.py:92-106`).
  Aceptación: existe una función pura reutilizable (inversa de
  `transformar_contain`) con tests propios, y `recortar_imagen` la usa; el
  comportamiento del recorte no cambia (los tests actuales pasan sin tocarlos).
- **S5** — Nada de lo existente se rompe: `tests/unit/utils/test_recorte.py`,
  `tests/unit/utils/test_handle_image.py`,
  `tests/integration/test_selector_controlador.py`,
  `tests/integration/test_selector_vista.py`,
  `tests/unit/views/test_capa_medicion.py`,
  `tests/unit/views/test_overlay_medicion.py`,
  `tests/integration/test_overlay_bordes.py` y
  `tests/integration/test_visor_real_instalado.py` pasan sin cambiar sus
  expectativas, y la suite mantiene su línea base más los tests nuevos.

- **S6** — «Tanto el recuadro ambar del ROI, como las coordenadas del ratón, solo deben
  aparecer cuando la opcion de recorte esta seleccionada. Cuando imagen completa esta
  seleccionada eso no tiene caso, o si esta permitido crear el ROI deberia cambiar en
  automatico el selector radio a "Recorte"» (usuario, verbatim). Decisión en L7.
- **S7** — «seria bueno poder ver las coordenadas en pixeles donde paso el raton sobre la
  imagen para poder estimar el diametro» (usuario, verbatim). Decisión en L7.
- **S8** — «deberian estar por default abajo como si hubiera cargada imagen para ocupar
  todo el espacio de la app» (usuario, verbatim): sin imagen cargada, el contenido central
  llena la ventana y «Salida activa» queda anclada al fondo (#230).
- **S9** — «quiero cambiar el tamaño de 1600x900 a 1600x1200» (usuario, verbatim).

## Evidencia (exploración del 2026-12-19)

- El recorte se define hoy con: radios «Selección / Recorte»
  (`main_window.py:224-258`, `modo_recorte` en `:513-524`) y un `Gtk.GestureDrag`
  sobre el overlay del visor (`interactive_viewer.py:42-47`), que guarda
  `x1,y1,x2,y2` en coordenadas de widget en `on_drag_end` (`:66-86`). El
  rectángulo **desaparece** al soltar y no hay handles ni forma de editar.
- `recortar_imagen` (`handleImage.py:52-129`) traduce widget→imagen con escala
  `min(w/img_w, h/img_h)` + centrado (`:92-106`), clampea a la imagen
  (`:110-113`), descarta recuadros < 5 px (`:116`) y devuelve `Recorte`
  (`src/odin/utils/recorte.py:15-31`, con `desplazamiento`).
- `recorte_actual` se asigna sólo en `on_process_clicked`
  (`main_controller.py:305`) y **nunca se resetea** al abrir imagen.
- Montaje recomendado: una `Gtk.DrawingArea` adicional como overlay del mismo
  `Gtk.Overlay` de `VisualizadorInteractivo` (mismo patrón que `CapaMedicion`,
  `main_window.py:453-457`). No hay `EventControllerMotion` ni gestos de zoom en
  todo `src/`; no hay zoom/pan.
- No existe la inversa de `transformar_contain` (`overlay_medicion.py:87-104`)
  como función reutilizable.
- El ámbar del board 06 es un **rectángulo** de 360×360 sin `border-radius:50%`
  (espejo `:42`), no un anillo: es el ROI de recorte.

## Tasks

| ID | Spec | Qué | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S4 | RED: tests de la inversa widget→imagen (pura) y de `recortar_imagen` usándola | tests | `001c683` |
| T2 | S4 | GREEN: extraer la inversa y hacer que `recortar_imagen` la use | utils | `001c683` |
| T3 | S1, S3 | RED+GREEN: ROI persistente y editable (dibujo ámbar 2 px, handles de esquina, arrastre para mover, clamp a la imagen, mínimo 5 px, limpieza al abrir imagen) | views, controllers | `1a5636f` |
| T4 | S2 | Etiqueta `centro_x , centro_y \| r N.NNN px` en la capa de medición | views | `001c683` |
| T5 | S5 | Suite completa sin regresiones | tests | `001c683` |
| T6 | S6 | ROI según modo: oculto en «Imagen Completa», auto-switch del radio al crear | views | `bf9cb74` |
| T7 | S7 | Coordenadas del ratón sobre el visor (etiqueta + `EventControllerMotion`) | views | `bf9cb74` |
| T8 | S8 | El layout llena la ventana sin imagen cargada (`split_view.set_vexpand`) | views | `bf9cb74` |
| T9 | S9 | Tamaño por defecto 1600×1200 | views | `bf9cb74` |

## Log

- L1 (usuario, verbatim): «Etiqueta + implementar el ROI de recorte».
- L2 (decisión previa, 2026-12-19): el aviso de corrida sin medición va como
  banner no modal con logging (issue #223, `odd/tasks/aviso-sin-medicion.md`).
- L3 (corrección del padre, 2026-12-19): el elemento ámbar del board 06 es un
  rectángulo (ROI), no un anillo; el verificador del render lo había leído como
  círculo de radio 180 px.
- L4 (exploración, 2026-12-19): ver Evidencia; el arrastre actual sólo registra
  por logger y el rectángulo no persiste.
- L5 (cierre, 2026-12-19): T1–T4 implementados. `src/odin/utils/transformacion_visor.py`
  (módulo puro nuevo) concentra `transformar_contain` (movida, re-exportada por
  `overlay_medicion`) y su inversa `destransformar_contain` (letterbox, acotada a
  la imagen, snap de enteros); `handleImage.recortar_imagen` la usa con el mismo
  clamp, mínimo 5 px y fallbacks. El ROI del visor vive en coordenadas de imagen
  (`_roi_imagen`), se expone como `x1..y2` de widget, se dibuja ámbar 2 px con 4
  asas de 8 px, se crea/mueve/redimensiona según el punto de apoyo y queda
  visible al soltar; `cargar_imagen` lo limpia y `on_file_opened_callback` pone
  `recorte_actual = None` (S3). Etiqueta del círculo: `texto_circulo` con el
  formato del board. Suite: **783 → 801 passed, 1 xfailed** (+18 tests).

- L6 (usuario, 2026-12-20, verbatim): «Tanto el recuadro ambar del ROI, como las
  coordenadas del ratón, solo deben aparecer cuando la opcion de recorte esta
  seleccionada. Cuando imagen completa esta seleccionada eso no tiene caso, o si esta
  permitido crear el ROI deberia cambiar en automatico el selector radio a "Recorte".»
- L7 (decisión, 2026-12-20): ROI con **auto-switch** — dibujar un ROI nuevo cambia el
  radio a «Rectángulo»; en «Imagen Completa» el ROI no se pinta ni se edita y se oculta
  sin perder la región. **Coordenadas en ambos modos**: se pidieron para estimar el
  diámetro, que aplica siempre. Issue #230, colgado de la épica #140.
- L8 (2026-12-20): diagnóstico con allocations reales: el `Adw.NavigationSplitView`
  recibía su altura natural (366 de 853) al envolverlo en `cuerpo` para el banner; sin
  imagen cargada todo el contenido colapsaba arriba (preexistente, antes lo enmascaraba
  el visor superior). Fix: `split_view.set_vexpand(True)`. Medido: `main_box` 1153/1200,
  «Salida activa» anclada abajo.
- L9 (usuario, 2026-12-20, verbatim): «seria bueno poder ver las coordenadas en pixeles
  donde paso el raton sobre la imagen para poder estimar el diametro» y «quiero cambiar
  el tamaño de 1600x900 a 1600x1200». Ventana por defecto actualizada.
- L10 (cierre, 2026-12-20): T6–T9 en `bf9cb74`. Visor: `_recorte_activo` +
  `set_recorte_activo()` (el ROI no se pinta ni se edita en «Imagen Completa», la
  región se conserva), `al_crear_roi` (auto-switch del radio a «Rectángulo» al crear
  por arrastre; no al mover/redimensionar), `etiqueta_coordenadas` (overlay, ámbar
  grisáceo sobre fondo oscuro, `EventControllerMotion` → píxeles de imagen acotados,
  oculta al salir y sin imagen). Ventana: `_modo_recorte_cambiado` conecta los radios
  y fija el estado inicial; `split_view.set_vexpand(True)` (sin imagen el contenido
  llena la ventana, «Salida activa» anclada abajo); tamaño por defecto 1600×1200.
  Suite: **839 passed, 1 xfailed**. El worker de implementación murió por cuota del
  proveedor gratuito al final, con el trabajo completo; el padre verificó la suite.
- L11 (usuario, 2026-12-21): el tamaño fue afinándose con la pantalla real del
  usuario: 1600×900 → 1600×1200 → 1680×1050 → **1680×900** (valor final; la ventana
  debe caber completa en el monitor).
- L12 (usuario, 2026-12-21): «acomoda las coordenadas de acuerdo con el dashboard 06».
  La etiqueta pasa a la posición y estilo del board 06
  (`06-interactive-viewer.html:43`): centrada arriba del visor, `margin-top` 84 px
  (84/640 del lienzo de diseño), texto plano `#9A9A9A` de 11 px sin caja de fondo
  (antes: esquina superior derecha con chip `rgba(26,26,26,0.75)`). Formato del
  board: `X 312  Y 245`.
