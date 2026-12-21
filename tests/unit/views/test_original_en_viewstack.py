"""La pestaña «Original» ES el visor interactivo (decisión del usuario, 2026-12-19).

El visor deja de vivir arriba del `Adw.ViewStack`: pasa a ser el contenido de
la pestaña «Original», así la imagen cargada se ve una sola vez y el ROI de
recorte se edita ahí mismo. Garantías:

- la página «original» aloja al `image_container` (el visor interactivo);
- «inicial» ya no se publica sobre esa página: el visor muestra siempre la
  imagen cargada, no la del pipeline;
- el visor expone `dimensiones_widget()` con el último tamaño conocido, para
  que el recorte siga siendo correcto aunque la pestaña esté oculta.

Requiere display GDK; sin él los tests se omiten (patrón de
`tests/unit/views/test_aviso_sin_medicion.py`).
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


def _ventana() -> OdinMainWindow:
    return OdinMainWindow(
        application=None,
        bootstrap_result=run_bootstrap("odin"),
        logger=StartupLogger(io.StringIO()),
    )


def _cadena_de_padres(widget) -> list:
    cadena = []
    padre = widget.get_parent()
    while padre is not None:
        cadena.append(padre)
        padre = padre.get_parent()
    return cadena


def test_la_pestaña_original_aloja_al_visor_interactivo() -> None:
    """«Original» apunta al visor: la imagen cargada vive en la pestaña."""
    ventana = _ventana()

    assert ventana.vistas_procesadas["original"] is ventana.image_container
    assert ventana.resultados_stack in _cadena_de_padres(ventana.image_container)


def test_inicial_no_se_publica_sobre_la_pestaña_original() -> None:
    """El pipeline no pisa la página del visor con su «inicial».

    El visor muestra siempre la imagen cargada (`cargar_imagen` al abrir el
    archivo); publicar «inicial» encima la reemplazaría por la recortada.
    """
    assert "inicial" not in OdinMainWindow._PESTAÑA_POR_RESULTADO


def test_el_visor_expone_su_dimension_con_copia_de_seguridad() -> None:
    """`dimensiones_widget()` es la versión pública del tamaño con respaldo."""
    visor = VisualizadorInteractivo()

    assert visor.dimensiones_widget() == visor._dimensiones_widget()
    ancho, alto = visor.dimensiones_widget()
    assert ancho >= 0 and alto >= 0


# --- T6/S6: el modo de recorte del visor sigue al radio del selector -------


def test_radio_imagen_completa_por_defecto_deja_el_visor_sin_recorte() -> None:
    ventana = _ventana()
    visor = ventana.image_container
    assert isinstance(visor, VisualizadorInteractivo)
    assert not visor.recorte_activo
    assert not visor._recorte_activo
    assert ventana.chk_recorte_completa.get_active()
    assert not ventana.chk_recorte_rectangulo.get_active()


def test_activar_rectangulo_activa_el_recorte_del_visor() -> None:
    ventana = _ventana()
    ventana.chk_recorte_rectangulo.set_active(True)
    assert ventana.chk_recorte_rectangulo.get_active()
    assert ventana.image_container.recorte_activo is True
    assert ventana.image_container._recorte_activo is True


def test_llamar_al_crear_roi_activa_el_radio_rectangulo() -> None:
    ventana = _ventana()
    assert not ventana.chk_recorte_rectangulo.get_active()
    ventana.image_container.al_crear_roi()
    assert ventana.chk_recorte_rectangulo.get_active()
    assert ventana.image_container.recorte_activo is True


# --- T8/S8 y T9/S9: layout y tamaño por defecto --------------------------


def test_split_view_expande_y_tamaño_por_defecto() -> None:
    ventana = _ventana()
    # `Adw.NavigationSplitView.get_vexpand()` devuelve un bool; el
    # contrato de expansión es True en ambos sentidos.
    expandido = ventana.split_view.get_vexpand()
    assert expandido in (True, (True, True))
    assert ventana.get_default_size() == (1680, 1050)
