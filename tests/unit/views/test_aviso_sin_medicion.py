"""Aviso no modal de corrida sin medición (issue #223, specs S1 y S2).

El `Adw.Banner` vive en el cuerpo de la ventana, por encima del
`Adw.ViewStack`, así que es visible desde cualquier pestaña sin usar un
diálogo modal. Requiere display GDK; sin él los tests se omiten (mismo
patrón que `tests/unit/views/test_operador_compacto.py`).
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


# --- S1/S2: el banner existe, arranca oculto y queda por encima del stack ---


def test_el_aviso_arranca_oculto_y_por_encima_del_view_stack() -> None:
    win = _ventana()
    aviso = win.aviso_sin_medicion

    assert isinstance(aviso, Adw.Banner)
    assert aviso.get_revealed() is False, "el aviso no debe verse al construir"

    padre = aviso.get_parent()
    assert padre is not None
    assert padre.get_first_child() is aviso, "el aviso va primero en el cuerpo"
    assert any(
        p == padre for p in _cadena_de_padres(win.resultados_stack)
    ), "el aviso debe estar por encima del Adw.ViewStack, visible en cualquier pestaña"


def test_mostrar_aviso_sin_medicion_hace_visible_el_texto_con_el_motivo() -> None:
    win = _ventana()

    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)
    assert win.aviso_sin_medicion.get_revealed() is True

    titulo = win.aviso_sin_medicion.get_title() or ""
    assert MOTIVO_PRUEBA in titulo, "el aviso debe mostrar el motivo de la corrida"
    assert "sin medición" in titulo, "el título debe explicar que no midió"

    # Idempotente: repetir la llamada no oculta ni reinicia el aviso.
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)
    assert win.aviso_sin_medicion.get_revealed() is True


def test_ocultar_aviso_sin_medicion_lo_oculta_y_es_idempotente() -> None:
    win = _ventana()
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)

    win.ocultar_aviso_sin_medicion()
    assert win.aviso_sin_medicion.get_revealed() is False

    win.ocultar_aviso_sin_medicion()
    assert win.aviso_sin_medicion.get_revealed() is False


def test_una_corrida_que_sigue_midiendo_oculta_el_aviso() -> None:
    """S1: tras guardar una medición el aviso de corrida sin medir no aplica."""
    win = _ventana()
    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)

    win.controller.ruta_imagen = "30u_1.bmp"
    win.controller._guardar_medicion(_trazo(), _plan_recta())
    _drenar_idles()

    assert win.aviso_sin_medicion.get_revealed() is False


# --- S1: la acción del banner lleva al selector «Geometría» ------------------


def test_el_boton_del_aviso_lleva_al_selector_de_geometria() -> None:
    win = _ventana()
    win.present()
    _drenar_idles()

    assert "Geometría" in (win.aviso_sin_medicion.get_button_label() or "")

    # El foco arranca en otra fila para que la acción lo tenga que mover.
    win.btn_procesar.grab_focus()
    _drenar_idles()
    assert win.row_geometria.is_focus() is False

    win.mostrar_aviso_sin_medicion(MOTIVO_PRUEBA)
    win.aviso_sin_medicion.emit("button-clicked")
    _drenar_idles()

    assert win.row_geometria.is_focus() is True, (
        "la acción del banner debe enfocar el selector «Geometría»"
    )

    win.close()
    _drenar_idles()
