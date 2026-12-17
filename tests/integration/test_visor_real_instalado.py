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
import os

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
import pytest
from gi.repository import Adw, Gdk, Gtk

import odin.views.main_window as modulo_ventana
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


def _construir_ventana(salida: io.StringIO) -> OdinMainWindow:
    return OdinMainWindow(
        application=None,
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(salida),
    )


def test_fallo_forzado_del_visor_cae_a_picture_con_error(monkeypatch) -> None:
    """Cierre #187: un fallo de construcción produce el fallback Y una línea ERROR."""

    class _VisorRoto:
        def __init__(self) -> None:
            raise RuntimeError("fallo forzado de construcción")

    monkeypatch.setattr(modulo_ventana, "VisualizadorInteractivo", _VisorRoto)

    salida = io.StringIO()
    win = _construir_ventana(salida)

    assert type(win.image_container) is Gtk.Picture, (
        "el fallo del visor no produjo el fallback a Gtk.Picture"
    )
    texto = salida.getvalue()
    assert "WINDOW_INIT" in texto and "ERROR" in texto, (
        f"no se emitió la línea ERROR de WINDOW_INIT: {texto!r}"
    )
    assert "fallo forzado" in texto


@pytest.mark.parametrize("error_programacion", [NameError, ImportError])
def test_error_de_programacion_no_queda_atrapado(
    monkeypatch, error_programacion: type[Exception]
) -> None:
    """Cierre #187 + advisory R3: NameError e ImportError se propagan por igual."""

    class _VisorRoto:
        def __init__(self) -> None:
            raise error_programacion("fallo de programación")

    monkeypatch.setattr(modulo_ventana, "VisualizadorInteractivo", _VisorRoto)

    with pytest.raises(error_programacion):
        _construir_ventana(io.StringIO())


def test_fallo_fatal_de_arranque_muestra_dialogo_real(monkeypatch, capsys) -> None:
    """Issue #201: el fallo fatal se ve en pantalla, no sólo en el log.

    La ventana principal no llega a construirse, así que la app debe presentar
    un `Adw.AlertDialog` modal sobre una ventana mínima, dejar constancia en
    stderr y en el registro, y terminar con estado ≠ 0 sin degradar el visor.
    """

    class _VisorRoto:
        def __init__(self) -> None:
            raise ImportError("dependencia rota del visor")

    monkeypatch.setattr(modulo_ventana, "VisualizadorInteractivo", _VisorRoto)

    salida = io.StringIO()
    app = modulo_ventana.ODINAdwaita(
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(salida),
        # Id único por corrida: con el id real, si hay una instancia de ODIN
        # viva, GApplication la reusa como proceso remoto, `activate()` no
        # corre `on_activate` en este proceso y el test cuelga esperando al
        # bus. Con un id propio, esta app es siempre la primaria.
        application_id=f"com.detectorDistancias.Odin.test-{os.getpid()}",
    )
    app.register(None)
    app.activate()

    assert isinstance(app.error_arranque, ImportError), (
        f"on_activate no registró el error de arranque: {app.error_arranque!r}"
    )
    assert isinstance(app.dialogo_error, Adw.AlertDialog), (
        f"no se presentó un Adw.AlertDialog real: {app.dialogo_error!r}"
    )
    assert isinstance(app.ventana_error, Adw.ApplicationWindow), (
        "el diálogo modal no tiene ventana padre presentada"
    )

    # Sin ventana principal, el aviso de stderr y la línea ERROR del registro son
    # la única señal de que el fallo ocurrió: si desaparecen, la app vuelve a
    # morir muda, que es justo lo que #187 vino a corregir.
    error_emitido = capsys.readouterr().err
    assert "[ODIN] WINDOW_INIT | ERROR" in error_emitido, (
        f"el fallo no se reportó a stderr: {error_emitido!r}"
    )
    assert "dependencia rota del visor" in error_emitido, (
        f"stderr no incluye el detalle del fallo: {error_emitido!r}"
    )

    registro = salida.getvalue()
    assert "WINDOW_INIT" in registro and "ERROR" in registro, (
        f"el fallo no quedó registrado con nivel ERROR: {registro!r}"
    )
    assert "dependencia rota del visor" in registro


class _AppFalsa:
    """Doble de `ODINAdwaita`: sin GUI, con la interfaz que `main()` consulta."""

    def __init__(self, error_arranque: BaseException | None) -> None:
        self.error_arranque = error_arranque

    def run(self, _argv: list[str]) -> int:
        return 0


@pytest.mark.parametrize(
    ("error_arranque", "esperado"),
    [(ImportError("dependencia rota"), 1), (None, 0)],
)
def test_main_traduce_el_fallo_de_arranque_al_estado_de_salida(
    monkeypatch, error_arranque: BaseException | None, esperado: int
) -> None:
    """`main()` sale con 1 si el arranque falló y con 0 si no lo hizo."""
    monkeypatch.setattr(
        modulo_ventana, "ODINAdwaita", lambda **_kw: _AppFalsa(error_arranque)
    )

    assert modulo_ventana.main(["odin"]) == esperado
