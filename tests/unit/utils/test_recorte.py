"""Contrato del valor `Recorte`.

Cubre tres reglas:
  R1. `Recorte` es inmutable: el marco de una corrida no puede cambiar después.
  R2. El desplazamiento del marco se deriva del `origen`; no se guarda aparte.
  R3. El valor no copia la matriz: transporta la que le dieron.
"""

import dataclasses

import numpy as np
import pytest

from src.odin.utils.recorte import Recorte


# --- R1: inmutable --------------------------------------------------------


def test_el_marco_no_se_puede_reasignar_tras_crearlo() -> None:
    recorte = Recorte(matriz=np.zeros((4, 4), dtype=np.uint8), origen=(10, 20))

    with pytest.raises(dataclasses.FrozenInstanceError):
        recorte.origen = (0, 0)  # type: ignore[misc]


# --- R2: el desplazamiento sale del origen --------------------------------


@pytest.mark.parametrize(
    ("origen", "esperado"),
    [((0, 0), [0.0, 0.0]), ((50, 30), [50.0, 30.0]), ((7, 0), [7.0, 0.0])],
)
def test_el_desplazamiento_es_el_origen_en_float(origen, esperado) -> None:
    recorte = Recorte(matriz=np.zeros((4, 4), dtype=np.uint8), origen=origen)

    desplazamiento = recorte.desplazamiento

    assert desplazamiento.tolist() == esperado
    assert desplazamiento.dtype == np.float64, (
        "el desplazamiento se resta de coordenadas float; debe ser float"
    )


# --- R3: no copia la matriz ----------------------------------------------


def test_transporta_la_matriz_sin_copiarla() -> None:
    matriz = np.arange(16, dtype=np.uint8).reshape(4, 4)

    recorte = Recorte(matriz=matriz, origen=(3, 2))

    assert recorte.matriz is matriz, "Recorte copió la matriz; debe transportarla"
