# Sistema de Diseño ODIN

Especificado acá y espejado en Penpot (archivo `Desktop Dashboard`, página `Page 1`).
**Las escalas viven en los tokens de Penpot**; este archivo es el contrato legible para humanos y agentes.

Token set activo: `ODIN System` — 59 tokens en 8 tipos. Cada fila de las tablas de abajo es un token:
la primera celda es su nombre canónico de custom property CSS (así lo lee el inspector del canvas),
la segunda su valor, la tercera su uso y la cuarta el nombre con el que vive en Penpot.

## Typography — tipografía (font)

Familia: **Source Sans Pro**. En la Plugin API de Penpot el id interno es `sourcesanspro`; el nombre con espacios (`'Source Sans Pro'`) es rechazado.

La familia **no viene instalada**: los artboards embeben `SourceSansPro-Regular.woff2` y `-SemiBold.woff2` como `data:` URI, así se ven igual sin instalar nada y también bajo el canvas. Los originales y su licencia (SIL OFL 1.1) viven en `design/fonts/`.

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--font-family-ui` | `sourcesanspro` | Familia única de la interfaz | `font.ui` |
| `--font-weight-regular` | `400` | Texto corrido | `weight.regular` |
| `--font-weight-semibold` | `600` | Títulos y etiquetas | `weight.semibold` |
| `--font-weight-bold` | `700` | Énfasis máximo | `weight.bold` |
| `--font-size-label` | `10px` | Rótulo mínimo, bajo un control | `type.label` |
| `--font-size-caption` | `11px` | Pie y nota al margen | `type.caption` |
| `--font-size-small` | `12px` | Texto secundario chico | `type.small` |
| `--font-size-body` | `13px` | Texto corrido por defecto | `type.body` |
| `--font-size-ui` | `14px` | Controles y formularios | `type.ui` |
| `--font-size-body-lg` | `15px` | Texto corrido destacado | `type.body-lg` |
| `--font-size-subtitle` | `16px` | Subtítulo | `type.subtitle` |
| `--font-size-heading-sm` | `18px` | Título de tarjeta | `type.heading-sm` |
| `--font-size-heading` | `20px` | Título de sección | `type.heading` |
| `--font-size-heading-md` | `22px` | Título de panel | `type.heading-md` |
| `--font-size-heading-lg` | `24px` | Título de diálogo | `type.heading-lg` |
| `--font-size-display` | `28px` | Cifra medida | `type.display` |
| `--font-size-title` | `32px` | Título de ventana | `type.title` |

Los 8 boards tienen **0 textos con tamaño literal**: cada texto lleva el token de `fontSize` cuyo valor coincide con su tamaño, y el board `01` muestra los 13 tamaños como espécimen.

## Colors — colores (color)

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--color-bg-base` | `#1A1A1A` | Fondo principal | `color.bg-base` |
| `--color-bg-canvas` | `#141414` | Lienzo de la app | `color.bg-canvas` |
| `--color-surface` | `#2E2E2E` | Tarjetas y controles | `color.surface` |
| `--color-surface-alt` | `#242424` | Panel lateral | `color.surface-alt` |
| `--color-border` | `#3A3A3A` | Borde por defecto | `color.border` |
| `--color-border-soft` | `#303030` | Separadores suaves | `color.border-soft` |
| `--color-border-strong` | `#555555` | Borde de foco | `color.border-strong` |
| `--color-grid-line` | `#2F2F2F` | Líneas de grilla | `color.grid-line` |
| `--color-accent` | `#3584E4` | Acción primaria | `color.accent` |
| `--color-accent-hover` | `#1C71D8` | Acento en hover | `color.accent-hover` |
| `--color-text-primary` | `#FFFFFF` | Texto principal | `color.text-primary` |
| `--color-text-secondary` | `#9A9A9A` | Texto secundario | `color.text-secondary` |
| `--color-text-disabled` | `#777777` | Texto deshabilitado | `color.text-disabled` |
| `--color-success` | `#26A269` | Indicador de éxito | `color.success` |
| `--color-success-strong` | `#57E389` | Éxito con contraste | `color.success-strong` |
| `--color-success-bg` | `#1E3A2F` | Fondo de éxito | `color.success-bg` |
| `--color-warning` | `#F59E0B` | Aviso | `color.warning` |
| `--color-warning-strong` | `#F5C211` | Aviso con contraste | `color.warning-strong` |
| `--color-error` | `#EF4444` | Error | `color.error` |
| `--color-bg-viewer` | `#101010` | Lienzo del visor | `color.bg-viewer` |
| `--color-bg-trace` | `#1E1E1E` | Trazo sobre el visor | `color.bg-trace` |

## Spacing — espaciado (spacing)

Escala de 4 px, seis pasos. El board `01` dibuja cada valor como barra de `valor × 8` px, así la barra y el rótulo no pueden contradecirse.

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--space-xs` | `4px` | Separación mínima | `spacing.xs` |
| `--space-sm` | `8px` | Dentro de un control | `spacing.sm` |
| `--space-md` | `12px` | Entre controles | `spacing.md` |
| `--space-lg` | `16px` | Entre grupos | `spacing.lg` |
| `--space-xl` | `24px` | Entre secciones | `spacing.xl` |
| `--space-2xl` | `32px` | Margen de página | `spacing.2xl` |

## Radius — radios (radius)

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--radius-xs` | `2px` | Detalle interno | `radius.xs` |
| `--radius-sm` | `4px` | Chip | `radius.sm` |
| `--radius-button` | `6px` | Botón | `radius.button` |
| `--radius-md` | `8px` | Control | `radius.md` |
| `--radius-lg` | `12px` | Tarjeta | `radius.lg` |
| `--radius-card` | `12px` | Tarjeta de board | `radius.card` |
| `--radius-window` | `12px` | Ventana | `radius.window` |
| `--radius-xl` | `16px` | Panel flotante | `radius.xl` |
| `--radius-full` | `9999px` | Píldora y círculo | `radius.full` |

