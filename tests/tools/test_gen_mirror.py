"""Pruebas del generador de espejos `design/tools/gen_mirror.py`.

Se prueba por su interfaz pública: el CLI lee el volcado normalizado de un board de
Penpot por stdin y escribe el HTML del espejo. Estas tres pruebas fijan los tres
defectos que ya aparecieron al regenerar los boards.
"""
import json
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
GEN = REPO / "design" / "tools" / "gen_mirror.py"


def genera(board, tmp_path):
    board = dict(board, out=str(tmp_path / "espejo.html"))
    proceso = subprocess.run(
        [sys.executable, str(GEN)],
        input=json.dumps([board]),
        capture_output=True,
        text=True,
    )
    assert proceso.returncode == 0, proceso.stderr
    return (tmp_path / "espejo.html").read_text(encoding="utf-8")


def board(shapes, x=0, y=0):
    return {
        "n": "prueba",
        "file": "prueba.html",
        "x": x,
        "y": y,
        "w": 400,
        "h": 300,
        "fill": {"c": "#1a1a1a", "a": 1},
        "shapes": shapes,
    }


def texto(contenido, x, y):
    return {
        "t": "text",
        "x": x,
        "y": y,
        "w": 64,
        "h": 18,
        "fill": {"c": "#ffffff", "a": 1},
        "tx": {"c": contenido},
    }


def rectangulo(x, y, w=100, h=40, **extra):
    forma = {
        "t": "rectangle",
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "fill": {"c": "#2e2e2e", "a": 1},
    }
    forma.update(extra)
    return forma


def test_respeta_el_orden_de_children_como_z_order(tmp_path):
    """El orden de las formas es el z-order de Penpot: nada se reordena por (y, x).

    Un board cuyo primer hijo está abajo y el segundo arriba debe emitirlos en ese
    orden; ordenarlos por (y, x) dejaba debajo la etiqueta que Penpot pinta encima.
    """
    html = genera(
        board([texto("primero", 10, 200), rectangulo(10, 0), texto("ultimo", 10, 100)]),
        tmp_path,
    )

    assert html.index("primero") < html.index("ultimo")


def test_resta_las_coordenadas_de_pagina_una_sola_vez(tmp_path):
    """Las coordenadas del volcado son de página: se restan una vez, no dos."""
    html = genera(board([texto("etiqueta", 560, 340)], x=500, y=300), tmp_path)

    assert "left:60px" in html
    assert "top:40px" in html
    assert "left:-440px" not in html
    assert "top:-260px" not in html


def test_emite_las_sombras_con_sus_desplazamientos(tmp_path):
    """Cada sombra sale con sus desplazamientos, difuminado, extensión y color."""
    html = genera(
        board(
            [
                rectangulo(
                    20,
                    20,
                    shadows=[
                        {
                            "x": 0,
                            "y": 4,
                            "blur": 6,
                            "spread": 0,
                            "c": "#000000",
                            "a": 0.28,
                        }
                    ],
                )
            ]
        ),
        tmp_path,
    )

    assert "box-shadow:0px 4px 6px 0px rgba(0,0,0,0.28);" in html


def test_emite_los_iconos_desde_los_svgde_la_app(tmp_path):
    """Un icono sale como el SVG real de la app, ubicado y con su color."""
    html = genera(
        board(
            [
                {
                    "t": "icon",
                    "icon": "document-open",
                    "x": 40,
                    "y": 20,
                    "w": 16,
                    "h": 16,
                    "fill": {"c": "#9a9a9a", "a": 1},
                }
            ]
        ),
        tmp_path,
    )

    assert '<svg class="i"' in html
    vector = (REPO / "design" / "icons" / "document-open.svg").read_text(encoding="utf-8")
    assert vector.split(">", 1)[1][:40] in html  # los mismos trazos del archivo
    assert "left:40px;top:20px;width:16px;height:16px;" in html
    assert "color:#9a9a9a;" in html
