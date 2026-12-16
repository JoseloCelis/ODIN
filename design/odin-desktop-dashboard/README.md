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
| `06-interactive-viewer.html` | 06 - Visor Interactivo (Circulo) | 1440×900 |
| `07-operador-compacto.html` | 07 - Operador Compacto | 1440×900 |
| `08-visor-interactivo-trazo.html` | 08 - Visor Interactivo (Trazo Medido) | 1440×900 |

Los ocho espejos se generan desde la geometría real del board. El board `01`
muestra los 59 tokens del set `ODIN System` (21 colores, 13 tamaños, 3 pesos,
1 familia, 6 espaciados, 9 radios, 4 sombras, 2 bordes) y los 4 componentes
maestros.

## Fuente

Source Sans Pro Regular y SemiBold, WOFF2 de Google Fonts, SIL OFL 1.1.
`design/fonts/` guarda el original y su `OFL.txt`; todos los espejos llevan la
fuente **embebida** como `data:` URI, así que se ven igual sin instalar nada en
el sistema y también servidos por el canvas de Gentle Design (que sirve cada
artboard desde `files/<slug>/`, donde una ruta `../fonts/` no resuelve).

## Iconos

La app dibuja su barra con `Gtk.Button.new_from_icon_name`, así que no hay texto:
los boards lo reflejan con **glifos de texto**, igual que el `⚡` de «Procesar» —
no con formas dibujadas. Se probó dibujarlos con rectángulos y elipses (el
generador sólo emite `rectangle`, `text` y `ellipse`, y no puede llevar trazados) y
se veían mal: un engranaje hecho de anillo y cuatro rectángulos no lee como icono.

| icono de la app | board | glifo |
|---|---|---|
| `document-open-symbolic` | 02, 03, 07 | `🗁` |
| `open-menu-symbolic` | 02, 03 | `☰` |
| `emblem-system-symbolic` | 02, 03 | `⚙` |

**Atención:** Penpot y Chrome no renderizan esos glifos con la misma fuente de
respaldo. Medido el 2026-12-01 sobre los botones de 76×44: la tinta dibujada
difiere 33 % (`🗁`), 35 % (`☰`) y 54 % (`⚙`) entre el export de Penpot y el render
del espejo. El glifo que se ve en el canvas es el de Chrome; si hace falta que
ambos coincidan, hay que fijar una familia concreta que tenga el glifo, no
depender del respaldo del sistema.

### Iconos que los boards no dibujan

El `Adw.ViewSwitcher` de resultados de la app lleva un icono por pestaña. Los
boards no los dibujan, así que quedan inventariados acá:

| pestaña | icono de la app |
|---|---|
| Original | `image-x-generic-symbolic` |
| Gradiente X | `go-next-symbolic` |
| Gradiente Y | `go-down-symbolic` |
| Magnitud | `view-grid-symbolic` |
| Maximos | `view-grid-symbolic` |
| Bordes debiles | `view-conceal-symbolic` |
| Bordes fuertes | `focus-windows-symbolic` |
| Bordes | `focus-windows-symbolic` |

Las tres pruebas de `tests/tools/test_gen_mirror.py` fijan los defectos que ya
aparecieron al regenerar: el orden de `children` es el z-order (nunca se ordena por
`(y, x)`), las coordenadas de página se restan una sola vez y las sombras se emiten
con sus desplazamientos y color. Cada prueba se verificó mutando el generador: la
mutación correspondiente la pone en rojo y sólo a ella.

## Regenerar los espejos

El generador está versionado: `design/tools/gen_mirror.py`. Recibe por `stdin` la
lista de boards volcados y escribe cada espejo en su ruta (board `01` →
`design/system.html`), resolviendo fuentes y carpeta de salida por rutas
relativas al propio script.

**Regla que no se negocia:** las formas se emiten en el **orden de `children` de
Penpot**, que es el z-order. Ordenarlas por `(y, x)` deja debajo la etiqueta que
Penpot muestra encima (medido: 330 px de diferencia en la zona contra los 208 px
de una etiqueta nunca tapada).

1. Volcar cada board desde el plugin de Penpot (MCP local,
   `http://localhost:4401/mcp`) en codemode. Por board:

```js
function walk(n,o){for(const c of (n.children||[])){o.push(c);walk(c,o);}return o;}
const b = penpot.currentPage.findShapes()
  .find(s => s.type === 'board' && /^01 - /.test(s.name));
// se emite un objeto por board y un objeto por forma con:
//   t: rectangle | text | ellipse
//   x, y            coordenadas de PÁGINA, sin restar el board
//   w, h            width, height
//   rad: [tl,tr,br,bl]   border-radius por esquina
//   op             opacity
//   fill: {c: fillColor, a: fillOpacity}
//   stroke: {c, a, w: [4], s}
//   shadows: [{x: offsetX, y: offsetY, blur, spread, c: color.color, a: color.opacity}]
//   tx (sólo texto): {c: characters, fs, fw, al, lh, ls}
```

   `fontSize`, `fontWeight` y `strokeWidth*` vuelven como **string**: parsear con
   `parseFloat`. Las sombras usan `offsetX`/`offsetY`, y su color es
   `color: { color, opacity }`. El board se vuelca en **coordenadas de página**:
   el generador resta las del board una sola vez.

2. Generar:

```bash
cat /tmp/v/all.json | python3 design/tools/gen_mirror.py
```

## Verificar sin ver

Render headless al tamaño nativo del board y diff contra el PNG que exporta
Penpot (`export_shape`), separando el área de texto del resto — el glifo se
rasteriza distinto y no es geometría. Medido el 2026-12-01, tras generar en el
z-order real:

- boards de 1440×900: **1.34 %** (04) y **1.48 %** (06) de píxeles distintos en
  global, y una etiqueta bien pintada mide **208 px distintos de 1152** en su
  caja; si aparece por encima de 290 px está tapada por una forma;
- system board: **0.0084 %** de píxeles distintos **fuera de las cajas de texto**
  (146 px) y 2.36 % global, porque es el board más denso en texto de los siete.
