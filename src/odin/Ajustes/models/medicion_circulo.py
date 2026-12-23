"""Resultado de medir un círculo: centro, radios, calidad y cobertura.

Función pura: numpy puro (medición geométrica, no UI). Sin gi, Gtk, Gdk, Adw
ni cairo. Identificadores, comentarios y docstrings en español.

Es el simétrico de `MedicionTrazo` para la otra geometría (`odd/tasks/
fase3-salida.md`, S4 y S8): la recta ya devolvía un objeto con su medición y su
calidad, mientras la rama del círculo descartaba el radio ajustado y el `pv` que
`Circulo_simple` sí calculaba.

Contrato:
  - Inmutable y validada: los invariantes se comprueban al construir, no al
    leer, para que un objeto construido no pueda estar en un estado imposible.
  - Conserva los dos radios. Hoy se reporta el ajustado de la etapa ⑨ (S4),
    que por defecto es el robusto `circulo_robusto` (método seleccionable,
    issue #241); el de Hough queda guardado porque es el que el operador
    venía viendo y porque permitirá elegir cuál se reporta.
  - `discrepancia_radios` es derivada: no es un campo, así que no puede
    contradecir a los dos radios que la originan.
  - `centro` y `puntos` se copian: sin la copia, mutar el arreglo de origen
    cambiaría una medición ya cerrada.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def _arreglo(valor, nombre: str, forma: tuple[int, ...]) -> np.ndarray:
    """Convierte a float, valida forma y finitud, y devuelve una copia propia."""
    arreglo = np.asarray(valor, dtype=float)

    if arreglo.shape != forma:
        raise ValueError(
            f"{nombre}:: se esperaba forma {forma}; recibido {arreglo.shape}"
        )
    if not np.all(np.isfinite(arreglo)):
        raise ValueError(f"{nombre}:: los valores deben ser finitos (sin NaN ni Inf)")

    return np.array(arreglo, dtype=float, copy=True)


def _escalar(valor, nombre: str) -> float:
    """Valida un escalar finito."""
    escalar = float(valor)
    if not np.isfinite(escalar):
        raise ValueError(f"{nombre}:: el valor debe ser finito (sin NaN ni Inf)")

    return escalar


@dataclass(frozen=True, slots=True)
class MedicionCirculo:
    """Resultado de medir un círculo con la rama ⑦→⑧→⑨.

    Attributes:
        centro (np.ndarray): Centro ajustado `[x, y]` en píxeles.
        radio_ajustado (float): Radio del ajuste de la etapa ⑨ (hoy
            `circulo_robusto`, método seleccionable), el que se reporta.
        radio_hough (float): Radio estimado por el acumulador de Hough, del que
            partió el anillo.
        pv (float): Error de pico a valle de los residuales del ajuste, en
            píxeles. Nunca negativo.
        cobertura (float): Fracción del círculo que los puntos rodean, en
            `[0, 1]`, según `cobertura_angular`.
        hueco_deg (float): Mayor racha circular sin puntos, en grados, en
            `[0, 360]`.
        puntos (np.ndarray): Puntos aceptados por el anillo (N, 2), N ≥ 3.
    """

    centro: np.ndarray
    radio_ajustado: float
    radio_hough: float
    pv: float
    cobertura: float
    hueco_deg: float
    puntos: np.ndarray

    def __post_init__(self) -> None:
        centro = _arreglo(self.centro, "MedicionCirculo.centro", (2,))

        puntos = np.asarray(self.puntos, dtype=float)
        if puntos.ndim != 2 or (puntos.size and puntos.shape[1] != 2):
            raise ValueError(
                "MedicionCirculo.puntos:: se esperaba una nube (N, 2) con "
                f"coordenadas (x, y); recibido {puntos.shape}"
            )
        if not np.all(np.isfinite(puntos)):
            raise ValueError(
                "MedicionCirculo.puntos:: los puntos deben ser finitos (sin NaN ni Inf)"
            )
        if puntos.shape[0] < 3:
            raise ValueError(
                "MedicionCirculo.puntos:: se necesitan al menos 3 puntos para "
                f"que el ajuste esté determinado; recibidos {puntos.shape[0]}"
            )

        radio_ajustado = _escalar(self.radio_ajustado, "MedicionCirculo.radio_ajustado")
        radio_hough = _escalar(self.radio_hough, "MedicionCirculo.radio_hough")
        pv = _escalar(self.pv, "MedicionCirculo.pv")
        cobertura = _escalar(self.cobertura, "MedicionCirculo.cobertura")
        hueco = _escalar(self.hueco_deg, "MedicionCirculo.hueco_deg")

        if radio_ajustado <= 0.0:
            raise ValueError(
                f"MedicionCirculo.radio_ajustado:: debe ser positivo; recibido {radio_ajustado}"
            )
        if radio_hough <= 0.0:
            raise ValueError(
                f"MedicionCirculo.radio_hough:: debe ser positivo; recibido {radio_hough}"
            )
        if pv < 0.0:
            raise ValueError(f"MedicionCirculo.pv:: no puede ser negativo; recibido {pv}")
        if not 0.0 <= cobertura <= 1.0:
            raise ValueError(
                f"MedicionCirculo.cobertura:: debe estar en [0, 1]; recibida {cobertura}"
            )
        if not 0.0 <= hueco <= 360.0:
            raise ValueError(
                f"MedicionCirculo.hueco_deg:: debe estar en [0, 360]; recibido {hueco}"
            )

        object.__setattr__(self, "centro", centro)
        object.__setattr__(self, "puntos", np.array(puntos, dtype=float, copy=True))
        object.__setattr__(self, "radio_ajustado", radio_ajustado)
        object.__setattr__(self, "radio_hough", radio_hough)
        object.__setattr__(self, "pv", pv)
        object.__setattr__(self, "cobertura", cobertura)
        object.__setattr__(self, "hueco_deg", hueco)

    @property
    def discrepancia_radios(self) -> float:
        """Distancia absoluta entre el radio ajustado y el de Hough, en píxeles.

        Es la señal de alarma barata de la rama del círculo: si el ajuste se
        aleja del radio del que partió el anillo, la selección de puntos o el
        radio inicial no describen el mismo círculo.
        """
        return abs(self.radio_ajustado - self.radio_hough)
