"""Etiqueta del círculo con centro y radio, como el board 06 (S2).

El board muestra «320.418 , 240.105  |  r 150.223 px»; la capa pintaba sólo el
radio. El formato vive en una función pura y el dibujo la usa tal cual.
"""

import cairo
import numpy as np

from odin.Ajustes import MedicionCirculo
from odin.views import overlay_medicion as overlay
from odin.views.overlay_medicion import dibujar_medicion, texto_circulo

IMAGEN = (200, 100)


def _circulo() -> MedicionCirculo:
    """Círculo de radio 30 px centrado en (100, 50)."""
    return MedicionCirculo(
        centro=np.array([100.0, 50.0]),
        radio_ajustado=30.0,
        radio_hough=30.0,
        pv=0.1,
        cobertura=0.9,
        hueco_deg=10.0,
        puntos=np.array([[130.0, 50.0], [100.0, 80.0], [70.0, 50.0]]),
    )


def test_texto_circulo_reproduce_el_board_06() -> None:
    """S2: el formato es el del board, con centro y radio."""
    assert texto_circulo((320.418, 240.105), 150.2233) == (
        "320.418 , 240.105 | r 150.223 px"
    )


def test_texto_circulo_usa_los_valores_medidos() -> None:
    """S2: centro y radio salen de la medición, formateados a tres decimales."""
    texto = texto_circulo((2185.3074, 1734.7921), 853.17249)

    assert texto == "2185.307 , 1734.792 | r 853.172 px"
    assert "853.172" in texto and "2185.307" in texto


def test_dibujar_medicion_escribe_el_texto_del_circulo(monkeypatch) -> None:
    """S2: el círculo dibujado usa el mismo texto que la función pura."""
    capturado: list[str] = []
    original = overlay.texto_circulo

    def _espia(centro, radio):
        texto = original(centro, radio)
        capturado.append(texto)
        return texto

    monkeypatch.setattr(overlay, "texto_circulo", _espia)

    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, 200, 100)
    dibujar_medicion(cairo.Context(superficie), _circulo(), IMAGEN, (200, 100))

    assert capturado == ["100.000 , 50.000 | r 30.000 px"]
