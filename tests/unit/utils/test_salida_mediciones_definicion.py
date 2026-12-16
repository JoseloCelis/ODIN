"""Columna de definición en el export de líneas (issue #214, S2-S7).

S2/S5: la definición que produjo el ancho entra como ÚLTIMA columna, en CSV y
en XLSX en la misma posición, de modo que un lector de las 15 columnas
actuales por índice sigue leyendo lo mismo (S6) y sus valores no cambian (S4).
S3: dos mediciones de la misma imagen —una con `rhos`/`imagen` y otra sin—
producen filas distinguibles en esa columna.
S7: una fila por definición; `None` (medición imposible) no produce fila.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pytest

from src.odin.Ajustes.models.trazo_linea import MedicionTrazo, medir_trazo
from src.odin.utils.salida_mediciones import (
    COLUMNAS_LINEAS,
    Procedencia,
    escribir_lineas_csv,
    escribir_lineas_xlsx,
)

ESPACIO = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

# Las 15 columnas que existían antes de #214: su orden no cambia.
COLUMNAS_PREVIAS = (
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
)

# Los valores exactos que las 15 columnas escribían antes de #214.
FILA_PREVIA = [
    "2026-12-02T10:00:00",
    "img150.bmp",
    "automatico",
    "0.870",
    "58.373",
    "461.730",
    "205.000",
    "432.490",
    "205.000",
    "1.000",
    "0.000",
    "490.970",
    "205.000",
    "1.000",
    "0.000",
]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def procedencia_automatica() -> Procedencia:
    return Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="automatico",
        confianza=0.87,
    )


def trazo(definicion: str = "rectas") -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=np.array([432.49, 205.0, 1.0, 0.0]),
        linea_b=np.array([490.97, 205.0, 1.0, 0.0]),
        ancho=58.3727,
        centro=np.array([461.73, 205.0, 1.0, 0.0]),
        puntos_a=np.array([[432.5, 200.0], [432.5, 210.0]]),
        puntos_b=np.array([[491.0, 200.0], [491.0, 210.0]]),
        definicion=definicion,
    )


def _leer(destino: Path) -> tuple[list[str], list[str]]:
    """Cabecera y la única fila del CSV, leídas con `csv.reader` (no `split`)."""
    texto = destino.read_bytes().decode("utf-8")
    filas = list(csv.reader(io.StringIO(texto, newline="")))
    assert len(filas) == 2, "el archivo debe tener cabecera y una sola fila"
    return filas[0], filas[1]


def _celdas_xlsx(destino: Path, numero: int) -> list[str]:
    """Celdas de una fila del `.xlsx`, leídas del XML, no del objeto escritor."""
    with zipfile.ZipFile(destino) as paquete:
        raiz_cadenas = ElementTree.fromstring(paquete.read("xl/sharedStrings.xml"))
        cadenas = [
            "".join(nodo.itertext())
            for nodo in raiz_cadenas.findall(f"{ESPACIO}si")
        ]
        hoja = ElementTree.fromstring(paquete.read("xl/worksheets/sheet1.xml"))
        datos = hoja.find(f"{ESPACIO}sheetData")
        assert datos is not None
        filas = {int(f.get("r", "0")): f for f in datos.findall(f"{ESPACIO}row")}
        assert numero in filas, f"la hoja no tiene la fila {numero}"
        celdas: list[str] = []
        for celda in filas[numero].findall(f"{ESPACIO}c"):
            if celda.get("t") == "s":
                nodo = celda.find(f"{ESPACIO}v")
                assert nodo is not None and nodo.text is not None
                celdas.append(cadenas[int(nodo.text)])
            else:
                nodo = celda.find(f"{ESPACIO}v")
                celdas.append("" if nodo is None or nodo.text is None else nodo.text)
    return celdas


# --- S2/S4: la columna nueva va al final y no cambia lo previo ------------


def test_la_columna_definicion_va_al_final_de_la_cabecera(tmp_path: Path) -> None:
    """S2: la columna nueva es la 16; las 15 previas quedan en su lugar."""
    destino = tmp_path / "lineas.csv"
    escribir_lineas_csv(trazo(), procedencia_automatica(), destino)

    cabecera, fila = _leer(destino)

    assert tuple(cabecera) == COLUMNAS_LINEAS
    assert len(cabecera) == 16
    assert tuple(cabecera[:15]) == COLUMNAS_PREVIAS
    assert cabecera[15] == "definicion"
    assert len(fila) == 16


def test_las_quince_columnas_previas_conservan_sus_valores(tmp_path: Path) -> None:
    """S4: agregar la columna no cambia ningún valor de las 15 existentes."""
    destino = tmp_path / "lineas.csv"
    escribir_lineas_csv(trazo(), procedencia_automatica(), destino)

    _, fila = _leer(destino)

    assert len(fila) == 16
    assert fila[:15] == FILA_PREVIA
    assert fila[15] == "rectas"


# --- S6: el lector legado por índice ---------------------------------------


def test_un_lector_por_indice_de_las_quince_columnas_sigue_leyendo_lo_mismo(
    tmp_path: Path,
) -> None:
    """S6: quien sólo conoce los índices 0..14 sigue leyendo los mismos valores."""
    destino = tmp_path / "lineas.csv"
    escribir_lineas_csv(trazo(), procedencia_automatica(), destino)

    _, campos = _leer(destino)

    # La columna nueva existe, al final, y no corre los índices del lector.
    assert len(campos) == 16
    assert campos[15] == "rectas"

    ancho = float(campos[4])
    centro_x, centro_y = float(campos[5]), float(campos[6])
    linea_a = tuple(float(campos[i]) for i in range(7, 11))
    linea_b = tuple(float(campos[i]) for i in range(11, 15))

    assert ancho == pytest.approx(58.3727, abs=5e-4)
    assert centro_x == pytest.approx(461.73, abs=5e-4)
    assert centro_y == pytest.approx(205.0, abs=5e-4)
    assert linea_a == (
        pytest.approx(432.49, abs=5e-4),
        pytest.approx(205.0, abs=5e-4),
        pytest.approx(1.0, abs=5e-4),
        pytest.approx(0.0, abs=5e-4),
    )
    assert linea_b == (
        pytest.approx(490.97, abs=5e-4),
        pytest.approx(205.0, abs=5e-4),
        pytest.approx(1.0, abs=5e-4),
        pytest.approx(0.0, abs=5e-4),
    )


# --- S5: la cabecera en CSV y en XLSX, en la misma posición ---------------


def test_la_cabecera_del_xlsx_es_la_misma_en_la_misma_posicion(
    tmp_path: Path,
) -> None:
    """S5: `definicion` aparece en las dos salidas, en la última posición."""
    pytest.importorskip("xlsxwriter")
    destino_csv = tmp_path / "lineas.csv"
    destino_xlsx = tmp_path / "lineas.xlsx"
    medicion = trazo()
    procedencia = procedencia_automatica()

    escribir_lineas_csv(medicion, procedencia, destino_csv)
    escribir_lineas_xlsx(medicion, procedencia, destino_xlsx)

    cabecera_csv, _ = _leer(destino_csv)
    cabecera_xlsx = _celdas_xlsx(destino_xlsx, 1)
    fila_xlsx = _celdas_xlsx(destino_xlsx, 2)

    assert len(cabecera_xlsx) == 16
    assert cabecera_xlsx == cabecera_csv
    assert tuple(cabecera_xlsx) == COLUMNAS_LINEAS
    assert cabecera_xlsx[15] == "definicion"
    assert fila_xlsx[15] == "rectas"


# --- S3: dos mediciones de la misma imagen se distinguen ------------------


def test_dos_definiciones_producen_filas_que_se_distinguen(tmp_path: Path) -> None:
    """S3: misma imagen, un camino y otro, se distinguen en la columna nueva."""
    puntos = np.vstack(
        [
            np.column_stack([np.full(40, 60.0), np.linspace(0.0, 120.0, 40)]),
            np.column_stack([np.full(40, 100.0), np.linspace(0.0, 120.0, 40)]),
        ]
    )
    signos = np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    gx, gy = signos.copy(), np.zeros(puntos.shape[0])
    imagen = np.full((160, 200), 200)
    imagen[:, 60:100] = 20

    con_perfil = medir_trazo(
        puntos, gx, gy, 0.0, rhos=(60.0, 100.0), imagen=imagen.astype(np.uint8)
    )
    sin_perfil = medir_trazo(puntos, gx, gy, 0.0)
    assert con_perfil is not None
    assert sin_perfil is not None

    destino_perfil = tmp_path / "perfil.csv"
    destino_rectas = tmp_path / "rectas.csv"
    escribir_lineas_csv(con_perfil, procedencia_automatica(), destino_perfil)
    escribir_lineas_csv(sin_perfil, procedencia_automatica(), destino_rectas)

    _, fila_perfil = _leer(destino_perfil)
    _, fila_rectas = _leer(destino_rectas)

    assert len(fila_perfil) == 16 and len(fila_rectas) == 16
    assert fila_perfil[15] == "perfil"
    assert fila_rectas[15] == "rectas"
    assert fila_perfil[15] != fila_rectas[15]


# --- S7: una fila por definición; None sin fila ---------------------------


def test_sin_medicion_no_hay_fila(tmp_path: Path) -> None:
    """S7: `None` (perfil pedido y no medible) no produce fila alguna."""
    puntos = np.vstack(
        [
            np.column_stack([np.full(40, 60.0), np.linspace(0.0, 120.0, 40)]),
            np.column_stack([np.full(40, 100.0), np.linspace(0.0, 120.0, 40)]),
        ]
    )
    signos = np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    gx, gy = signos.copy(), np.zeros(puntos.shape[0])
    plana = np.full((120, 200), 128, dtype=np.uint8)

    medicion = medir_trazo(puntos, gx, gy, 0.0, rhos=(60.0, 100.0), imagen=plana)
    assert medicion is None

    destino = tmp_path / "nunca.csv"
    with pytest.raises(TypeError, match="MedicionTrazo"):
        escribir_lineas_csv(medicion, procedencia_automatica(), destino)
    assert not destino.exists()
