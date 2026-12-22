"""Tests de los escritores CSV de mediciones (Fase 3, T2).

Se comparan bytes, no valores: el contrato es el archivo (RFC 4180, decimal
es-MX, tres decimales) y un cambio de separador o de fin de línea tiene que
romper un test.
"""

from pathlib import Path

import numpy as np
import pytest

from odin.Ajustes import MedicionCirculo, MedicionTrazo
from odin.utils.salida_mediciones import (
    COLUMNAS_CIRCULOS,
    COLUMNAS_LINEAS,
    Procedencia,
    escribir_circulos_csv,
    escribir_lineas_csv,
    nombre_sugerido,
)

CABECERA_CIRCULOS = (
    "fecha_hora,imagen,origen,confianza,radio_px,centro_x_px,centro_y_px,"
    "pv_px,cobertura,hueco_deg\r\n"
)
CABECERA_LINEAS = (
    "fecha_hora,imagen,origen,confianza,ancho_px,centro_x_px,centro_y_px,"
    "orilla_a_x_px,orilla_a_y_px,orilla_a_cos_x,orilla_a_cos_y,"
    "orilla_b_x_px,orilla_b_y_px,orilla_b_cos_x,orilla_b_cos_y,definicion\r\n"
)


def _texto(destino: Path) -> str:
    """Lee los bytes reales: `read_text` traduce CRLF y escondería el contrato."""
    return destino.read_bytes().decode("utf-8")


def procedencia_automatica(confianza: float = 0.87) -> Procedencia:
    return Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="automatico",
        confianza=confianza,
    )


def circulo(radio_ajustado: float = 25.5, pv: float = 0.4, centro=None) -> MedicionCirculo:
    return MedicionCirculo(
        centro=np.array([100.0, 200.0]) if centro is None else np.asarray(centro, dtype=float),
        radio_ajustado=radio_ajustado,
        radio_hough=26.0,
        pv=pv,
        cobertura=1.0,
        hueco_deg=0.0,
        puntos=np.array([[110.0, 200.0], [90.0, 200.0], [100.0, 210.0]]),
    )


def trazo(ancho: float = 58.3727) -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=np.array([432.49, 205.00, 1.0, 0.0]),
        linea_b=np.array([490.97, 205.00, 1.0, 0.0]),
        ancho=ancho,
        centro=np.array([461.73, 205.00, 1.0, 0.0]),
        puntos_a=np.array([[432.5, 200.0], [432.5, 210.0]]),
        puntos_b=np.array([[491.0, 200.0], [491.0, 210.0]]),
        definicion="perfil",
    )


# --- contrato del archivo -------------------------------------------------


def test_csv_de_circulos_coincide_byte_a_byte():
    destino = Path("/tmp/odin_circulos.csv")

    escribir_circulos_csv(circulo(), procedencia_automatica(), destino)

    esperado = (
        CABECERA_CIRCULOS
        + "2026-12-02T10:00:00,img150.bmp,automatico,0.870,25.500,100.000,"
        "200.000,0.400,1.000,0.000"
    )
    assert destino.read_bytes() == esperado.encode("utf-8")


def test_csv_de_lineas_coincide_byte_a_byte():
    destino = Path("/tmp/odin_lineas.csv")

    escribir_lineas_csv(trazo(), procedencia_automatica(), destino)

    esperado = (
        CABECERA_LINEAS
        + "2026-12-02T10:00:00,img150.bmp,automatico,0.870,58.373,461.730,"
        "205.000,432.490,205.000,1.000,0.000,490.970,205.000,1.000,0.000,perfil"
    )
    assert destino.read_bytes() == esperado.encode("utf-8")


def test_las_columnas_declaradas_son_las_que_se_escriben():
    destino = Path("/tmp/odin_columnas.csv")
    escribir_circulos_csv(circulo(), procedencia_automatica(), destino)

    cabecera = _texto(destino).split("\r\n")[0].split(",")

    assert tuple(cabecera) == COLUMNAS_CIRCULOS
    assert tuple(COLUMNAS_LINEAS) == (
        "fecha_hora",
        "imagen",
        "origen",
        "confianza",
        "ancho_px",
        "centro_x_px",
        "centro_y_px",
        "orilla_a_x_px",
        "orilla_a_y_px",
        "orilla_a_cos_x",
        "orilla_a_cos_y",
        "orilla_b_x_px",
        "orilla_b_y_px",
        "orilla_b_cos_x",
        "orilla_b_cos_y",
        "definicion",
    )


def test_escribe_utf8_sin_bom():
    destino = Path("/tmp/odin_bom.csv")
    escribir_circulos_csv(circulo(), procedencia_automatica(), destino)

    assert not destino.read_bytes().startswith(b"\xef\xbb\xbf")


def test_termina_en_lf_crlf_y_no_agrega_salto_despues_de_la_ultima_fila():
    destino = Path("/tmp/odin_lineas_final.csv")
    escribir_lineas_csv(trazo(), procedencia_automatica(), destino)

    texto = _texto(destino)

    assert texto.count("\r\n") == 1
    assert not texto.endswith("\n")


