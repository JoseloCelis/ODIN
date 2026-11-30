# Artboards ODIN — espejo estático de Penpot

Los siete HTML son **espejos estáticos** de los boards de Penpot
(`Desktop Dashboard` / `Page 1`), numerados y ordenados igual que el canvas.
Penpot es la fuente; estos archivos no se editan a mano.

| archivo | board de Penpot |
|---|---|
| `01-system-tokens.html` | 01 - System Design Tokens |
| `02-dashboard-principal.html` | 02 - Dashboard Principal ODIN |
| `03-recorte-interactivo.html` | 03 - Recorte Interactivo |
| `04-resultados-pipeline.html` | 04 - Resultados del Pipeline (8 Etapas) |
| `05-pipeline-workflow.html` | 05 - Pipeline Workflow (9 Etapas) |
| `06-interactive-viewer.html` | 06 - Interactive Viewer (Inspeccion) |
| `07-operador-compacto.html` | 07 - Operador Compacto |

`01` y `02` se generan desde la geometría real del board (ver abajo); `03`–`07`
son artboards escritos a mano y quedan como estaban.

## Fuente

Source Sans Pro Regular y SemiBold, WOFF2 de Google Fonts, SIL OFL 1.1.
`design/fonts/` guarda el original y su `OFL.txt`; los boards `01`/`02` llevan
la fuente **embebida** como `data:` URI, así que se ven igual sin instalar nada
en el sistema y también servidos por el canvas de Gentle Design (que sirve cada
artboard desde `files/<slug>/`, donde una ruta `../fonts/` no resuelve).

## Regenerar 01 y 02

No hay script versionado: el generador corre dentro del plugin de Penpot
(MCP local, `http://localhost:4401/mcp`), con el archivo abierto y el plugin
conectado. Dos pasos en codemode:

1. Volcar el board:

```js
function walk(n,out){for(const c of (n.children||[])){out.push(c);walk(c,out);}return out;}
const boards = penpot.currentPage.findShapes()
  .filter(s => s.type === 'board' && /^(01|02) - /.test(s.name));
// por forma: tipo, nombre, x/y (coordenadas de PÁGINA), width/height, rotation,
// opacity, visible, clipContent, fills[{fillColor,fillOpacity}],
// strokes[{strokeColor,strokeOpacity,strokeWidth,strokeStyle,strokeWidthTop/Right/Bottom/Left}],
// borderRadiusTopLeft/TopRight/BottomRight/BottomLeft, shadows[],
// y en texto: characters, fontSize, fontWeight, align, lineHeight, letterSpacing.
```

2. Emitir un `div` absoluto por forma dentro de un board de 1440×900:
   `left/top` = coordenada de página menos la del board, `background-color` sólo
   en formas (nunca en texto: el `fill` del texto es su `color`),
   `border` desde `strokes`, `border-radius` por esquina, `box-shadow` desde
   `shadows`, y en texto `white-space: pre` (Penpot usa `auto-width`, no envuelve).

## Verificar sin ver

Render headless a 1440×900 y diff contra el PNG que exporta Penpot
(`export_shape`). Medido el 2026-11-30:

- formas no-texto: **0.065 %** (`02`) y **0.159 %** (`01`) de píxeles distintos;
- texto: misma cantidad de tinta (14.01 % vs 14.01 %) y **0 px** de desvío
  mediano de posición; el residuo es rasterizado del glifo, no geometría.
