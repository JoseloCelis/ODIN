"""Coordenadas de imagen bajo el ratón en el visor (pedido del usuario).

El operador necesita leer en qué píxel está el mouse para estimar el
diámetro del círculo. El visor muestra una etiqueta discreta con las
coordenadas **de imagen** (píxeles), acotadas a los límites del ráster,
usando la misma transformación CONTAIN del recorte (S4). Requiere display
GDK; sin él los tests se omiten (patrón de `tests/unit/views/`).
"""

import io

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')

import pytest
from gi.repository import Gdk, GdkPixbuf

from odin.bootstrap import StartupLogger, run_bootstrap
from odin.views.interactive_viewer import VisualizadorInteractivo

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la ventana",
)


def _visor_con_imagen(tam_imagen: tuple[int, int]) -> VisualizadorInteractivo:
    visor = VisualizadorInteractivo()
    pixbuf = GdkPixbuf.Pixbuf.new(
        GdkPixbuf.Colorspace.RGB, True, 8, tam_imagen[0], tam_imagen[1]
    )
    visor.cargar_imagen(pixbuf)
    # Sin asignación de ventana (los tests no muestran el widget), el visor
    # usa el último tamaño conocido: lo fijamos a la imagen, escala 1:1.
    visor._tam_widget = tam_imagen
    return visor


def test_al_mover_el_raton_muestra_coordenadas_de_imagen() -> None:
    visor = _visor_con_imagen((200, 100))

    visor._al_mover_raton(None, 50.0, 25.0)

    assert visor.etiqueta_coordenadas.get_visible()
    assert visor.etiqueta_coordenadas.get_text() == "X 50  Y 25"


def test_al_salir_el_raton_se_oculta_la_etiqueta() -> None:
    visor = _visor_con_imagen((200, 100))
    visor._al_mover_raton(None, 50.0, 25.0)

    visor._al_salir_raton(None)

    assert not visor.etiqueta_coordenadas.get_visible()


def test_sin_imagen_no_hay_coordenadas() -> None:
    visor = VisualizadorInteractivo()

    visor._al_mover_raton(None, 50.0, 25.0)

    assert not visor.etiqueta_coordenadas.get_visible()


def test_coordenadas_acotadas_a_los_limites_de_la_imagen() -> None:
    """Un puntero fuera del ráster (letterbox) vuelve al borde pintado."""
    visor = _visor_con_imagen((200, 100))

    visor._al_mover_raton(None, 500.0, 300.0)

    assert visor.etiqueta_coordenadas.get_text() == "X 200  Y 100"
