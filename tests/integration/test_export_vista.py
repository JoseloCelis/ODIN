"""Vista: ítem de export en el menú principal (Fase 3, T4; S1, S5, S10).

El ítem cuelga del `MenuButton` existente (S1, S5). Su sensibilidad vive en
la acción `win.exportar_mediciones`: en GTK4 un ítem de `Gio.Menu` sigue el
estado `enabled` de su acción, no una referencia al ítem. Sin medición la
acción está insensible (S10); con medición se habilita y el diálogo de
guardado propone el nombre que calcula `nombre_sugerido` de la capa de
salida.

Requiere un display GDK; sin display los tests se omiten.
"""

import io
from types import SimpleNamespace

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
import numpy as np
import pytest
from gi.repository import Gdk, GLib

from odin.Ajustes import MedicionTrazo
from odin.bootstrap import StartupLogger, run_bootstrap
from odin.controllers import main_controller
from odin.utils.salida_mediciones import Procedencia, nombre_sugerido
from odin.views import main_window as modulo_vista
from odin.views.main_window import OdinMainWindow

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la ventana",
)


def _ventana() -> OdinMainWindow:
    resultado = run_bootstrap("odin")
    return OdinMainWindow(
        application=None,
        bootstrap_result=resultado,
        logger=StartupLogger(io.StringIO()),
    )


def _medir(win: OdinMainWindow) -> None:
    """Deja una medición de trazo con su procedencia en el controlador."""
    win.controller.ultima_medicion = MedicionTrazo(
        linea_a=np.array([432.49, 205.0, 1.0, 0.0]),
        linea_b=np.array([490.97, 205.0, 1.0, 0.0]),
        ancho=58.3727,
        definicion="rectas",
        centro=np.array([461.73, 205.0, 1.0, 0.0]),
        puntos_a=np.array([[432.5, 200.0], [432.5, 210.0]]),
        puntos_b=np.array([[491.0, 200.0], [491.0, 210.0]]),
    )
    win.controller.ultima_procedencia = Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="operador",
        confianza=None,
    )


def _accion(win: OdinMainWindow):
    accion = win.lookup_action("exportar_mediciones")
    assert accion is not None, "la acción del ítem de export debe existir"
    return accion


# --- existencia y sensibilidad (S5, S10) -----------------------------------


def _drenar_idles() -> None:
    """Ejecuta los callbacks pendientes de `GLib.idle_add` sin bucle."""
    contexto = GLib.MainContext.default()
    while contexto.iteration(False):
        pass


def test_la_accion_de_export_existe_en_la_ventana() -> None:
    win = _ventana()

    _accion(win)


def test_la_accion_arranca_insensible_sin_medicion() -> None:
    win = _ventana()

    assert _accion(win).get_enabled() is False


def test_la_accion_se_habilita_cuando_hay_medicion() -> None:
    win = _ventana()
    _medir(win)

    win._actualizar_export_sensible()

    assert _accion(win).get_enabled() is True


def test_al_elegir_otra_imagen_la_accion_vuelve_a_insensible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """La medición anterior era de otra imagen: sin medición para esta (S10)."""
    win = _ventana()
    _medir(win)
    win._actualizar_export_sensible()
    assert _accion(win).get_enabled() is True

    # Doble de la carga: el archivo existe, la imagen decodifica y la vista
    # la recibe; sólo importa que el controlador olvide la medición vieja.
    win.controller.handle = SimpleNamespace(
        load_GrayImage=lambda _ctrl, _ruta: (False, "ok", np.zeros((4, 4))),
    )
    # T1: la conversión ya no cuelga de `handle`; se simula sobre el controlador.
    monkeypatch.setattr(main_controller, "matriz_a_pixbuf", lambda _matriz: None)
    win.mostrar_alerta = lambda *_a, **_k: None
    win.image_container = SimpleNamespace(cargar_imagen=lambda _pixbuf: None)

    class _Archivo:
        def get_path(self) -> str:
            return "/tmp/otra_imagen.bmp"

    class _Dialogo:
        def open_finish(self, _respuesta):
            return _Archivo()

    win.controller.on_file_opened_callback(_Dialogo(), None)

    assert win.controller.ultima_medicion is None
    assert _accion(win).get_enabled() is False


