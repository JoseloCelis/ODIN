"""Cronómetro por etapa del pipeline (#184).

El procesamiento informa cuánto tardó cada etapa en una sola línea legible,
para que cualquier afirmación de rendimiento tenga medición detrás. Vive en
`utils/` porque no es matemática de dominio ni un widget: es instrumentación
que el controlador usa y que no depende de GTK.

El porcentaje de cada etapa se calcula sobre el total de la corrida, que
incluye lo que nadie mide todavía (conversión a pixbuf, traslado de marcos):
que los porcentajes no sumen cien es información, no un defecto.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager


class CronometroEtapas:
    """Acumula la duración de cada etapa y arma el informe de una corrida.

    Las etapas con el mismo nombre se acumulan: la rama del círculo mide ⑦
    dos veces (radio y centro) y el informe las presenta como una sola.
    """

    def __init__(self, reloj: Callable[[], float] = time.perf_counter) -> None:
        self._reloj = reloj
        self._inicio = reloj()
        self._duraciones: dict[str, float] = {}

    @contextmanager
    def etapa(self, nombre: str) -> Iterator[None]:
        """Mide el bloque como `nombre`, también si el bloque lanza."""
        arranque = self._reloj()
        try:
            yield
        finally:
            transcurrido = self._reloj() - arranque
            self._duraciones[nombre] = (
                self._duraciones.get(nombre, 0.0) + transcurrido
            )

    @property
    def total(self) -> float:
        """Duración de la corrida completa, desde que se creó el cronómetro."""
        return self._reloj() - self._inicio

    def resumen(self) -> str:
        """Informe de una línea: cada etapa con su porcentaje y el total."""
        total = self.total
        partes = []
        for nombre, duracion in self._duraciones.items():
            if total > 0:
                partes.append(
                    f"{nombre} {duracion:.2f} s ({duracion / total:.0%})"
                )
            else:
                partes.append(f"{nombre} {duracion:.2f} s")
        detalle = " | ".join(partes)
        if not detalle:
            return f"Tiempos por etapa: total {total:.2f} s"
        return f"Tiempos por etapa: {detalle} | total {total:.2f} s"
