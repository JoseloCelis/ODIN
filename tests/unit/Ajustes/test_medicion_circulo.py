"""Tests de `MedicionCirculo` (Fase 3, T1).

Un solo objeto por regla: los invariantes del tipo, la copia de los arreglos y
la discrepancia derivada entre el radio ajustado y el de Hough.
"""

from dataclasses import FrozenInstanceError, fields

import numpy as np
import pytest

from odin.Ajustes import MedicionCirculo

PUNTOS = np.array([[10.0, 0.0], [0.0, 10.0], [-10.0, 0.0], [0.0, -10.0]])


def circulo(**cambios) -> MedicionCirculo:
    """Círculo válido de base; cada test cambia sólo lo que prueba."""
    datos = dict(
        centro=np.array([100.0, 200.0]),
        radio_ajustado=25.5,
        radio_hough=26.0,
        pv=0.4,
        cobertura=1.0,
        hueco_deg=0.0,
        puntos=PUNTOS,
    )
    datos.update(cambios)
    return MedicionCirculo(**datos)


def test_expone_los_siete_valores_medidos():
    m = circulo()

    assert m.centro.tolist() == [100.0, 200.0]
    assert m.radio_ajustado == 25.5
    assert m.radio_hough == 26.0
    assert m.pv == 0.4
    assert m.cobertura == 1.0
    assert m.hueco_deg == 0.0
    assert m.puntos.shape == (4, 2)


def test_es_inmutable():
    m = circulo()

    with pytest.raises(FrozenInstanceError):
        m.radio_ajustado = 1.0


def test_copia_los_arreglos_para_que_no_cambien_por_aliasing():
    centro = np.array([100.0, 200.0])
    puntos = PUNTOS.copy()
    m = circulo(centro=centro, puntos=puntos)

    centro[0] = -1.0
    puntos[0, 0] = -1.0

    assert m.centro.tolist() == [100.0, 200.0]
    assert m.puntos[0, 0] == 10.0


def test_acepta_listas_y_convierte_a_float():
    m = circulo(centro=[1, 2], puntos=[[0, 0], [1, 0], [0, 1]])

    assert m.centro.dtype == float
    assert m.puntos.dtype == float


@pytest.mark.parametrize("radio", [0.0, -0.5, float("nan"), float("inf")])
def test_rechaza_radio_ajustado_no_positivo_ni_finito(radio):
    with pytest.raises(ValueError, match="radio_ajustado"):
        circulo(radio_ajustado=radio)


@pytest.mark.parametrize("radio", [0.0, -0.5, float("nan")])
def test_rechaza_radio_hough_no_positivo_ni_finito(radio):
    with pytest.raises(ValueError, match="radio_hough"):
        circulo(radio_hough=radio)


@pytest.mark.parametrize("pv", [-0.001, float("nan"), float("inf")])
def test_rechaza_pv_negativo_ni_no_finito(pv):
    with pytest.raises(ValueError, match="pv"):
        circulo(pv=pv)


@pytest.mark.parametrize("cobertura", [-0.01, 1.01, float("nan")])
def test_rechaza_cobertura_fuera_de_cero_uno(cobertura):
    with pytest.raises(ValueError, match="cobertura"):
        circulo(cobertura=cobertura)


@pytest.mark.parametrize("hueco", [-1.0, 360.1, float("nan")])
def test_rechaza_hueco_fuera_de_cero_trescientos_sesenta(hueco):
    with pytest.raises(ValueError, match="hueco_deg"):
        circulo(hueco_deg=hueco)


@pytest.mark.parametrize("centro", [[1.0, 2.0, 3.0], [[1.0, 2.0]], [np.nan, 2.0]])
def test_rechaza_centro_que_no_es_un_par_finito(centro):
    with pytest.raises(ValueError, match="centro"):
        circulo(centro=centro)


def test_rechaza_menos_de_tres_puntos():
    with pytest.raises(ValueError, match="al menos 3"):
        circulo(puntos=np.array([[0.0, 0.0], [1.0, 1.0]]))


@pytest.mark.parametrize(
    "puntos",
    [np.zeros((4, 3)), np.array([0.0, 1.0, 2.0]), np.array([[0.0, 0.0], [1.0, 1.0], [np.nan, 2.0]])],
)
def test_rechaza_puntos_que_no_son_nube_xy_finita(puntos):
    with pytest.raises(ValueError, match="puntos"):
        circulo(puntos=puntos)


def test_discrepancia_radios_es_la_distancia_absoluta_entre_los_dos_radios():
    assert circulo(radio_ajustado=25.5, radio_hough=26.0).discrepancia_radios == pytest.approx(0.5)
    assert circulo(radio_ajustado=26.0, radio_hough=25.5).discrepancia_radios == pytest.approx(0.5)


def test_discrepancia_radios_es_derivada_y_no_un_campo_almacenable():
    nombres = [campo.name for campo in fields(MedicionCirculo)]

    assert "discrepancia_radios" not in nombres