def test_confianza_queda_vacia_cuando_la_geometria_la_fijo_el_operador():
    destino = Path("/tmp/odin_operador.csv")
    procedencia = Procedencia(
        imagen="img30.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="operador",
        confianza=None,
    )

    escribir_circulos_csv(circulo(), procedencia, destino)

    fila = _texto(destino).split("\r\n")[1].split(",")
    assert fila[3] == ""


@pytest.mark.parametrize("coordenada", [-0.0, -0.0004, -1e-9])
def test_no_escribe_cero_negativo(coordenada):
    # Una coordenada negativa que redondea a cero es el único caso real: `pv`
    # no puede ser negativo (lo rechaza `MedicionCirculo`), pero `x` e `y` sí.
    destino = Path("/tmp/odin_negativo.csv")

    escribir_circulos_csv(
        circulo(centro=np.array([coordenada, 200.0])), procedencia_automatica(), destino
    )

    texto = _texto(destino)
    assert "-0.000" not in texto
    assert texto.split("\r\n")[1].split(",")[5] == "0.000"


def test_redondea_a_tres_decimales_sin_notacion_cientifica():
    destino = Path("/tmp/odin_decimales.csv")
    escribir_circulos_csv(circulo(pv=0.00049), procedencia_automatica(), destino)

    assert "0.000" in _texto(destino)
    assert "e-" not in _texto(destino)


# --- mezcla imposible por tipo -------------------------------------------


def test_el_escritor_de_lineas_rechaza_una_medicion_de_circulo():
    with pytest.raises(TypeError, match="MedicionTrazo"):
        escribir_lineas_csv(circulo(), procedencia_automatica(), Path("/tmp/odin_x.csv"))


def test_el_escritor_de_circulos_rechaza_una_medicion_de_trazo():
    with pytest.raises(TypeError, match="MedicionCirculo"):
        escribir_circulos_csv(trazo(), procedencia_automatica(), Path("/tmp/odin_y.csv"))


# --- procedencia ---------------------------------------------------------


def test_la_procedencia_rechaza_un_origen_que_no_se_exporta():
    with pytest.raises(ValueError, match="origen"):
        Procedencia(
            imagen="a.bmp",
            fecha_hora="2026-12-02T10:00:00",
            origen="indeterminado",
            confianza=None,
        )


def test_la_procedencia_exige_confianza_si_decidio_el_clasificador():
    with pytest.raises(ValueError, match="confianza"):
        Procedencia(
            imagen="a.bmp",
            fecha_hora="2026-12-02T10:00:00",
            origen="automatico",
            confianza=None,
        )


def test_la_procedencia_rechaza_confianza_si_decidio_el_operador():
    with pytest.raises(ValueError, match="confianza"):
        Procedencia(
            imagen="a.bmp",
            fecha_hora="2026-12-02T10:00:00",
            origen="operador",
            confianza=0.9,
        )


@pytest.mark.parametrize("confianza", [-0.1, 1.1, float("nan")])
def test_la_procedencia_rechaza_confianza_fuera_de_cero_uno(confianza):
    with pytest.raises(ValueError, match="confianza"):
        Procedencia(
            imagen="a.bmp",
            fecha_hora="2026-12-02T10:00:00",
            origen="automatico",
            confianza=confianza,
        )


def test_la_procedencia_rechaza_imagen_o_fecha_vacias():
    with pytest.raises(ValueError, match="imagen"):
        Procedencia(imagen="", fecha_hora="2026-12-02T10:00:00", origen="operador", confianza=None)
    with pytest.raises(ValueError, match="fecha_hora"):
        Procedencia(imagen="a.bmp", fecha_hora="", origen="operador", confianza=None)


# --- nombres de archivo --------------------------------------------------


def test_nombre_sugerido_lleva_geometria_imagen_y_marca():
    nombre = nombre_sugerido("circulos", "Carpeta/img150.bmp", "20261202-100000")

    assert nombre == "mediciones_circulos_img150_20261202-100000.csv"


def test_nombre_sugerido_rechaza_una_geometria_desconocida():
    with pytest.raises(ValueError, match="circulos"):
        nombre_sugerido("triangulos", "img150.bmp", "20261202-100000")


def test_el_escritor_no_crea_directorios():
    with pytest.raises(FileNotFoundError):
        escribir_circulos_csv(
            circulo(), procedencia_automatica(), Path("/tmp/odin_no_existe/x.csv")
        )


def test_csv_de_lineas_con_lista_escribe_una_fila_por_trazo():
    """S4 (#237): con N trazos el CSV tiene una fila de datos por trazo."""
    destino = Path("/tmp/odin_lineas_multi.csv")

    escribir_lineas_csv(
        [trazo(ancho=20.0), trazo(ancho=35.0)],
        procedencia_automatica(),
        destino,
    )

    lineas = _texto(destino).split("\r\n")
    assert len(lineas) == 3, "cabecera + dos trazos"
    assert lineas[0] + "\r\n" == CABECERA_LINEAS
    assert ",20.000," in lineas[1]
    assert ",35.000," in lineas[2]
