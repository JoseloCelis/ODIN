"""Propiedades de circulo_mc y circulo_robusto (spec circulo-robusto, S1-S5)."""

import numpy as np
import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402

from odin.Ajustes import circulo_mc  # noqa: E402


def anillo(
    xc: float,
    yc: float,
    radio: float,
    n: int,
    sigma: float,
    semilla: int,
) -> np.ndarray:
    generador = np.random.default_rng(semilla)
    angulos = generador.uniform(0.0, 2 * np.pi, n)
    radios = radio + generador.normal(0.0, sigma, n)
    return np.column_stack(
        (xc + radios * np.cos(angulos), yc + radios * np.sin(angulos))
    )


@settings(max_examples=40, deadline=None)
@given(
    cx=st.floats(min_value=-50.0, max_value=50.0, allow_nan=False, allow_infinity=False),
    cy=st.floats(min_value=-50.0, max_value=50.0, allow_nan=False, allow_infinity=False),
    r=st.floats(min_value=5.0, max_value=50.0, allow_nan=False, allow_infinity=False),
    n=st.integers(min_value=20, max_value=60),
    semilla=st.integers(min_value=0, max_value=2**31 - 1),
)
def test_prop_invariancia_traslacion(cx, cy, r, n, semilla):
    puntos = anillo(cx, cy, r, n, 0.3, semilla)
    x0, y0, r0 = circulo_mc(puntos)
    x1, y1, r1 = circulo_mc(puntos + 1000.0)

    assert abs(r1 - r0) <= 1e-6
    assert abs((x1 - 1000.0) - x0) <= 1e-6
    assert abs((y1 - 1000.0) - y0) <= 1e-6


@settings(max_examples=40, deadline=None)
@given(
    r=st.floats(min_value=5.0, max_value=50.0, allow_nan=False, allow_infinity=False),
    angulo=st.floats(min_value=-3.14, max_value=3.14, allow_nan=False, allow_infinity=False),
    semilla=st.integers(min_value=0, max_value=2**31 - 1),
)
def test_prop_invariancia_rotacion(r, angulo, semilla):
    puntos = anillo(0.0, 0.0, r, 120, 0.3, semilla)
    x0, y0, r0 = circulo_mc(puntos)

    coseno, seno = np.cos(angulo), np.sin(angulo)
    rotacion = np.array([[coseno, -seno], [seno, coseno]])
    x1, y1, r1 = circulo_mc(puntos @ rotacion.T)

    # El radio es invariante; el centro rota con la nube.
    assert abs(r1 - r0) <= 1e-6
    assert abs(np.hypot(x1, y1) - np.hypot(x0, y0)) <= 1e-6


@settings(max_examples=40, deadline=None)
@given(
    r=st.floats(min_value=5.0, max_value=50.0, allow_nan=False, allow_infinity=False),
    semilla=st.integers(min_value=0, max_value=2**31 - 1),
)
def test_prop_invariancia_reflexion(r, semilla):
    puntos = anillo(10.0, -5.0, r, 120, 0.3, semilla)
    x0, y0, r0 = circulo_mc(puntos)
    x1, y1, r1 = circulo_mc(puntos * np.array([-1.0, 1.0]))

    assert abs(r1 - r0) <= 1e-6
    assert abs(x1 + x0) <= 1e-6
    assert abs(y1 - y0) <= 1e-6


@settings(max_examples=30, deadline=None)
@given(semilla=st.integers(min_value=0, max_value=2**31 - 1))
def test_prop_no_nan(semilla):
    puntos = anillo(3.0, -2.0, 20.0, 80, 1.0, semilla)
    x, y, r = circulo_mc(puntos)

    assert np.all(np.isfinite([x, y, r]))
    assert r > 0.0

