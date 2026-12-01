# Artboards ODIN — espejo estático de Penpot

Los seis HTML de esta carpeta son **espejos estáticos** de los boards de Penpot
(`Desktop Dashboard` / `Page 1`), numerados y ordenados igual que el canvas.
Penpot es la fuente; estos archivos no se editan a mano: se cambia en Penpot y se
regeneran.

El board `01` no vive acá: es el **system board** canónico, y su espejo es
`design/system.html`, que el canvas de Gentle Design muestra como primer board de
todo diseño y encuadra a 1440×1200.

| archivo | board de Penpot | tamaño |
|---|---|---|
| `design/system.html` | 01 - System Design Tokens | 1440×1200 |
| `02-dashboard-principal.html` | 02 - Dashboard Principal ODIN | 1440×900 |
| `03-recorte-interactivo.html` | 03 - Recorte Interactivo | 1440×900 |
| `04-resultados-pipeline.html` | 04 - Resultados del Pipeline (8 Vistas) | 1440×900 |
| `05-pipeline-workflow.html` | 05 - Pipeline Workflow (9 Etapas) | 1440×900 |
| `06-interactive-viewer.html` | 06 - Interactive Viewer (Inspeccion) | 1440×900 |
| `07-operador-compacto.html` | 07 - Operador Compacto | 1440×900 |

Los siete espejos se generan desde la geometría real del board. El board `01`
muestra los 59 tokens del set `ODIN System` (21 colores, 13 tamaños, 3 pesos,
1 familia, 6 espaciados, 9 radios, 4 sombras, 2 bordes) y los 4 componentes
maestros.

## Fuente

Source Sans Pro Regular y SemiBold, WOFF2 de Google Fonts, SIL OFL 1.1.
`design/fonts/` guarda el original y su `OFL.txt`; todos los espejos llevan la
fuente **embebida** como `data:` URI, así que se ven igual sin instalar nada en
el sistema y también servidos por el canvas de Gentle Design (que sirve cada
artboard desde `files/<slug>/`, donde una ruta `../fonts/` no resuelve).

## Regenerar un espejo

No hay script versionado: el generador corre dentro del plugin de Penpot
(MCP local, `http://localhost:4401/mcp`), con el archivo abierto y el plugin
conectado. Dos pasos en codemode:

1. Volcar el board:

```js
function walk(n,out){for(const c of (n.children||[])){out.push(c);walk(c,out);}return out;}
const b = penpot.currentPage.findShapes()
  .find(s => s.type === 'board' && /^01 - /.test(s.name));
// por forma: tipo, nombre, x/y (coordenadas de PÁGINA), width/height, rotation,
// opacity, visible, clipContent, fills[{fillColor,fillOpacity}],
// strokes[{strokeColor,strokeOpacity,strokeWidth,strokeStyle,strokeWidthTop/Right/Bottom/Left}],
// borderRadiusTopLeft/TopRight/BottomRight/BottomLeft, shadows[],
// y en texto: characters, fontSize, fontWeight, align, lineHeight, letterSpacing.
```

2. Emitir un `div` absoluto por forma: `left/top` = coordenada de página menos la
   del board, `background-color` sólo en formas (nunca en texto: el `fill` del
   texto es su `color`), `border` desde `strokes`, `border-radius` por esquina,
   `box-shadow` desde `shadows`, y en texto `white-space: pre` (Penpot usa
   `auto-width`, no envuelve). El ancho/alto del `body` es el del board.

## Verificar sin ver

Render headless al tamaño nativo del board y diff contra el PNG que exporta
Penpot (`export_shape`), separando el área de texto del resto — el glifo se
rasteriza distinto y no es geometría. Medido el 2026-11-30:

- sistemas de 1440×900: entre **0.87 %** y **2.81 %** de píxeles distintos con
  la misma tinta (diferencia menor a 0.2 pp en todos);
- system board: **0.26 %** de píxeles distintos **fuera de las cajas de texto**
  (4058 px, todos tinta de glifo que se escapa 1–2 px del bbox), y 4.18 % global
  porque el board es el más denso en texto de los siete (91 textos).
