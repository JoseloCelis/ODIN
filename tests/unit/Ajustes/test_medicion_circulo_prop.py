"""Propiedades de `MedicionCirculo` (Fase 3, T1).

Los casos de ejemplo prueban los caminos que se me ocurrieron; estas
propiedades cubren el resto del espacio de entradas: cualquier combinación de
valores produce o un objeto con todos sus invariantes o un `ValueError`, nunca
un objeto a medio validar ni una excepción distinta.
"""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from odin.Ajustes import MedicionCirculo

COORDENADA = st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False)
RADIO = st.floats(min_value=1e-6, max_value=1e6, allow_nan=False, allow_infinity=False)
PROPORCION = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
HUECO = st.floats(min_value=0.0, max_value=360.0, allow_nan=False, allow_infinity=False)
NO_NEGATIVO = st.floats(min_value=0.0, max_value=1e6, allow_nan=False, allow_infinity=False)

PUNTOS = st.lists(
    st.tuples(COORDENADA, COORDENADA), min_size=3, max_size=40
).map(lambda pares: np.array(pares, dtype=float))

CENTRO = st.tuples(COORDENADA, COORDENADA).map(lambda par: np.array(par, dtype=float))


@given(centro=CENTRO, radio_ajustado=RADIO, radio_hough=RADIO, pv=NO_NEGATIVO,
       cobertura=PROPORCION, hueco_deg=HUECO, puntos=PUNTOS)
@settings(max_examples=100)
def test_cualquier_medicion_valida_se_construye_y_respeta_sus_invariantes(
    centro, radio_ajustado, radio_hough, pv, cobertura, hueco_deg, puntos
):
    m = MedicionCirculo(
        centro=centro,
        radio_ajustado=radio_ajustado,
        radio_hough=radio_hough,
        pv=pv,
        cobertura=cobertura,
        hueco_deg=hueco_deg,
        puntos=puntos,
    )

    assert m.radio_ajustado > 0.0
    assert m.radio_hough > 0.0
    assert m.pv >= 0.0
    assert 0.0 <= m.cobertura <= 1.0
    assert 0.0 <= m.hueco_deg <= 360.0
    assert m.puntos.shape == puntos.shape
    assert np.array_equal(m.centro, centro)
    assert m.discrepancia_radios == abs(radio_ajustado - radio_hough)


@given(centro=CENTRO, puntos=PUNTOS)
@settings(max_examples=50)
def test_mutar_los_arreglos_de_origen_nunca_cambia_la_medicion(centro, puntos):
    m = MedicionCirculo(
        centro=centro,
        radio_ajustado=1.0,
        radio_hough=1.0,
        pv=0.0,
        cobertura=1.0,
        hueco_deg=0.0,
        puntos=puntos,
    )
    esperado_centro = m.centro.copy()
    esperado_puntos = m.puntos.copy()

    centro[:] = 0.0
    puntos[:] = 0.0

    assert np.array_equal(m.centro, esperado_centro)
    assert np.array_equal(m.puntos, esperado_puntos)


@given(
    radio_ajustado=st.floats(allow_nan=True, allow_infinity=True, width=64),
    radio_hough=st.floats(allow_nan=True, allow_infinity=True, width=64),
    pv=st.floats(allow_nan=True, allow_infinity=True, width=64),
    cobertura=st.floats(allow_nan=True, allow_infinity=True, width=64),
    hueco_deg=st.floats(allow_nan=True, allow_infinity=True, width=64),
)
@settings(max_examples=200)
def test_los_escalares_invalidos_solo_producen_valueerror_o_un_objeto_valido(
    radio_ajustado, radio_hough, pv, cobertura, hueco_deg
):
    try:
        m = MedicionCirculo(
            centro=np.array([0.0, 0.0]),
            radio_ajustado=radio_ajustado,
            radio_hough=radio_hough,
            pv=pv,
            cobertura=cobertura,
            hueco_deg=hueco_deg,
            puntos=np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]]),
        )
    except ValueError:
        return

    assert np.isfinite(m.radio_ajustado) and m.radio_ajustado > 0.0
    assert np.isfinite(m.radio_hough) and m.radio_hough > 0.0
    assert np.isfinite(m.pv) and m.pv >= 0.0
    assert 0.0 <= m.cobertura <= 1.0
    assert 0.0 <= m.hueco_deg <= 360.0


@pytest.mark.parametrize("cantidad", [0, 1, 2])
def test_cualquier_cantidad_menor_a_tres_es_rechazada(cantidad):
    with pytest.raises(ValueError, match="al menos 3"):
        MedicionCirculo(
            centro=np.array([0.0, 0.0]),
            radio_ajustado=1.0,
            radio_hough=1.0,
            pv=0.0,
            cobertura=1.0,
            hueco_deg=0.0,
            puntos=np.zeros((cantidad, 2)),
        )
