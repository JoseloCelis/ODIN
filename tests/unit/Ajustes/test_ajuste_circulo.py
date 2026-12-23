"""Etapa ⑨ — ajustar_circulo: método de ajuste seleccionable (issue #241)."""

import numpy as np
import pytest

from odin.Ajustes import (
    METODO_LSC,
    METODO_ROBUSTO,
    METODOS_AJUSTE,
    Circulo_simple,
    ResultadoAjusteCirculo,
    ajustar_circulo,
    circulo_robusto,
    comparar_ajustes,
)


def _anillo(
    xc: float,
    yc: float,
    radio: float,
    n: int,
    sigma: float,
    semilla: int = 0,
) -> np.ndarray:
    generador = np.random.default_rng(semilla)
    angulos = generador.uniform(0.0, 2 * np.pi, n)
    radios = radio + generador.normal(0.0, sigma, n)
    return np.column_stack(
        (xc + radios * np.cos(angulos), yc + radios * np.sin(angulos))
    )


def _con_outliers(
    limpio: np.ndarray,
    xc: float,
    yc: float,
    radio: float,
    fraccion: float,
    semilla: int = 0,
) -> np.ndarray:
    generador = np.random.default_rng(semilla)
    k = int(fraccion * len(limpio))
    angulos = generador.uniform(0.0, 2 * np.pi, k)
    radios = radio * generador.uniform(0.5, 0.85, k)
    outliers = np.column_stack(
        (xc + radios * np.cos(angulos), yc + radios * np.sin(angulos))
    )
    conjunto = np.vstack((limpio, outliers))
    generador.shuffle(conjunto)
    return conjunto


def test_catalogo_expone_robusto_y_lsc() -> None:
    assert METODO_ROBUSTO == "robusto"
    assert METODO_LSC == "lsc"
    assert tuple(METODOS_AJUSTE) == (METODO_ROBUSTO, METODO_LSC)


def test_metodo_robusto_delega_en_circulo_robusto() -> None:
    limpio = _anillo(250.0, 200.0, 150.0, 1500, 0.5, semilla=21)
    totales = _con_outliers(limpio, 250.0, 200.0, 150.0, 0.2, semilla=22)

    resultado = ajustar_circulo(METODO_ROBUSTO, limpio, totales)
    esperado = circulo_robusto(limpio, totales)

    assert isinstance(resultado, ResultadoAjusteCirculo)
    assert resultado.centro_x == esperado[0]
    assert resultado.centro_y == esperado[1]
    assert resultado.radio == esperado[2]
    assert resultado.pv == esperado[4]
    np.testing.assert_array_equal(resultado.puntos_aceptados, esperado[3])
    assert abs(resultado.radio - 150.0) <= 5e-2


def test_metodo_lsc_usa_circulo_simple_y_conserva_subconjunto_inicial() -> None:
    limpio = _anillo(250.0, 200.0, 150.0, 600, 0.5, semilla=23)
    totales = _con_outliers(limpio, 250.0, 200.0, 150.0, 0.2, semilla=24)

    resultado = ajustar_circulo(METODO_LSC, limpio, totales)
    esperado = Circulo_simple(limpio)

    assert (
        resultado.centro_x,
        resultado.centro_y,
        resultado.radio,
        resultado.pv,
    ) == pytest.approx(esperado)
    np.testing.assert_array_equal(resultado.puntos_aceptados, limpio)
    assert resultado.puntos_aceptados is not limpio


def test_metodo_desconocido_falla_listando_disponibles() -> None:
    limpio = _anillo(0.0, 0.0, 10.0, 50, 0.1)

    with pytest.raises(ValueError, match="método de ajuste de círculo desconocido"):
        ajustar_circulo("vecino-mas-cercano", limpio, limpio)


def test_comparar_ajustes_devuelve_los_dos_metodos() -> None:
    limpio = _anillo(250.0, 200.0, 150.0, 1200, 0.5, semilla=25)
    totales = _con_outliers(limpio, 250.0, 200.0, 150.0, 0.2, semilla=26)

    comparacion = comparar_ajustes(limpio, totales)

    assert tuple(comparacion) == (METODO_ROBUSTO, METODO_LSC)
    for metodo in (METODO_ROBUSTO, METODO_LSC):
        resultado = comparacion[metodo]
        directo = ajustar_circulo(metodo, limpio, totales)
        assert resultado.radio == directo.radio
        assert resultado.centro_x == directo.centro_x
        assert resultado.centro_y == directo.centro_y
        assert resultado.pv == directo.pv
        np.testing.assert_array_equal(
            resultado.puntos_aceptados, directo.puntos_aceptados
        )


def test_comparar_ajustes_muestra_la_diferencia_con_outliers() -> None:
    """Con outliers dentro del anillo, la comparación separa los métodos."""
    limpio = _anillo(250.0, 200.0, 150.0, 2000, 1.0, semilla=27)
    contaminado = _con_outliers(limpio, 250.0, 200.0, 150.0, 0.2, semilla=28)

    robusto = ajustar_circulo(METODO_ROBUSTO, contaminado, contaminado)
    lsc = ajustar_circulo(METODO_LSC, contaminado, contaminado)

    assert abs(robusto.radio - 150.0) <= 5e-2
    assert abs(robusto.radio - lsc.radio) > 0.1
