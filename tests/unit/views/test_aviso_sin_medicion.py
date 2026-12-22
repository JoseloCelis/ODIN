"""Aviso de corrida sin medición en la caja de estado (issue #231).

El aviso ya no es un `Adw.Banner`: vive en la caja de estado de la ventana
(board 02, 158 px), sólo texto en color de aviso y sin botón. Requiere
display GDK; sin él los tests se omiten (mismo patrón que
`tests/unit/views/test_operador_compacto.py`).
"""

import io

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')

import pytest
from gi.repository import Adw, Gdk, GLib

from odin.Ajustes import MedicionTrazo
from odin.bootstrap import StartupLogger, run_bootstrap
from odin.controllers.plan_geometria import PlanGeometria
from odin.Procesamiento import Geometria
from odin.views.main_window import OdinMainWindow

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la ventana",
)

MOTIVO_PRUEBA = "sin decisión automática; candidatos: círculo y recta"


def _ventana() -> OdinMainWindow:
    return OdinMainWindow(
        application=None,
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(io.StringIO()),
    )


def _drenar_idles() -> None:
    """Ejecuta los callbacks pendientes de `GLib.idle_add` sin bucle."""
    contexto = GLib.MainContext.default()
    while contexto.iteration(False):
        pass


def _cadena_de_padres(widget) -> list:
    cadena = []
    padre = widget.get_parent()
    while padre is not None:
        cadena.append(padre)
        padre = padre.get_parent()
    return cadena


def _descendientes(widget) -> list:
    hijos = []
    hijo = widget.get_first_child()
    while hijo is not None:
        hijos.append(hijo)
        hijos.extend(_descendientes(hijo))
        hijo = hijo.get_next_sibling()
    return hijos


def _trazo() -> MedicionTrazo:
    """Trazo horizontal de 40 px entre x=50 y x=150, en imagen 200×100."""
    import numpy as np

    return MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=40.0,
        centro=np.array([0.0, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="rectas",
    )


def _plan_recta() -> PlanGeometria:
    return PlanGeometria(
        geometria=Geometria.RECTA,
        etapas=(10, 11),
        origen="operador",
        candidatos=(Geometria.RECTA,),
        confianza=None,
        detalle="prueba",
    )


# --- S5: el aviso es texto de la caja de estado, no un banner ---------------


def test_el_aviso_arranca_oculto_dentro_de_la_caja_de_estado() -> None:
    win = _ventana()
    aviso = win.lbl_aviso

    assert aviso.get_visible() is False, "el aviso no debe verse al construir"
    assert win.box_estado in _cadena_de_padres(aviso), (
        "el aviso vive en la caja de estado (board 02)"
    )
    assert not any(
        isinstance(w, Adw.Banner) for w in _descendientes(win)
    ), "el aviso ya no usa Adw.Banner (#231)"


def test_mostrar_aviso_sin_medicion_hace_visible_el_texto_con_el_motivo() -> None:
    win = _ventana()

    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)
    assert win.lbl_aviso.get_visible() is True

    texto = win.lbl_aviso.get_text() or ""
    assert MOTIVO_PRUEBA in texto, "el aviso debe mostrar el motivo de la corrida"
    assert "sin medición" in texto, "el título debe explicar que no midió"

    # Idempotente: repetir la llamada no oculta ni reinicia el aviso.
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)
    assert win.lbl_aviso.get_visible() is True


def test_ocultar_aviso_sin_medicion_lo_oculta_y_es_idempotente() -> None:
    win = _ventana()
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)

    win.ocultar_aviso_sin_medicion()
    assert win.lbl_aviso.get_visible() is False

    win.ocultar_aviso_sin_medicion()
    assert win.lbl_aviso.get_visible() is False


def test_una_corrida_que_sigue_midiendo_oculta_el_aviso() -> None:
    """S1: tras guardar una medición el aviso de corrida sin medir no aplica."""
    win = _ventana()
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)

    win.controller.ruta_imagen = "30u_1.bmp"
    win.controller._guardar_medicion(_trazo(), _plan_recta())
    _drenar_idles()

    assert win.lbl_aviso.get_visible() is False


def test_el_aviso_no_tiene_boton_ni_accion() -> None:
    """S5 (decisión del usuario): sólo texto, sin botón."""
    win = _ventana()
    assert not hasattr(win, "_ir_a_selector_geometria")
    assert not hasattr(win, "aviso_sin_medicion")
