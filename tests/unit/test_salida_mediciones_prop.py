"""Propiedades de los escritores CSV (Fase 3, T2).

Los ejemplos fijan el contrato de bytes; estas propiedades cubren el espacio de
valores: cualquier medición válida produce un archivo que se relee con las
mismas columnas, sin notación científica, sin coma decimal, sin cero negativo y
sin filas de más.
"""

import csv
import io
from pathlib import Path

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from odin.Ajustes import MedicionCirculo, MedicionTrazo
from odin.utils.salida_mediciones import (
    COLUMNAS_CIRCULOS,
    COLUMNAS_LINEAS,
    Procedencia,
    escribir_circulos_csv,
    escribir_lineas_csv,
)

COORDENADA = st.floats(min_value=-1e5, max_value=1e5, allow_nan=False, allow_infinity=False)
RADIO = st.floats(min_value=1e-4, max_value=1e5, allow_nan=False, allow_infinity=False)
NO_NEGATIVO = st.floats(min_value=0.0, max_value=1e5, allow_nan=False, allow_infinity=False)
PROPORCION = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)
HUECO = st.floats(min_value=0.0, max_value=360.0, allow_nan=False, allow_infinity=False)
NOMBRE = st.from_regex(r"[A-Za-z0-9_.-]{1,20}", fullmatch=True)
COSENO = st.floats(min_value=-1.0, max_value=1.0, allow_nan=False, allow_infinity=False)

CENTRO = st.tuples(COORDENADA, COORDENADA).map(lambda par: np.array(par, dtype=float))
PUNTOS = st.lists(st.tuples(COORDENADA, COORDENADA), min_size=3, max_size=30).map(
    lambda pares: np.array(pares, dtype=float)
)
RECTA = st.tuples(COORDENADA, COORDENADA, COSENO, COSENO).map(
    lambda valores: np.array(valores, dtype=float)
)


@st.composite
def mediciones_circulo(draw):
    return MedicionCirculo(
        centro=draw(CENTRO),
        radio_ajustado=draw(RADIO),
        radio_hough=draw(RADIO),
        pv=draw(NO_NEGATIVO),
        cobertura=draw(PROPORCION),
        hueco_deg=draw(HUECO),
        puntos=draw(PUNTOS),
    )


@st.composite
def mediciones_trazo(draw):
    return MedicionTrazo(
        linea_a=draw(RECTA),
        linea_b=draw(RECTA),
        ancho=draw(NO_NEGATIVO),
        centro=draw(RECTA),
        puntos_a=draw(PUNTOS),
        puntos_b=draw(PUNTOS),
        definicion=draw(st.sampled_from(["perfil", "rectas"])),
    )


@st.composite
def procedencias(draw):
    origen = draw(st.sampled_from(["operador", "automatico"]))
    return Procedencia(
        imagen=draw(NOMBRE),
        fecha_hora=draw(NOMBRE),
        origen=origen,
        confianza=None if origen == "operador" else draw(PROPORCION),
    )


def _leer(destino: Path) -> tuple[list[str], list[str], str]:
    texto = destino.read_bytes().decode("utf-8")
    filas = list(csv.reader(io.StringIO(texto, newline="")))

    return filas[0], filas[1], texto


def _verificar_numeros(campos: list[str]) -> None:
    for campo in campos:
        assert "e" not in campo and "E" not in campo
        assert "," not in campo
        entero, _, decimales = campo.partition(".")
        assert len(decimales) == 3
        assert campo != "-0.000"


@given(medicion=mediciones_circulo(), procedencia=procedencias())
@settings(max_examples=100)
def test_cualquier_circulo_produce_un_csv_releible_de_diez_columnas(medicion, procedencia):
    destino = Path("/tmp/odin_prop_circulos.csv")

    escribir_circulos_csv(medicion, procedencia, destino)

    cabecera, fila, texto = _leer(destino)

    assert tuple(cabecera) == COLUMNAS_CIRCULOS
    assert len(fila) == len(COLUMNAS_CIRCULOS)
    _verificar_numeros(fila[4:])
    assert "\r\n" in texto and not texto.endswith("\n")
    assert texto.count("\r\n") == 1

    assert float(fila[4]) == pytest_approx(medicion.radio_ajustado)
    assert float(fila[5]) == pytest_approx(medicion.centro[0])
    assert float(fila[6]) == pytest_approx(medicion.centro[1])


@given(medicion=mediciones_trazo(), procedencia=procedencias())
@settings(max_examples=100)
def test_cualquier_trazo_produce_un_csv_releible_de_dieciseis_columnas(medicion, procedencia):
    destino = Path("/tmp/odin_prop_lineas.csv")

    escribir_lineas_csv(medicion, procedencia, destino)

    cabecera, fila, texto = _leer(destino)

    assert tuple(cabecera) == COLUMNAS_LINEAS
    assert len(fila) == len(COLUMNAS_LINEAS)
    _verificar_numeros(fila[4:15])
    assert fila[15] in ("perfil", "rectas")
    assert texto.count("\r\n") == 1

    assert float(fila[4]) == pytest_approx(medicion.ancho)
    for indice, valor in enumerate(medicion.linea_a):
        assert float(fila[7 + indice]) == pytest_approx(valor)
    for indice, valor in enumerate(medicion.linea_b):
        assert float(fila[11 + indice]) == pytest_approx(valor)


@given(medicion=mediciones_circulo(), procedencia=procedencias())
@settings(max_examples=50)
def test_la_columna_de_confianza_queda_vacia_solo_si_decidio_el_operador(
    medicion, procedencia
):
    destino = Path("/tmp/odin_prop_confianza.csv")

    escribir_circulos_csv(medicion, procedencia, destino)

    _, fila, _ = _leer(destino)

    if procedencia.origen == "operador":
        assert fila[3] == ""
    else:
        assert float(fila[3]) == pytest_approx(procedencia.confianza)


def test_un_nombre_con_coma_se_entrecomilla_y_se_relee_igual():
    destino = Path("/tmp/odin_prop_coma.csv")
    procedencia = Procedencia(
        imagen='trazo, con coma.bmp',
        fecha_hora="2026-12-02T10:00:00",
        origen="operador",
        confianza=None,
    )

    escribir_circulos_csv(
        MedicionCirculo(
            centro=np.array([1.0, 2.0]),
            radio_ajustado=3.0,
            radio_hough=3.0,
            pv=0.0,
            cobertura=1.0,
            hueco_deg=0.0,
            puntos=np.array([[1.0, 0.0], [0.0, 1.0], [-1.0, 0.0]]),
        ),
        procedencia,
        destino,
    )

    _, fila, texto = _leer(destino)

    assert fila[1] == "trazo, con coma.bmp"
    assert '"trazo, con coma.bmp"' in texto
    assert len(fila) == len(COLUMNAS_CIRCULOS)


def pytest_approx(valor):
    """Tolerancia de escritura: medio dígito del tercer decimal."""
    import pytest

    return pytest.approx(valor, abs=5e-4)
