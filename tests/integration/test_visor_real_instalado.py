"""S5: la ventana principal instala el visor interactivo real (S5, T3).

`main_window` envuelve la construcción del visor en un `try/except` que cae a un
`Gtk.Picture` de respaldo y sólo deja un aviso en el registro: si la clase que
se instancia desaparece o falla, el resto de la suite sigue en verde mientras la
app pierde el visor y el arrastre de recorte. Esta prueba afirma que el widget
instalado es el visor real de `views/interactive_viewer`, que es la única
definición de la clase en `src/` (S2).

Requiere un display GDK; sin display el test se omite.
"""

import io

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
import pytest
from gi.repository import Gdk

from odin.bootstrap import StartupLogger, run_bootstrap
from odin.views.interactive_viewer import VisualizadorInteractivo
from odin.views.main_window import OdinMainWindow

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la ventana",
)


def test_la_ventana_instala_el_visor_interactivo_real() -> None:
    """El `image_container` es el visor de `views/`, no el `Gtk.Picture` de respaldo."""
    win = OdinMainWindow(
        application=None,
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(io.StringIO()),
    )

    instalado = type(win.image_container)
    assert isinstance(win.image_container, VisualizadorInteractivo), (
        f"la ventana instaló {instalado.__module__}.{instalado.__name__} en lugar "
        "del visor interactivo real (fallback silencioso del except de main_window)"
    )