# --- el diálogo propone el nombre de `nombre_sugerido` ---------------------


class _DialogoFalso:
    """`Gtk.FileDialog` que sólo registra el nombre propuesto."""

    def __init__(self) -> None:
        self.nombre: str | None = None
        self.titulo: str | None = None

    @classmethod
    def new(cls) -> "_DialogoFalso":
        return cls()

    def set_title(self, titulo: str) -> None:
        self.titulo = titulo

    def set_initial_name(self, nombre: str) -> None:
        self.nombre = nombre

    def save(self, _parent, _cancelable, _callback) -> None:
        pass


def test_el_dialogo_de_export_propone_el_nombre_de_nombre_sugerido(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    win = _ventana()
    _medir(win)
    dialogos: list[_DialogoFalso] = []

    def _nuevo() -> _DialogoFalso:
        dialogo = _DialogoFalso()
        dialogos.append(dialogo)
        return dialogo

    monkeypatch.setattr(
        modulo_vista.Gtk, "FileDialog", SimpleNamespace(new=_nuevo)
    )

    win.on_exportar_mediciones(None, None)

    assert len(dialogos) == 1
    esperado = nombre_sugerido(
        "lineas", "img150.bmp", "2026-12-02-100000", "csv"
    )
    assert dialogos[0].nombre == esperado


def test_sin_medicion_no_se_abre_el_dialogo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    win = _ventana()

    def _nuevo() -> "_DialogoFalso":
        raise AssertionError("no debe abrirse diálogo sin medición")

    monkeypatch.setattr(
        modulo_vista.Gtk, "FileDialog", SimpleNamespace(new=_nuevo)
    )

    win.on_exportar_mediciones(None, None)


# --- R4: una corrida sin medición no deja la de la anterior ----------------


def test_tras_una_corrida_sin_medicion_el_item_vuelve_a_insensible(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """R4: la medición de la corrida anterior no sobrevive a una corrida que
    no midió (S10). La corrida real termina en fallo reportado —Hough no
    encuentra rectas— y deja el menú sin nada exportable.
    """
    win = _ventana()
    _medir(win)
    win._actualizar_export_sensible()
    assert _accion(win).get_enabled() is True

    # Doble del pipeline para que la corrida termine sin medición, a
    # determinismo: bordes con un solo punto y Hough de rectas sin candidatas.
    controlador = win.controller
    controlador.ruta_imagen = "/tmp/sin_medicion.bmp"
    controlador.current_image = np.zeros((12, 12))
    ceros = np.zeros((12, 12))
    bordes = np.zeros((12, 12))
    bordes[2, 3] = 1.0
    # T1: la conversión se simula en su nuevo punto de inyección.
    monkeypatch.setattr(main_controller, "matriz_a_pixbuf", lambda _matriz: None)
    controlador.kernelSeparable = SimpleNamespace(
        DerivGauss=lambda _img, _sigma: (ceros, ceros)
    )
    controlador.MagnitudGradiente = SimpleNamespace(
        MagFase=lambda _gx, _gy: (ceros, ceros)
    )
    controlador.NonMaxSup = SimpleNamespace(
        LinearInterpolation=lambda *_args: ceros,
        DobleThreshold=lambda *_args: (ceros, ceros),
    )
    controlador.Otsu = SimpleNamespace(
        umbralRosinYOtsu=lambda *_args, **_kwargs: (0.5, 0.6)
    )
    controlador.DoubleTh = SimpleNamespace(EdgeTrack_Hyst=lambda *_args: bordes)
    controlador.HoughLineas = SimpleNamespace(direcciones_candidatas=lambda *_args: [])
    win.mostrar_alerta = lambda *_args, **_kwargs: None

    controlador.establecer_geometria(1)  # Recta
    controlador._tarea_pesada_computacional()
    _drenar_idles()

    assert controlador.ultima_medicion is None
    assert controlador.ultima_procedencia is None
    assert controlador.nombre_sugerido_exportacion("csv") is None
    assert _accion(win).get_enabled() is False
