# 58 — System design de ODIN y versionado de `design/`

Feature: versionar el sistema de diseño (contrato de tokens + seis artboards) y alinearlo con la app real.
Rama: `feat/58-system-design-penpot` · Issue: #58 · PR: #95 · Fuente visual: Penpot `Desktop Dashboard` / `Page 1`.

**Frontera del slice:** ~2.356 líneas autoradas en 60 commits (medido con el hook de slice sobre `github/main`). El límite de ~400 líneas por commit se excede a propósito: es un solo entregable de diseño y se entrega como **un PR**, no encadenado.

## Specs

- **S1 — Artefactos.** Los seis artboards viven en `design/odin-desktop-dashboard/` (02 a 07) y el board del sistema en `design/system.html`. Penpot es la fuente de la geometría; los espejos HTML se generan desde su volcado, nunca a mano.
- **S2 — Sólo GTK4.** «Recuerda que no usamos nada de gtk3»: `Adw.HeaderBar`, `Adw.ToolbarView`, `Adw.NavigationSplitView`. Nada de `Gtk.VBox`, `Gtk.HBox`, `.show_all()` ni `Gtk.main()`.
- **S3 — Sin botón Abrir.** «abrir tambien esta dentro del menu hamburguesa»: el botón sale de la app y de los boards 02/03/04/07; el acceso queda como «Cargar Imagen» en el menú.
- **S4 — Orden de la barra.** «que queden volver al original, procesar, engrane, menu», de izquierda a derecha.
- **S5 — Iconos.** Decisión del humano: «Iconos reales de la app (SVG de Adwaita)». Los tres SVG viven en `design/icons/`, se importan como `path` en Penpot y el generador los emite como forma `icon`.
- **S6 — Etiquetas «PROPUESTA».** Sólo cuando la app **no** tiene la función. Ninguna puede cruzar el borde de su panel, pisar a otra ni quedar tapada.
- **S7 — App y boards iguales.** Decisión del humano: «Alinear la app con los boards». «⚡ Procesar» vive en el `Adw.HeaderBar`, con el mismo manejador y la misma sensibilidad que el de la barra lateral.
- **S8 — Título y badge.** En todos los boards donde aparecen: título @20,21 · badge @80,18 · texto del estado @94,25.
- **S9 — Nada encimado ni fuera.** «Acomode algunos textos como el nombre del archivo, propuesta a medir en 02-Dashboard Principal para que no se encimaran o se salieran»: ninguna forma puede quedar fuera del board ni superpuesta a otra.
- **S10 — Un solo sistema de tokens.** Los 59 tokens de `design/system.md`, del set `ODIN System` de Penpot y del board del sistema son el mismo sistema, cruzados nombre por nombre.
- **S11 — Entrega.** `main` está protegida: rama → PR → checks `test` y `security` → merge. Sin `git push` hasta que el diseño esté terminado.

## Tasks

| ID | Specs | Tarea | Ruta | Commit |
| --- | --- | --- | --- | --- |
| T1 | S11 | Recrear la rama desde `github/main` | inline | `100a62d` |
| T2 | S1 | Arreglar el render de los espejos (`fill` en texto, fuente embebida) | inline | `50e38ec` |
| T3 | S10 | Reescribir `system.md` en formato canónico y alinear el board del sistema | inline | `79add2a` |
| T4 | S1 | Board 01 en tres columnas de 416 px y los 21 colores en horizontal | inline | `cad195e`, `4baee04`, `75bd849`, `b716255` |
| T5 | S10 | Cruzar los 59 nombres de token: 34 estaban mal | inline | `45dc4a3` |
| T6 | S10 | Corregir y reforzar las sombras (18/28/38 %) | inline | `c28a7d6`, `266a449` |
| T7 | S6 | Revisar las 17 etiquetas «PROPUESTA» y llevarlas a zona segura | inline | `7f42186`, `1149945` |
| T8 | S1 | Respetar el z-order del volcado (no ordenar por `y, x`) | inline | `0136e4a` |
| T9 | S1 | Versionar el generador y fijarlo con tests por mutación | inline | `6a17142`, `2fa008e` |
| T10 | S5 | Iconos con los SVG reales de Adwaita | inline | `82be78a` |
| T11 | S3, S4 | Quitar Abrir y reordenar la barra; resincronizar espejos | inline | `9464a4e`, `e957f60` |
| T12 | S7 | «⚡ Procesar» en el `Adw.HeaderBar` | inline | `9bea4d6` |
| T13 | S8 | Alinear título y badge en 03 y 04 | inline | `44fc7bf` |
| T14 | S9 | Capturar los ajustes de texto de Penpot y regenerar | inline | `538c2ca` |

## Log

- **L1** — Pedido original (reconstruido del resumen de la sesión, la frase textual se perdió en la compactación): terminar el system design del issue #58 y versionar `design/` hasta dejar un PR listo, con los 59 tokens alineados entre `design/system.md`, el board del sistema y Penpot.
- **L2** — «Recuerda que no usamos nada de gtk3».
- **L3** — «abrir tambien esta dentro del menu hamburguesa, que queden volver al original, procesar, engrane, menu. ahora se ven unos marcos que antes no estaban».
- **L4** — «creo que tienes razon en cuanto a los marcos, en penpot lo veo bien, pero en system.md da la apariencia de que el header esta salida».
- **L5** — Decisión: «Dejalo. creo que es persepcion mia. en penpot lo vo bien… Se ve bien» (el board del sistema no se toca).
- **L6** — Decisión: «Alinear la app con los boards».
- **L7** — «Ahhh. Detalle. Hay que alinear el tituo ODIN y el badge en todos los boards donde aparece como en 02 - Dashboard principal ODIN».
- **L8** — «vamos con el PR» y «Acomode algunos textos como el nombre del archivo, propuesta a medir en 02-Dashboard Principal para que no se encimaran o se salieran».
- **L9** — «antes del PR revisa los TODOS». Hallazgo: `MEMORY.md` describía los iconos como glifos de texto, un enfoque descartado; ledger corregido.
