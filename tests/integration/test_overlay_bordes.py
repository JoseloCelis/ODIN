"""Cableado del overlay de geometría en la ventana principal (issue #215).

Cubre el camino de la vista: la capa montada sobre el `Gtk.Picture` de la
pestaña «bordes», su limpieza al re-procesar (`mostrar_resultados`), la
publicación de la medición despachada por `GLib.idle_add` desde
`_guardar_medicion` (S3) y el tamaño real de la capa una vez asignada.

Requiere un display GDK; sin él los tests se omiten (mismo patrón que
`tests/integration/test_visor_real_instalado.py`).
"""

import io
import time

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')

import numpy as np
import pytest
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

from odin.Ajustes import MedicionTrazo
from odin.bootstrap import StartupLogger, run_bootstrap
from odin.controllers.plan_geometria import PlanGeometria
from odin.Procesamiento import Geometria
from odin.views.main_window import OdinMainWindow
from odin.views.overlay_medicion import CapaMedicion

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la ventana",
)


def _ventana() -> OdinMainWindow:
    return OdinMainWindow(
        application=None,
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(io.StringIO()),
    )


def _trazo() -> MedicionTrazo:
    """Trazo horizontal de 40 px entre x=50 y x=150, en imagen 200×100."""
    return MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=40.0,
        centro=np.array([0.0, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="perfil",
    )


def _pixbuf(ancho: int, alto: int) -> GdkPixbuf.Pixbuf:
    return GdkPixbuf.Pixbuf.new(
        GdkPixbuf.Colorspace.RGB, False, 8, ancho, alto
    )


def _drenar_idles() -> None:
    """Ejecuta los callbacks pendientes de `GLib.idle_add` sin bucle."""
    contexto = GLib.MainContext.default()
    while contexto.iteration(False):
        pass


# --- S2: la capa vive sobre el ráster de la pestaña «bordes» -----------------


def test_la_capa_se_monta_sobre_el_picture_de_la_pestaña_bordes() -> None:
    win = _ventana()

    capa = win.capa_mediciones
    assert isinstance(capa, CapaMedicion)

    marco = capa.get_parent()
    assert isinstance(marco, Gtk.Overlay), "la capa debe ir en un overlay"
    assert marco.get_child() is win.vistas_procesadas["bordes"], (
        "el overlay debe cubrir el Gtk.Picture de la pestaña «bordes»"
    )
    assert win.resultados_stack.get_page(marco.get_parent()) is not None, (
        "el marco de la capa no pertenece a ninguna página del stack"
    )


# --- S6: la capa se limpia con las vistas al re-procesar ----------------------


def test_mostrar_resultados_publica_la_imagen_y_limpia_la_capa() -> None:
    win = _ventana()
    # Geometría vieja publicada por la corrida anterior.
    win.capa_mediciones.actualizar(_trazo())

    win.mostrar_resultados({"bordes": _pixbuf(200, 100)})

    assert win.capa_mediciones.medicion is None, (
        "al re-procesar la capa debe limpiarse junto con las vistas (S6)"
    )
    assert win.capa_mediciones.tam_imagen == (200, 100)
    # Preserva el comportamiento previo: el ráster sigue llegando a la vista.
    assert win.vistas_procesadas["bordes"].get_paintable() is not None


def test_mostrar_resultados_conserva_la_medicion_si_ya_esta_guardada() -> None:
    """Si la medición de la corrida ya se guardó, el despacho posterior la dibuja.

    `mostrar_resultados` no asume que no hay medición: lee el estado del
    controlador, así un reordenamiento de idles no borra geometría vigente.
    """
    win = _ventana()
    win.controller.ultima_medicion = _trazo()

    win.mostrar_resultados({"bordes": _pixbuf(200, 100)})

    assert win.capa_mediciones.medicion is win.controller.ultima_medicion


# --- S3: la medición se publica en el hilo principal, por idle_add -----------


def test_guardar_medicion_despacha_la_capa_por_idle() -> None:
    """`_guardar_medicion` corre en el hilo de fondo: la capa se toca por idle."""
    win = _ventana()
    win.capa_mediciones.definir_imagen(200, 100)
    trazo = _trazo()
    plan = PlanGeometria(
        geometria=Geometria.RECTA,
        etapas=(10, 11),
        origen="operador",
        candidatos=(Geometria.RECTA,),
        confianza=None,
        detalle="prueba",
    )
    win.controller.ruta_imagen = "img150.bmp"

    win.controller._guardar_medicion(trazo, plan)

    assert win.capa_mediciones.medicion is None, (
        "la capa no debe tocarse en el mismo paso: el despacho es por idle_add"
    )

    _drenar_idles()

    # S3: ahora puede ser una lista con un solo elemento
    assert win.capa_mediciones.medicion == [trazo] or win.capa_mediciones.medicion is trazo, (
        "tras drenar los idles la capa debe mostrar la medición guardada"
    )


def test_olvidar_la_medicion_limpia_la_capa() -> None:
    """Al cambiar de imagen la medición se olvida y la capa se limpia (S4)."""
    win = _ventana()
    win.capa_mediciones.actualizar(_trazo())
    win.controller.ultima_medicion = _trazo()

    # Misma secuencia que `on_file_opened_callback` al abrir otro archivo:
    # el controlador olvida la medición y despacha a la ventana.
    win.controller._olvidar_medicion()
    win._actualizar_export_sensible()

    assert win.capa_mediciones.medicion is None


# --- S9: la capa ocupa el mismo rectángulo que el ráster ---------------------


def test_la_capa_se_asigna_al_mismo_tamano_que_el_picture() -> None:
    """Sin tamaño la capa no pinta: el overlay debe darle el del ráster.

    `Adw.ViewStack` sólo asigna tamaño a la página visible, así que el test
    selecciona «bordes» antes de medir (en la app lo hace el operador al
    cambiar de pestaña).
    """
    win = _ventana()
    picture = win.vistas_procesadas["bordes"]
    capa = win.capa_mediciones
    # Con ráster publicado el `Gtk.Picture` tiene tamaño natural; sin él mide 0.
    win.mostrar_resultados({"bordes": _pixbuf(200, 100)})
    win.resultados_stack.set_visible_child_name("bordes")

    win.present()
    try:
        contexto = GLib.MainContext.default()
        limite = time.monotonic() + 3.0
        while time.monotonic() < limite:
            contexto.iteration(False)
            if capa.get_width() > 0 and capa.get_height() > 0:
                break
            time.sleep(0.01)

        assert capa.get_width() > 0 and capa.get_height() > 0, (
            "la capa nunca recibió tamaño asignado"
        )
        assert (capa.get_width(), capa.get_height()) == (
            picture.get_width(),
            picture.get_height(),
        ), (
            f"la capa {capa.get_width()}×{capa.get_height()} no coincide con el "
            f"ráster {picture.get_width()}×{picture.get_height()}"
        )
    finally:
        win.close()
        _drenar_idles()
