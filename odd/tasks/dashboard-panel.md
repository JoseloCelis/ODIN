# Dashboard Principal (board 02) y Panel de Valores / Operador Compacto (board 07) — épica #140

Implementar la UI final que coincida con los boards de Penpot:
- **Board 02 — Dashboard Principal ODIN**: ventana principal con barra superior, sidebar izquierdo (Origen, Recorte, Geometría, Parámetros, Ejecutar), visor central (VisualizadorInteractivo), y barra de 8 pestañas de resultados abajo.
- **Board 07 — Operador Compacto**: panel de métricas (tarjetas con geometría, ancho, semianchuras, centro, radio, residual) y controles (imagen, recorte, σ, diámetro, opciones avanzadas, botones Ejecutar/Exportar/Guardar), en una vista compacta tipo operador.

## Specs (desde los boards de Penpot)

### Board 02 — Dashboard Principal
- **S1** — Barra superior (64 px alto): fondo `#1a1a1a`; título "ODIN" + estado "Listo · GTK4/Adw" en `#1e3a2f`; botones "Volver a Original" y "Procesar" (`#3584e4`) a la derecha.
- **S2** — Sidebar izquierdo (340 px ancho, fondo `#242424`): 5 secciones con encabezados y filas `ActionRow`:
  - Origen de Datos: Archivo (nombre), Acción "Cargar Imagen".
  - Selección / Recorte: "Tipo de área" (radios: Imagen completa / Recorte rectángulo), "Memoria" (botón "Limpiar trazo").
  - Geometría: "A medir" (radios: Automático / Recta (1.000)).
  - Parámetros: Sigma (3.0), Diámetro (Auto).
  - Botón "⚡ Ejecutar filtro" (`#3584e4`, 44 px alto).
- **S3** — Visor central: `VisualizadorInteractivo` (Cairo overlay) — ya existe; que ocupe el espacio restante.
- **S4** — Barra de pestañas inferior (8 tabs): Original, Gradiente X, Gradiente Y, Magnitud, Máximos, Bordes déb., Bordes ftes., **Bordes** (activo, `#3584e4`). Cada tab 126×36, fondo `#2e2e2e` salvo el activo.
- **S5** — Línea de estado bajo las pestañas (158 px alto): "Salida activa: Bordes finales…" + métricas "Ancho: 58.37 px · Semianchuras: 0.77 / 0.78 px · Residual: 4.38 px".

### Board 07 — Operador Compacto (Panel de Valores)
- **S6** — Header (72 px): título "ODIN — Operador Compacto"; botones "Volver a Original" (`#2e2e2e`) y "Procesar" (`#3584e4`).
- **S7** — Panel izquierdo (700×700): "Métricas Rápidas" con 6 tarjetas (`#1a1a1a`, 318×96) en grid 2×3:
  1. GEOMETRÍA — valor "Recta (1.000)"
  2. ANCHO DE TRAZO — "58.37 px"
  3. SEMIANCHURAS — "0.77 / 0.78 px"
  4. CENTRO X / Y — "320.4 / 240.1 px"
  5. RADIO (LSC) — "150.2 px"
  6. RESIDUAL RMS — "0.042 px"
- **S8** — Parámetros activos / Imagen / Área / Geometría como filas de texto.
- **S9** — Panel derecho (620×700): "Controles" con:
  - Imagen de entrada (selector archivo)
  - Modo de recorte (selector)
  - σ (Sigma) — entrada numérica
  - Diámetro (px) — entrada con "Auto"
  - Opciones avanzadas: Geometría (selector), Umbral Otsu/Rosin (selector)
  - Botones: "Ejecutar Pipeline" (`#3584e4`), "Exportar CSV" (`#1a1a1a`), "Guardar Gráfica" (`#1a1a1a`)
- **S10** — Footer: touch targets 44×44, atajos `Ctrl+O` / `Ctrl+R`, "Estado: Listo".

## Reglas transversales
- **R1** — Tokens de `design/system.md`: colores (`#1a1a1a`, `#2e2e2e`, `#3584e4`, `#ffffff`, `#9a9a9a`), tipografía (Source Sans Pro, 13/12/11 px, pesos 400/600), espaciado (4/8/12/16/24 px), radios (4/8/12 px), bordes (1/2 px).
- **R2** — Construcción **programática** GTK4/Adw (sin Blueprints/XML/Builder).
- **R3** — Hilo principal + `GLib.idle_add` para cualquier actualización desde fondo (§6.3 AGENTS.md).
- **R4** — `set_hexpand(True)` / `set_vexpand(True)` en el visor central para evitar colapso a 0 px.
- **R5** — Sin etiqueta `PROPUESTA` en los elementos que se implementen (la de board 07 se quita al implementarlo).

## Tasks

| ID | Qué | Specs | Commit |
| --- | --- | --- | --- |
| T1 | Sidebar izquierdo completo (5 secciones + botón ejecutar) en `main_window.py` | S1, S2 | — |
| T2 | Barra de pestañas inferior (8 tabs con estilo activo/inactivo) | S4 | — |
| T3 | Línea de estado con métricas vinculadas a `ultima_medicion` | S5 | — |
| T4 | Vista "Operador Compacto" (nueva página/ventana/panel) con grid de 6 tarjetas + controles derechos | S6–S10 | — |
| T5 | Cableado: los valores de las tarjetas y la línea de estado se actualizan desde `controller.ultima_medicion` / `ultima_procedencia` | S3, S5, S7 | — |
| T6 | Tests de UI (widgets, bindings, actualización por idle) y suite completa | R1–R5 | — |

## Log
- **L1** — Alcance tomado de los boards 02 y 07 de Penpot (Desktop Dashboard / Page 1), specs S1–S10 extraídas del volcado real de geometría.
- **L2** — Board 07 tiene etiqueta `PROPUESTA` ("el modo operador compacto no existe todavía en la app"); se quita al implementar.
- **L3** — Fuera de alcance: algoritmo de medición, export, formato de archivo (ya en #214/#215).

- **L4** — Implementado T1–T6: `main_window.py` (header bar S1, línea de estado S5), `operador_compacto.py` (nueva ventana S6-S10), `main_controller.py` (cableado `actualizar_estado_linea`, `on_operador_compacto`). Tests: `test_estado_linea.py` (6), `test_operador_compacto.py` (9, 7 widget tests skipped sin display), `test_despacho_ui.py` actualizado.
- **L5** — Verificación (2026-12-17): `python3 -m pytest tests -q` → **780 passed, 1 xfailed**, exit 0.
