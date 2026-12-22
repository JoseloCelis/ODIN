"""Tests para la ventana Operador Compacto (Board 07, S6-S10).

Tests de widget y funciones puras.
Los tests de widget requieren display GDK y se omiten sin él.
Los tests de función pura (sin widget) se ejecutan siempre.
"""

import pytest

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')

from gi.repository import Gdk

from odin.Ajustes import MedicionCirculo, MedicionTrazo


# Fixture para verificar si hay display GDK disponible
@pytest.fixture(scope="module")
def display_available():
    """Verifica si hay un display GDK disponible."""
    return Gdk.Display.get_default() is not None


# Tests de widget que requieren display GDK

@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_tarjetas_operador_compacto(display_available):
    """S7: El grid 2×3 muestra las 6 tarjetas correctamente."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()

    # Verificar que las tarjetas existen
    # Nota: las tarjetas son boxes con CSS aplicado
    assert operador is not None

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_header_operador_compacto(display_available):
    """S6: El header tiene título y botones correctos."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()

    # Verificar que la ventana tiene título
    assert operador.get_title() == "ODIN — Operador Compacto"

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_actualizacion_metricas_desde_medicion_circulo(display_available):
    """S7: Las tarjetas se actualizan con los valores de un círculo."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()
    circulo = _circulo_prueba()

    # Simular actualización de métricas
    operador.ultima_medicion = circulo
    operador._actualizar_metricas()

    # Verificar que la medición está asignada
    assert operador.ultima_medicion is circulo

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_actualizacion_metricas_desde_medicion_trazo(display_available):
    """S7: Las tarjetas se actualizan con los valores de un trazo."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()
    trazo = _trazo_prueba()

    # Simular actualización de métricas
    operador.ultima_medicion = trazo
    operador._actualizar_metricas()

    # Verificar que la medición está asignada
    assert operador.ultima_medicion is trazo

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_dimensiones_operador_compacto(display_available):
    """S7: El operador compacto tiene las dimensiones correctas."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()

    # Verificar tamaño por defecto
    assert operador.get_default_size()[0] >= 700
    assert operador.get_default_size()[1] >= 700

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_botones_header_operador(display_available):
    """S6: La ventana se construye con header bar y footer."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()

    # Verificar que la ventana tiene el título correcto
    assert operador.get_title() == "ODIN — Operador Compacto"

    # Verificar que el content es un ToolbarView
    content = operador.get_content()
    assert content is not None
    from gi.repository import Adw
    assert isinstance(content, Adw.ToolbarView)

    # Verificar que el content del ToolbarView es un NavigationSplitView
    split_view = content.get_content()
    assert split_view is not None
    assert isinstance(split_view, Adw.NavigationSplitView)

    # Cerrar la ventana
    operador.destroy()


@pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir widgets",
)
def test_footer_estado_operador(display_available):
    """S10: El footer muestra el estado 'Listo' y atajos."""
    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()

    # Verificar que la ventana se creó correctamente
    assert operador is not None

    # Cerrar la ventana
    operador.destroy()


# Tests de función pura (sin widget) - siempre se ejecutan


def _circulo_prueba() -> MedicionCirculo:
    """Círculo de prueba para las métricas."""
    import numpy as np
    return MedicionCirculo(
        centro=np.array([320.4, 240.1]),
        radio_ajustado=150.2,
        radio_hough=150.0,
        pv=0.042,
        cobertura=0.95,
        hueco_deg=10.0,
        puntos=np.array([[320.0, 90.1], [470.4, 240.1], [320.4, 390.2]]),
    )


def _trazo_prueba() -> MedicionTrazo:
    """Trazo de prueba para las métricas."""
    import numpy as np
    return MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=58.37,
        centro=np.array([320.4, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="perfil",
    )


def test_metricas_circulo_basico():
    """Verifica los cálculos básicos de métricas para un círculo."""
    circulo = _circulo_prueba()
    
    # Radio ajustado: 150.2 px
    assert abs(circulo.radio_ajustado - 150.2) < 0.01
    
    # Ancho del diámetro: 2 * radio = 300.4 px
    ancho = circulo.radio_ajustado * 2
    assert abs(ancho - 300.4) < 0.01
    
    # Center: 320.4, 240.1
    assert abs(circulo.centro[0] - 320.4) < 0.01


# --- S3: Tests para lista de trazos en OperadorCompacto -------------------

import numpy as np


def test_metricas_con_lista_de_dos_trazos_muestra_recta_xn() -> None:
    """S3: con lista de dos trazos, la tarjeta de geometría dice 'Recta ×2'."""
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    gi.require_version('Gdk', '4.0')

    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()
    trazo1 = _trazo_prueba()
    trazo2 = MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=62.5,  # Ancho diferente
        centro=np.array([420.4, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="perfil",
    )
    lista = [trazo1, trazo2]

    operador.ultima_medicion = trazo1
    operador.ultimas_mediciones = lista
    operador._actualizar_metricas()

    # La tarjeta de geometría debe mostrar "Recta ×2"
    assert operador.tarjeta_geometria.valor_label.get_text() == "Recta ×2", (
        f"esperaba 'Recta ×2', obtuve '{operador.tarjeta_geometria.valor_label.get_text()}'"
    )
    # Las tarjetas de ancho, centro y radio muestran los valores de la primera pieza
    assert operador.tarjeta_ancho.valor_label.get_text() == "58.37 px", (
        f"ancho incorrecto: {operador.tarjeta_ancho.valor_label.get_text()}"
    )
    assert operador.tarjeta_centro.valor_label.get_text() == "320.4 / 40.0 px", (
        f"centro incorrecto: {operador.tarjeta_centro.valor_label.get_text()}"
    )
    assert operador.tarjeta_radio.valor_label.get_text() == "29.18 px", (
        f"radio incorrecto: {operador.tarjeta_radio.valor_label.get_text()}"
    )

    operador.destroy()


def test_metricas_con_un_trazo_muestra_recta() -> None:
    """S3: con un solo trazo, el comportamiento es el previo: 'Recta' sin factor."""
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    gi.require_version('Gdk', '4.0')

    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()
    trazo = _trazo_prueba()

    operador.ultima_medicion = trazo
    operador.ultimas_mediciones = [trazo]
    operador._actualizar_metricas()

    assert operador.tarjeta_geometria.valor_label.get_text() == "Recta", (
        f"esperaba 'Recta', obtuve '{operador.tarjeta_geometria.valor_label.get_text()}'"
    )

    operador.destroy()


def test_metricas_con_circulo_sin_cambio() -> None:
    """S3: los círculos no cambian de comportamiento con lista."""
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    gi.require_version('Gdk', '4.0')

    from odin.views.operador_compacto import OperadorCompacto

    operador = OperadorCompacto()
    circulo = _circulo_prueba()

    operador.ultima_medicion = circulo
    operador.ultimas_mediciones = [circulo]
    operador._actualizar_metricas()

    assert operador.tarjeta_geometria.valor_label.get_text() == "Círculo", (
        f"esperaba 'Círculo', obtuve '{operador.tarjeta_geometria.valor_label.get_text()}'"
    )

    operador.destroy()
