"""Ajuste de círculo de la etapa ⑨ con método seleccionable (issue #241).

Modelo puro: NumPy puro, sin `gi`, `Gtk`, `Gdk`, `Adw` ni `cairo`. La etapa ⑨
no fija un solo ajuste: recibe el nombre del método y lo resuelve contra
`METODOS_AJUSTE`. Hoy `robusto` (`circulo_robusto`, port de `Circulo2.m`) es el
valor oficial y `lsc` (`Circulo_simple`, Kåsa) queda disponible para comparar o
volver atrás sin tocar la rama. Sumar un método es agregar una entrada al
catálogo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Final

import numpy as np

from .circulo_robusto import circulo_robusto
from .circulo_simple import Circulo_simple

METODO_ROBUSTO: Final = "robusto"
METODO_LSC: Final = "lsc"


@dataclass(frozen=True, slots=True)
class ResultadoAjusteCirculo:
    """Resultado de un método de ajuste de círculo de la etapa ⑨.

    Attributes:
        centro_x (float): Coordenada x del centro ajustado, en píxeles.
        centro_y (float): Coordenada y del centro ajustado, en píxeles.
        radio (float): Radio ajustado, en píxeles.
        pv (float): Error de pico a valle de los residuales del ajuste, en
            píxeles. Nunca negativo.
        puntos_aceptados (np.ndarray): Copia (M, 2) de los puntos que el método
            usó en su último ajuste: `robusto` poda sobre `puntos_totales`;
            `lsc` conserva `puntos_iniciales`.
    """

    centro_x: float
    centro_y: float
    radio: float
    pv: float
    puntos_aceptados: np.ndarray


def _ajustar_robusto(
    puntos_iniciales: np.ndarray, puntos_totales: np.ndarray
) -> ResultadoAjusteCirculo:
    """Ajuste robusto: semilla en el anillo y poda sobre todos los bordes."""
    x, y, radio, aceptados, pv = circulo_robusto(
        puntos_iniciales, puntos_totales
    )
    return ResultadoAjusteCirculo(x, y, radio, pv, aceptados)


def _ajustar_lsc(
    puntos_iniciales: np.ndarray, puntos_totales: np.ndarray
) -> ResultadoAjusteCirculo:
    """Ajuste LSC (Kåsa) sobre el subconjunto del anillo; no poda."""
    # `puntos_totales` se acepta para que todos los métodos compartan firma;
    # LSC sólo usa el subconjunto que filtró el anillo (etapa ⑧).
    _ = puntos_totales
    x, y, radio, pv = Circulo_simple(puntos_iniciales)
    aceptados = np.array(puntos_iniciales, dtype=float, copy=True)
    return ResultadoAjusteCirculo(x, y, radio, pv, aceptados)


METODOS_AJUSTE: Final[
    dict[str, Callable[[np.ndarray, np.ndarray], ResultadoAjusteCirculo]]
] = {
    METODO_ROBUSTO: _ajustar_robusto,
    METODO_LSC: _ajustar_lsc,
}


def ajustar_circulo(
    metodo: str,
    puntos_iniciales: np.ndarray,
    puntos_totales: np.ndarray,
) -> ResultadoAjusteCirculo:
    """Ajusta el círculo con el método elegido de `METODOS_AJUSTE`.

    Parameters:
        metodo: nombre del método de ajuste (`robusto` o `lsc`).
        puntos_iniciales: subconjunto filtrado por el anillo (etapa ⑧).
        puntos_totales: todos los bordes del recorte; el ajuste robusto poda
            sobre ellos.

    Returns:
        `ResultadoAjusteCirculo` del método pedido.

    Raises:
        ValueError: si `metodo` no está en `METODOS_AJUSTE`; el mensaje lista
            los disponibles.
    """
    funcion = METODOS_AJUSTE.get(metodo)
    if funcion is None:
        disponibles = ", ".join(METODOS_AJUSTE)
        raise ValueError(
            f"método de ajuste de círculo desconocido: {metodo!r}; "
            f"disponibles: {disponibles}"
        )
    return funcion(puntos_iniciales, puntos_totales)


def comparar_ajustes(
    puntos_iniciales: np.ndarray, puntos_totales: np.ndarray
) -> dict[str, ResultadoAjusteCirculo]:
    """Corre todos los métodos sobre los mismos puntos, en orden del catálogo."""
    return {
        metodo: funcion(puntos_iniciales, puntos_totales)
        for metodo, funcion in METODOS_AJUSTE.items()
    }
