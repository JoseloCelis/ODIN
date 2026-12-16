"""Exportación desde el controlador (Fase 3, T4-T5; S4, S6, S8, S10).

`OdinController.exportar_medicion` es la puerta de la capa de salida: sin
medición no escribe nada, con una geometría escribe con su escritor y con una
extensión ajena a `csv`/`xlsx` rechaza sin tocar el disco. El nombre
propuesto al operador lo calcula `nombre_sugerido` del propio módulo de
salida, no una segunda definición.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pytest

from src.odin.Ajustes import MedicionCirculo, MedicionTrazo
from src.odin.controllers import main_controller
from src.odin.utils.salida_mediciones import Procedencia, nombre_sugerido


def _controlador() -> main_controller.OdinController:
    """Controlador sin `__init__`: sólo el estado que usa la exportación."""
    controlador = main_controller.OdinController.__new__(
        main_controller.OdinController
    )
    controlador.ultima_medicion = None
    controlador.ultima_procedencia = None
    controlador.ruta_imagen = "/tmp/img150.bmp"
    return controlador


def _procedencia() -> Procedencia:
    return Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="automatico",
        confianza=0.87,
    )


def _circulo() -> MedicionCirculo:
    return MedicionCirculo(
        centro=np.array([100.0, 200.0]),
        radio_ajustado=25.5,
        radio_hough=26.0,
        pv=0.4,
        cobertura=1.0,
        hueco_deg=0.0,
        puntos=np.array([[110.0, 200.0], [90.0, 200.0], [100.0, 210.0]]),
    )


def _trazo() -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=np.array([432.49, 205.0, 1.0, 0.0]),
        linea_b=np.array([490.97, 205.0, 1.0, 0.0]),
        ancho=58.3727,
        definicion="rectas",
        centro=np.array([461.73, 205.0, 1.0, 0.0]),
        puntos_a=np.array([[432.5, 200.0], [432.5, 210.0]]),
        puntos_b=np.array([[491.0, 200.0], [491.0, 210.0]]),
    )


# --- sin medición no hay archivo (S10) ------------------------------------


def test_exportar_sin_medicion_falla_sin_tocar_el_disco(tmp_path: Path) -> None:
    controlador = _controlador()
    destino = tmp_path / "nunca.csv"

    exito, mensaje = controlador.exportar_medicion(destino, "csv")

    assert exito is False
    assert "No hay medición" in mensaje
    assert not destino.exists()


# --- un escritor por geometría (S4, S8) ------------------------------------


def test_exporta_circulos_a_csv(tmp_path: Path) -> None:
    controlador = _controlador()
    controlador.ultima_medicion = _circulo()
    controlador.ultima_procedencia = _procedencia()
    destino = tmp_path / "circulos.csv"

    exito, mensaje = controlador.exportar_medicion(destino, "csv")

    assert exito is True
    assert str(destino) in mensaje
    texto = destino.read_bytes().decode("utf-8")
    assert texto.startswith(
        "fecha_hora,imagen,origen,confianza,radio_px,centro_x_px,"
    )
    assert "img150.bmp" in texto
    assert "25.500" in texto
    # El archivo del círculo no lleva columnas de trazo (S8): la mezcla es
    # imposible por tipo, no por convención.
    assert "ancho_px" not in texto


def test_exporta_circulos_a_xlsx(tmp_path: Path) -> None:
    pytest.importorskip("xlsxwriter")
    controlador = _controlador()
    controlador.ultima_medicion = _circulo()
    controlador.ultima_procedencia = _procedencia()
    destino = tmp_path / "circulos.xlsx"

    exito, mensaje = controlador.exportar_medicion(destino, "xlsx")

    assert exito is True
    assert str(destino) in mensaje
    with zipfile.ZipFile(destino) as libro:
        hojas = [n for n in libro.namelist() if n.startswith("xl/worksheets/")]
    assert hojas, "el libro debe contener al menos una hoja"


def test_exporta_lineas_a_csv(tmp_path: Path) -> None:
    controlador = _controlador()
    controlador.ultima_medicion = _trazo()
    controlador.ultima_procedencia = _procedencia()
    destino = tmp_path / "lineas.csv"

    exito, mensaje = controlador.exportar_medicion(destino, "csv")

    assert exito is True
    assert str(destino) in mensaje
    texto = destino.read_bytes().decode("utf-8")
    assert texto.startswith(
        "fecha_hora,imagen,origen,confianza,ancho_px,centro_x_px,"
    )
    assert "58.373" in texto
    # El archivo de la recta no lleva columnas de círculo (S8).
    assert "radio_px" not in texto
    # La definición que produjo el ancho viaja como última columna (#214).
    assert texto.endswith(",rectas")


def test_exporta_lineas_a_xlsx(tmp_path: Path) -> None:
    pytest.importorskip("xlsxwriter")
    controlador = _controlador()
    controlador.ultima_medicion = _trazo()
    controlador.ultima_procedencia = _procedencia()
    destino = tmp_path / "lineas.xlsx"

    exito, mensaje = controlador.exportar_medicion(destino, "xlsx")

    assert exito is True
    assert str(destino) in mensaje
    with zipfile.ZipFile(destino) as libro:
        hojas = [n for n in libro.namelist() if n.startswith("xl/worksheets/")]
    assert hojas, "el libro debe contener al menos una hoja"


# --- extensión desconocida -----------------------------------------------


def test_extension_no_soportada_no_escribe(tmp_path: Path) -> None:
    controlador = _controlador()
    controlador.ultima_medicion = _trazo()
    controlador.ultima_procedencia = _procedencia()
    destino = tmp_path / "trazo.txt"

    exito, mensaje = controlador.exportar_medicion(destino, "txt")

    assert exito is False
    assert "no soportada" in mensaje
    assert not destino.exists()


# --- el nombre sugerido lo define la capa de salida ------------------------


def test_el_nombre_sugerido_sigue_a_nombre_sugerido() -> None:
    controlador = _controlador()
    controlador.ultima_medicion = _trazo()
    controlador.ultima_procedencia = _procedencia()

    nombre = controlador.nombre_sugerido_exportacion("csv")

    marca = "2026-12-02-100000"
    assert nombre == nombre_sugerido("lineas", "img150.bmp", marca, "csv")


def test_el_nombre_sugerido_de_circulo_declara_su_geometria() -> None:
    controlador = _controlador()
    controlador.ultima_medicion = _circulo()
    controlador.ultima_procedencia = _procedencia()

    nombre = controlador.nombre_sugerido_exportacion("xlsx")

    marca = "2026-12-02-100000"
    assert nombre == nombre_sugerido("circulos", "img150.bmp", marca, "xlsx")


def test_el_nombre_sugerido_sin_medicion_es_none() -> None:
    controlador = _controlador()

    assert controlador.nombre_sugerido_exportacion("csv") is None
