"""Etapa Ajustes — circulo_mc y circulo_robusto (spec circulo-robusto, S1-S5)."""

import numpy as np
import pytest
from odin.Ajustes import circulo_mc


def anillo(
    xc: float,
    yc: float,
    radio: float,
    n: int,
    sigma: float,
    hueco_grados: float = 0.0,
    semilla: int = 0,
) -> np.ndarray:
    """Puntos de un anillo con ruido radial gaussiano y hueco angular opcional."""
    generador = np.random.default_rng(semilla)
    angulos = generador.uniform(0.0, 2 * np.pi - np.deg2rad(hueco_grados), n)
    radios = radio + generador.normal(0.0, sigma, n)
    return np.column_stack(
        (xc + radios * np.cos(angulos), yc + radios * np.sin(angulos))
    )



# --- S1: circulo_mc llega al óptimo geométrico -----------------------------


def test_circulo_mc_optimo_geometrico():
    """En el óptimo, el gradiente de la suma de cuadrados residuales se anula.

    Es la propiedad que define al ajuste geométrico y la que Kåsa no cumple:
    medido, `‖Jᵀd‖/N` vale `1.9e-14` con Gauss-Newton y `5.1e-03` con Kåsa.
    """
    puntos = anillo(400.0, 300.0, 120.0, 800, 1.0, hueco_grados=200, semilla=3)
    x, y, r = circulo_mc(puntos)

    dx = puntos[:, 0] - x
    dy = puntos[:, 1] - y
    d = np.hypot(dx, dy) - r
    jacobiano = np.column_stack((-dx / r, -dy / r, -np.ones(len(puntos))))

    assert np.linalg.norm(jacobiano.T @ d) / len(puntos) <= 1e-10


def test_circulo_mc_circulo_exacto():
    puntos = anillo(100.0, 80.0, 50.0, 200, 0.0, semilla=1)
    x, y, r = circulo_mc(puntos)

    assert abs(r - 50.0) <= 1e-9
    assert abs(x - 100.0) <= 1e-9
    assert abs(y - 80.0) <= 1e-9


def test_circulo_mc_invariancia_origen():
    """El centrado de la nube hace que el resultado no dependa del origen."""
    puntos = anillo(100.0, 80.0, 50.0, 300, 0.5, semilla=2)
    x0, y0, r0 = circulo_mc(puntos)
    x1, y1, r1 = circulo_mc(puntos + 1e6)

    assert abs(r1 - r0) <= 1e-9
    assert abs((x1 - 1e6) - x0) <= 1e-9
    assert abs((y1 - 1e6) - y0) <= 1e-9


def test_circulo_mc_tipo():
    with pytest.raises(TypeError):
        circulo_mc([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])


def test_circulo_mc_forma():
    with pytest.raises(ValueError):
        circulo_mc(np.zeros((3, 3)))


def test_circulo_mc_n_menor_3():
    with pytest.raises(ValueError):
        circulo_mc(np.array([[0.0, 0.0], [1.0, 1.0]]))


def test_circulo_mc_colineales():
    with pytest.raises(ValueError):
        circulo_mc(np.column_stack((np.arange(10.0), np.arange(10.0))))


def test_circulo_mc_sin_nan():
    puntos = anillo(10.0, 10.0, 5.0, 60, 1.0, hueco_grados=260, semilla=4)
    x, y, r = circulo_mc(puntos)

    assert np.all(np.isfinite([x, y, r]))
    assert r > 0.0
