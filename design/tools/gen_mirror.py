#!/usr/bin/env python3
"""Genera los espejos HTML de los boards de Penpot desde un volcado normalizado.

Entrada: JSON por stdin, lista de boards:
  { "n": "01 - ...", "file": "01-system-tokens.html", "x": 0, "y": 0,
    "w": 1440, "h": 900, "fill": {"c": "#1a1a1a", "a": 1},
    "shapes": [ { "t": "rectangle|text|ellipse", "x": 38, "y": 1024, "w": 57,
                  "h": 16, "rad": [0,0,0,0], "op": 1,
                  "fill": {"c": "#ffffff", "a": 1},
                  "stroke": {"c": "#3a3a3a", "a": 1, "w": [1,1,1,1], "s": "solid"},
                  "tx": {"c": "Abrir", "fs": 13, "fw": 600, "al": "left",
                         "lh": 1.2, "ls": 0} } ] }

No edita a mano: lo que se ve en el HTML es la geometría real del board.
"""
import base64
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]  # design/
FONTS = ROOT / "fonts"
ICONS = ROOT / "icons"
OUT = ROOT / "odin-desktop-dashboard"

FONT_FACES = ""
for name, weight in (("SourceSansPro-Regular.woff2", 400), ("SourceSansPro-SemiBold.woff2", 600)):
    path = FONTS / name
    if not path.exists():
        sys.exit(f"falta la fuente {path}")
    b64 = base64.b64encode(path.read_bytes()).decode()
    FONT_FACES += (
        "  @font-face { font-family: 'Source Sans Pro'; font-style: normal;"
        f" font-weight: {weight};\n"
        f"    src: url(data:font/woff2;base64,{b64}) format('woff2'); font-display: block; }}\n"
    )

HEAD = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<!-- Espejo estático del board "{board}" de Penpot (Desktop Dashboard / Page 1).
     Generado desde la geometría real del board; no editar a mano. -->
<style>
{fonts}
  html, body {{ margin: 0; padding: 0; background: {bg}; }}
  .board {{ position: relative; width: {w}px; height: {h}px; background: {bg};
    overflow: hidden; font-family: 'Source Sans Pro', 'Source Sans 3', system-ui, sans-serif; }}
  .s {{ position: absolute; box-sizing: border-box; }}
  .t {{ position: absolute; margin: 0; white-space: pre; line-height: 1.2;
    font-family: 'Source Sans Pro', 'Source Sans 3', system-ui, sans-serif; }}
  .i {{ position: absolute; overflow: visible; }}
</style>
</head>
<body>
<div class="board">
"""

TAIL = """</div>
</body>
</html>
"""


def rgba(fill, prop="c"):
    color = fill.get(prop)
    alpha = fill.get("a", 1)
    if alpha is None:
        alpha = 1
    if alpha >= 1:
        return color
    return f"rgba({int(color[1:3], 16)},{int(color[3:5], 16)},{int(color[5:7], 16)},{alpha})"


def px(value):
    return f"{round(value, 2):g}px"


def box(shape, board, min_w=0.0):
    x = shape["x"] - board["x"]
    y = shape["y"] - board["y"]
    w = max(shape["w"], min_w)
    return f"left:{px(x)};top:{px(y)};width:{px(w)};height:{px(shape['h'])};"


def common(shape):
    css = ""
    radius = shape.get("rad") or [0, 0, 0, 0]
    if shape["t"] == "ellipse":
        css += "border-radius:50%;"
    elif any(r for r in radius):
        css += f"border-radius:{' '.join(px(r) for r in radius)};"
    opacity = shape.get("op")
    if opacity is not None and opacity < 1:
        css += f"opacity:{opacity:g};"
    stroke = shape.get("stroke")
    if stroke:
        widths = stroke["w"]
        css += (
            f"border-style:{'dashed' if stroke['s'] == 'dashed' else 'solid'};"
            f"border-width:{' '.join(px(w) for w in widths)};"
            f"border-color:{rgba(stroke)};"
        )
    shadows = shape.get("shadows") or []
    if shadows:
        parts = []
        for sh in shadows:
            inset = "inset " if sh.get("inset") else ""
            color = rgba({"c": sh.get("c") or "#000000", "a": sh.get("a", 1)})
            parts.append(
                f"{inset}{px(sh.get('x', 0))} {px(sh.get('y', 0))} "
                f"{px(sh.get('blur', 0))} {px(sh.get('spread', 0))} {color}"
            )
        css += f"box-shadow:{', '.join(parts)};"
    return css


def render_icon(shape, board):
    """Icono simbólico: los mismos SVG de Adwaita que carga la app, coloreados por CSS."""
    source = ICONS / f"{shape['icon']}.svg"
    if not source.exists():
        sys.exit(f"falta el icono {source}")
    markup = re.sub(r"<\?xml[^>]*\?>\s*", "", source.read_text(encoding="utf-8")).strip()
    color = rgba(shape.get("fill") or {"c": "#ffffff", "a": 1})
    css = box(shape, board) + f"color:{color};" + common(shape)
    return markup.replace("<svg ", f'<svg class="i" style="{css}" ', 1) + "\n"


def render_shape(shape, board):
    if shape.get("icon"):
        return render_icon(shape, board)
    if shape["t"] == "text":
        tx = shape.get("tx") or {}
        text = (tx.get("c") or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        css = box(shape, board)
        fill = shape.get("fill")
        if fill and fill.get("c"):
            css += f"color:{rgba(fill)};"
        css += f"font-size:{px(tx.get('fs', 13))};font-weight:{tx.get('fw', 400)};"
        if tx.get("al") and tx["al"] != "left":
            css += f"text-align:{tx['al']};"
        if tx.get("ls"):
            css += f"letter-spacing:{tx['ls']}px;"
        if tx.get("lh") and abs(float(tx["lh"]) - 1.2) > 0.01:
            css += f"line-height:{tx['lh']};"
        css += common(shape)
        return f'<div class="t" style="{css}">{text}</div>\n'
    css = box(shape, board) + common(shape)
    fill = shape.get("fill")
    if fill and fill.get("c"):
        css += f"background:{rgba(fill)};"
    return f'<div class="s" style="{css}"></div>\n'


def main():
    boards = json.load(sys.stdin)
    written = []
    for board in boards:
        bg = rgba(board.get("fill") or {"c": "#1a1a1a", "a": 1})
        parts = [HEAD.format(
            title=board.get("title") or board["n"],
            board=board["n"],
            fonts=FONT_FACES,
            bg=bg,
            w=round(board["w"]),
            h=round(board["h"]),
        )]
        for shape in board["shapes"]:  # orden real de Penpot = z-order; ordenar por (y, x) ocultaba etiquetas
            parts.append(render_shape(shape, board))
        parts.append(TAIL)
        html = "".join(parts)
        target = pathlib.Path(board["out"]) if board.get("out") else OUT / board["file"]
        target.write_text(html, encoding="utf-8")
        written.append((board.get("file") or target.name, len(board["shapes"]), len(html)))
    for name, shapes, size in written:
        print(f"{name:34} {shapes:3} formas  {size:7} bytes")


if __name__ == "__main__":
    main()
