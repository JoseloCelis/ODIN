"""Etapa Ajustes — circulo_mc y circulo_robusto (spec circulo-robusto, S1-S5)."""

import numpy as np
import pytest

from odin.Ajustes import circulo_mc, circulo_robusto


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


def con_outliers(
    anillo_limpio: np.ndarray,
    xc: float,
    yc: float,
    radio: float,
    fraccion: float,
    semilla: int = 0,
) -> np.ndarray:
    """Anillo limpio más una fracción de puntos dentro del disco, lejos del borde."""
    generador = np.random.default_rng(semilla)
    k = int(fraccion * len(anillo_limpio))
    angulos = generador.uniform(0.0, 2 * np.pi, k)
    radios = radio * generador.uniform(0.5, 0.85, k)
    outliers = np.column_stack(
        (xc + radios * np.cos(angulos), yc + radios * np.sin(angulos))
    )
    conjunto = np.vstack((anillo_limpio, outliers))
    generador.shuffle(conjunto)
    return conjunto


def residuos_firmados(puntos: np.ndarray, x: float, y: float, r: float) -> np.ndarray:
    return np.hypot(puntos[:, 0] - x, puntos[:, 1] - y) - r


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


# --- S3/S4: circulo_robusto poda por banda relativa ------------------------


def test_circulo_robusto_recupera_el_circulo_con_outliers():
    xc, yc, radio = 250.0, 200.0, 150.0
    limpio = anillo(xc, yc, radio, 3000, 0.5, semilla=5)
    totales = con_outliers(limpio, xc, yc, radio, 0.2, semilla=6)

    x, y, r, aceptados, pv = circulo_robusto(limpio, totales)

    assert abs(r - radio) <= 5e-2
    assert aceptados.shape[0] >= 0.80 * len(totales)
    assert np.isfinite(pv)
    assert pv > 0.0


def test_circulo_robusto_escala():
    """Mismos puntos ×1000: una constante en píxeles rompería esta prueba."""
    xc, yc, radio = 250.0, 200.0, 150.0
    limpio = anillo(xc, yc, radio, 2000, 0.5, semilla=7)
    totales = con_outliers(limpio, xc, yc, radio, 0.2, semilla=8)

    _, _, r0, aceptados0, _ = circulo_robusto(limpio, totales)
    _, _, r1, aceptados1, _ = circulo_robusto(limpio * 1000.0, totales * 1000.0)

    assert abs(r1 / 1000.0 - r0) <= 1e-6
    fraccion0 = aceptados0.shape[0] / len(totales)
    fraccion1 = aceptados1.shape[0] / len(totales)
    assert abs(fraccion1 - fraccion0) <= 0.02


def test_circulo_robusto_datos_exactos_no_descarta_puntos():
    """Con ruido cero el MAD vale 0: sin piso en ULPs la banda rechazaba 168/500."""
    limpio = anillo(250.0, 200.0, 150.0, 500, 0.0, semilla=9)

    _, _, r, aceptados, pv = circulo_robusto(limpio, limpio)

    assert aceptados.shape[0] == len(limpio)
    assert abs(r - 150.0) <= 1e-9
    assert pv <= 1e-9


def test_circulo_robusto_banda_inicial_no_recorta_la_cola():
    """Con datos casi exactos, `q90` vale ~1.64σ y recorta la cola antes del piso.

    Medido: sin el piso en la banda inicial se pierden 50 de 500 puntos (450, en
    todas las semillas); con el piso se retienen 468-485.
    """
    limpio = anillo(250.0, 200.0, 150.0, 500, 1e-3, semilla=17)

    _, _, r, aceptados, _ = circulo_robusto(limpio, limpio)

    assert aceptados.shape[0] >= 465
    assert abs(r - 150.0) <= 1e-4


def test_circulo_robusto_banda_relativa_al_ruido():
    """La banda sigue al ruido: σ=0.5 y σ=4 retienen la misma fracción.

    Con una banda en píxeles absolutos la fracción retenida cambiaría con σ.
    """
    xc, yc, radio = 250.0, 200.0, 150.0
    limpio_poco = anillo(xc, yc, radio, 1500, 0.5, semilla=10)
    totales_poco = con_outliers(limpio_poco, xc, yc, radio, 0.2, semilla=11)
    limpio_mucho = anillo(xc, yc, radio, 1500, 4.0, semilla=10)
    totales_mucho = con_outliers(limpio_mucho, xc, yc, radio, 0.2, semilla=11)

    _, _, _, aceptados_poco, _ = circulo_robusto(limpio_poco, totales_poco)
    _, _, _, aceptados_mucho, _ = circulo_robusto(limpio_mucho, totales_mucho)

    fraccion_poco = aceptados_poco.shape[0] / len(totales_poco)
    fraccion_mucho = aceptados_mucho.shape[0] / len(totales_mucho)
    assert abs(fraccion_mucho - fraccion_poco) <= 0.05


def test_circulo_robusto_semilla_contaminada():
    """Aunque el subconjunto inicial traiga 20 % de outliers, la poda lo corrige."""
    xc, yc, radio = 250.0, 200.0, 150.0
    limpio = anillo(xc, yc, radio, 2000, 1.0, semilla=12)
    contaminado = con_outliers(limpio, xc, yc, radio, 0.2, semilla=13)

    _, _, r, aceptados, _ = circulo_robusto(contaminado, contaminado)

    assert abs(r - radio) <= 5e-2
    assert aceptados.shape[0] >= 0.75 * len(contaminado)


def test_circulo_robusto_aceptados_son_copia():
    limpio = anillo(250.0, 200.0, 150.0, 400, 0.5, semilla=14)
    totales = con_outliers(limpio, 250.0, 200.0, 150.0, 0.2, semilla=15)
    original = totales.copy()

    _, _, _, aceptados, _ = circulo_robusto(limpio, totales)
    aceptados[:] = -1.0

    assert np.array_equal(totales, original)


def test_circulo_robusto_puntos_iniciales_menor_3():
    totales = anillo(250.0, 200.0, 150.0, 50, 0.5, semilla=16)

    with pytest.raises(ValueError):
        circulo_robusto(np.array([[0.0, 0.0], [1.0, 0.0]]), totales)