`radius.button` es 6 y no 8 porque Adwaita renderiza 6. Para aplicar radios con `applyToken` hay que pasar las cuatro esquinas: `'all'` falla.

## Shadow — sombras (shadow)

Alfas calibrados para fondo `#1A1A1A`: con 5 % y 10 % de negro la sombra bajaba 1 y 2 niveles de 255, imperceptible. Por eso 18 / 28 / 38 %.

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--shadow-sm` | `0 1px 2px rgba(0,0,0,0.18)` | Reposo | `shadow.sm` |
| `--shadow-md` | `0 4px 6px rgba(0,0,0,0.28)` | Tarjeta elevada | `shadow.md` |
| `--shadow-lg` | `0 10px 15px rgba(0,0,0,0.38)` | Diálogo | `shadow.lg` |
| `--shadow-focus` | `0 0 0 2px #3584E4` | Anillo de foco | `shadow.focus` |

## Borders — bordes (border)

| Token | Valor | Uso | Penpot |
| --- | --- | --- | --- |
| `--border-thin` | `1px` | Borde por defecto | `border.thin` |
| `--border-thick` | `2px` | Borde de foco | `border.thick` |

## Componentes (4 maestros)

`Boton/sugerido` · `Boton/plano` · `Boton/destructivo` · `Badge/estado`, tomados de la franja de referencia al pie del board `01`. **No recrearlos en otro lado.**

## Boards

Ocho boards: `01 System Design Tokens` (1440×1200, el system board canónico) y los siete artboards de 1440×900 — `02 Dashboard Principal` · `03 Recorte Interactivo` · `04 Resultados del Pipeline (8 Vistas)` · `05 Pipeline Workflow (9 Etapas)` · `06 Visor Interactivo (Círculo)` · `07 Operador Compacto` · `08 Visor Interactivo (Trazo Medido)`.

`04` cuenta las **8 vistas** del `Adw.ViewStack`; las **9 etapas** del pipeline son el board `05`. Todo lo que los boards muestran y la app todavía no implementa lleva una etiqueta `PROPUESTA` en `#F5C211` al lado del elemento (export CSV, gráfica Matplotlib, zoom, panel de Hough, semianchuras, modo operador compacto), y el board `07` lleva además una nota de alcance bajo su título. Los boards `06` y `08` (el visor) quedaron sin etiqueta `PROPUESTA` por decisión del usuario (2026-12-16): su geometría se implementa en la issue #215.

`06` y `08` son el mismo visor en dos estados de medición excluyentes — nunca se muestran círculo y trazo a la vez: `06` con el círculo detectado (LSC) y su ROI de recorte, `08` con el trazo medido (dos orillas, línea de centro y cota de ancho) y el panel en ángulo normal, distancia al origen, ancho del trazo y residual RMS.

Penpot es la fuente visual y manda la numeración y el orden. Los siete artboards de 1440×900 tienen espejo estático en `design/odin-desktop-dashboard/`, y el board `01` es el `design/system.html` que el canvas muestra como primer board de todo diseño. Ambos se generan desde la geometría real de Penpot; **no editar esos HTML a mano**: se cambia en Penpot y se regenera.

## Qué escribe cada cosa

| Acción | Escribe |
| --- | --- |
| Abrir el canvas (`/gentle:design open`) | sólo `layout.json` (posición de los boards) y `comments.json` (tus comentarios) |
| Exportar PNG/PDF/HTML desde el canvas | nada |
| Inspector de tokens del canvas | lee este archivo, sólo lectura |
| Sesión ejecutando la skill de diseño | artboards y `design.json` |
| Sync de la skill de diseño | este archivo y `system.html`, leyendo las fuentes del proyecto |

El sync va de **código a este archivo**, nunca al revés, y no toca Penpot. En ODIN no hay fuentes de las que leer (la UI es GTK4 programática, sin CSS ni Tailwind), así que un sync no encontraría nada y propondría un sistema mínimo: **este contrato se escribe a mano y no se regenera**. El otro «sync» del repo es `scripts/sync_docs.py`, que espeja este archivo a `docs/design/` y no tiene nada que ver con el anterior.

## Verificación

El export PNG es determinista: dos exports seguidos del mismo board dan los mismos bytes. Vincular un token cuyo valor coincide con el literal **no debe mover un byte**; si mueve, la mutación cambió algo más y hay que revertir antes de seguir.

Los espejos se verifican renderizando el HTML en headless a su tamaño nativo y comparándolo contra el PNG exportado: el residuo aceptado es el rasterizado del glifo, no geometría. Medido el 2026-11-30 sobre los siete boards: entre **0,87 % y 2,81 %** de píxeles distintos con la misma cantidad de tinta (diferencia menor a 0,2 puntos porcentuales en todos). El board `08` todavía no tiene esa medición.
