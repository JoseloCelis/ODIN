"""Vista: selector de geometría y resumen de la decisión (spec S4, T5).

Cubre el criterio 5 del bloque «T5 — criterios de diseño del selector»:
la vista expone el selector (círculo / recta / automático) y muestra la
geometría propuesta con su confianza y detalle, o ambos candidatos cuando el
clasificador falla cerrado.

También cubre el selector «Tipo de área»: arranque en imagen completa, cambio
de `modo_recorte` al elegir rectángulo o polígono, exclusión mutua de los
radios y el título mostrado en cada fila.

Requiere un display GDK; sin display los tests se omiten.
"""

import io

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
import pytest
from gi.repository import Gdk

from odin.Procesamiento import Geometria
from odin.bootstrap import StartupLogger, run_bootstrap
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


def test_el_selector_expone_circulo_recta_y_automatico() -> None:
    win = _ventana()
    filas = [
        win.fila_geometria_circulo,
        win.fila_geometria_recta,
        win.fila_geometria_automatico,
    ]

    titulos = [fila.get_title() for fila in filas]

    assert titulos == ["Círculo", "Recta", "Automático"]


def test_el_automatico_es_la_opcion_predeterminada() -> None:
    win = _ventana()

    assert win.chk_geometria_auto.get_active()
    assert win.controller.geometria_seleccionada is None


def test_seleccionar_circulo_fija_la_geometria() -> None:
    win = _ventana()

    win.chk_geometria_circulo.set_active(True)

    assert win.controller.geometria_seleccionada is Geometria.CIRCULO


def test_seleccionar_recta_fija_la_geometria() -> None:
    win = _ventana()

    win.chk_geometria_recta.set_active(True)

    assert win.controller.geometria_seleccionada is Geometria.RECTA


def test_seleccionar_automatico_vuelve_a_no_fijar_geometria() -> None:
    win = _ventana()
    win.chk_geometria_circulo.set_active(True)
    assert win.controller.geometria_seleccionada is Geometria.CIRCULO

    win.chk_geometria_auto.set_active(True)

    assert win.controller.geometria_seleccionada is None


def test_el_reset_al_abrir_archivo_vuelve_a_automatico() -> None:
    win = _ventana()
    win.chk_geometria_recta.set_active(True)
    assert win.controller.geometria_seleccionada is Geometria.RECTA

    win._reset_selecto_geometria()

    assert win.chk_geometria_auto.get_active()
    assert win.controller.geometria_seleccionada is None
    assert win.row_geometria.get_subtitle() == "Automático: se decide al procesar"


def test_mostrar_propuesta_actualiza_el_resumen() -> None:
    win = _ventana()

    win.controller._mostrar_geometria_propuesta(
        "autodetección: círculo; confianza 0.900"
    )

    assert win.row_geometria.get_subtitle() == (
        "autodetección: círculo; confianza 0.900"
    )


def test_mostrar_indeterminada_muestra_ambos_candidatos() -> None:
    win = _ventana()

    win.controller._mostrar_geometria_indeterminada(
        "sin decisión automática; candidatos: círculo y recta; confianza 0.200"
    )

    subtitulo = win.row_geometria.get_subtitle() or ""
    assert "círculo" in subtitulo.lower()
    assert "recta" in subtitulo.lower()
    assert "0.200" in subtitulo


# --- Selector «Tipo de área»: radios siempre visibles ---------------------


def test_el_selector_de_area_arranca_en_imagen_completa() -> None:
    win = _ventana()

    assert win.modo_recorte == 0
    assert win.chk_recorte_completa.get_active()


def test_elegir_rectangulo_cambia_modo_recorte() -> None:
    win = _ventana()

    win.chk_recorte_rectangulo.set_active(True)

    assert win.modo_recorte == 1


def test_elegir_poligono_cambia_modo_recorte() -> None:
    win = _ventana()

    win.chk_recorte_poligono.set_active(True)

    assert win.modo_recorte == 2


def test_los_radios_de_area_son_mutuamente_excluyentes() -> None:
    win = _ventana()

    win.chk_recorte_poligono.set_active(True)
    assert not win.chk_recorte_completa.get_active()
    assert not win.chk_recorte_rectangulo.get_active()

    win.chk_recorte_rectangulo.set_active(True)
    assert not win.chk_recorte_poligono.get_active()
    assert win.modo_recorte == 1


def test_cada_fila_de_area_muestra_el_titulo_de_su_modo() -> None:
    win = _ventana()

    assert win.fila_recorte_completa.get_title() == "Imagen Completa"
    assert win.fila_recorte_rectangulo.get_title() == "Rectángulo"
    assert win.fila_recorte_poligono.get_title() == "Por Puntos (Polígono)"

    # El radio prefijado en la fila es el que fija el modo al activarse.
    assert (
        win.fila_recorte_rectangulo.get_activatable_widget()
        is win.chk_recorte_rectangulo
    )
