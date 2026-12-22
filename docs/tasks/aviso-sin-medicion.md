# Aviso de corrida sin medición y bitácora de fallos

Rama `feat/aviso-sin-medicion` desde `main`. Origen: prueba manual del
2026-12-19 con `30u_1.bmp`, donde la corrida terminó sin medir y el operador no
recibió ningún aviso visible. Auditoría de la ruta de publicación: informe del
verificador `mxu0zmmc`.

## Specs

- **S1** — «cargue la imagen del circulo 30u y tampoco termina, nunca manda el
  dialog de proceso termininado ni muestra el overlay» (usuario, verbatim).
  Aceptación: cuando el pipeline se detiene **sin medir** porque la geometría
  quedó indeterminada (`plan.geometria is None`), la vista muestra un
  `Adw.Banner` visible que explica el motivo y ofrece una acción para ir al
  selector «Geometría». El banner se oculta al iniciar una corrida nueva y tras
  una corrida que sí mide.
- **S2** — «Banner en la pestaña, sin modal» (usuario, verbatim, opción elegida;
  su descripción: «Un Adw.Banner persistente en la vista (más discreto que un
  modal), con el botón para ir al selector de Geometría»).
  Aceptación: no se usa diálogo modal para este aviso; el banner vive en la
  ventana principal y es visible sin importar la pestaña activa.
- **S3** — «Sí: registrar fallos de rama y medición guardada» (usuario, verbatim,
  opción elegida; su descripción: «Añadir registro.warning en _reportar_fallo
  (motivo de la falla), registro.info al guardar la medición y registro.info en
  el retorno sin decisión»).
  Aceptación: `log/odin.log` registra el motivo de cada `_reportar_fallo`, la
  medición guardada y el retorno sin decisión, de modo que la corrida ya no se
  corta en «Tiempos por etapa».
- **S4** — No cambia nada de lo existente: el diálogo «¡Proceso Completado!»
  sigue igual, los fallos de rama siguen mostrando su diálogo de error, y la
  suite mantiene su línea base (791 passed, 1 xfailed) más los tests nuevos.

## Evidencia (auditoría del 2026-12-19)

- El aviso de fin de proceso sólo existe como diálogo modal y se despacha sólo si
  la rama completó: `main_controller.py:413-414` → `main_window.py:742-752`.
- El retorno sin decisión (`main_controller.py:395-400`) no avisa: sólo cambia el
  subtítulo de `row_geometria` (`_mostrar_geometria_indeterminada`, `:458-461`).
- Los fallos de rama no llegan al log: `_reportar_fallo` (`:479-487`) sólo abre
  el diálogo; el log salta de «Tiempos por etapa» al final del hilo.
- No hay `Adw.Toast` en el repo (0 coincidencias); libadwaita instalada 1.9.1
  tiene `Adw.Banner`.

## Tasks

| ID | Spec | Qué | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S1, S2 | RED: tests del banner (visible tras geometría indeterminada, oculto al iniciar corrida y tras medir) y del logging de fallo | tests | `fbd4133` |
| T2 | S1, S2 | GREEN: `Adw.Banner` en la ventana principal + métodos de la vista + conexión desde el controlador por `GLib.idle_add` | views, controllers | `fbd4133` |
| T3 | S3 | Logging: `warning` en `_reportar_fallo`, `info` al guardar la medición y en el retorno sin decisión | controllers | `fbd4133` |
| T4 | S4 | Suite completa sin regresiones | tests | `fbd4133` |

## Log

- L1 (usuario, verbatim): «cargue la imagen del circulo 30u y tampoco termina,
  nunca manda el dialog de proceso termininado ni muestra el overlay».
- L2 (usuario, decisión): banner persistente sin modal, con acción hacia el
  selector de Geometría; y logging de fallos de rama y de la medición guardada.
- L3 (auditoría, 2026-12-19): cadena de publicación verificada; el overlay sólo
  dibuja si la medición se guardó y la pestaña «Bordes» está visible
  (`overlay_medicion.py:241-244`), y el caso indeterminado no avisa.
- L4 (medición, 2026-12-19): con `30u_1.bmp` el barrido da radio 254,16 px; los
  radios 446/502/524/854 px fallan `validar_anillo` con cobertura 2,8–8,3 %
  (mínimo 75 %), que es lo que producía el diálogo «No se pudo procesar la
  imagen».
- L5 (cierre, 2026-12-19): T1–T4 en `fbd4133`. Banner `Adw.Banner` montado como
  primer hijo de `cuerpo` (encima del `Adw.NavigationSplitView`), oculto al
  iniciar la corrida y tras medir; botón «Ir a Geometría» hace foco en
  `row_geometria` (con `set_show_content(False)` si el split está colapsado).
  Logging: `warning` en `_reportar_fallo`, `info` de medición guardada (círculo
  o trazo) y del retorno sin decisión. El test de controlador se llama
  `tests/unit/test_aviso_sin_medicion_controlador.py` (renombrado por colisión
  de basename en la colección de pytest). Suite: **801 passed, 1 xfailed**.
  Hallazgo aparte: `test_pares_orillas_prop.py::test_una_rotacion_rigida_deja_el_reparto_intacto`
  falla con un contraejemplo de Hypothesis en `main` (preexistente, no de #223).

- L7 (usuario, 2026-12-20, verbatim del canvas del board 02): «En este espacio debería
  aparecer todo mensaje para el usuario. por tanto el mensaje que se incluyo con el adw
  banner, debería ir aquí. Y posiblemente no debería usarse el banner solo texto.» y
  «no veo esto como caja». Decisión: **sólo texto, sin botón** — el aviso se muestra en
  la caja de estado de 158 px en color de aviso; el `Adw.Banner` se elimina. Issue nuevo
  colgado de la épica #140; T1–T4 de esta spec quedan superseded en su superficie
  (banner → caja de estado) pero intactos en su intención (S1) y logging (S3).
- L8 (usuario, 2026-12-22): «Dale con 231». Implementado: se elimina el `Adw.Banner`
  y su contenedor (`cuerpo`); el aviso se muestra como tercer hijo de `box_estado`
  (`lbl_aviso`), sólo texto `#F59E0B` con ajuste de línea, oculto por defecto,
  idempotente e intacto en su contrato con el controlador
  (`mostrar_aviso_sin_medicion` / `ocultar_aviso_sin_medicion`). Sin botón ni
  `_ir_a_selector_geometria`. `box_estado` queda expuesto como `self.box_estado`
  para la prueba. Suite: **839 passed, 1 xfailed**. Además la caja de estado recibe el borde
  `1px #3a3a3a` y radio `8px` del board 02 (`uw1dk7sv`: «no veo esto como caja»),
  board 02 actualizado en Penpot (texto «Aviso» en `#F59E0B`, 12 px, tokens
  `color.warning`/`type.small`/`weight.regular`), espejo regenerado con
  `gen_mirror.py` y comentarios `wtocv9pt`/`uw1dk7sv` resueltos.
