"""Cronómetro por etapa del pipeline (#184).

Reglas que se fijan acá:

1. Cada etapa registra su nombre y su duración, y las etapas con el mismo
   nombre acumulan (⑦ aparece dos veces en la rama del círculo).
2. El resumen es legible: nombre, duración y porcentaje de cada etapa, más
   el total de la corrida.
3. Una etapa que lanza excepción deja su duración registrada y propaga el
   error: medir no puede tragarse un fallo del pipeline.
4. Sin etapas el resumen no rompe (no hay división por cero).
"""

import pytest

from src.odin.utils.tiempos import CronometroEtapas


class _Reloj:
    """Reloj manual: el test decide cuánto avanza el tiempo."""

    def __init__(self) -> None:
        self.ahora = 0.0

    def __call__(self) -> float:
        return self.ahora

    def avanzar(self, segundos: float) -> None:
        self.ahora += segundos


def _cronometro() -> tuple[CronometroEtapas, _Reloj]:
    reloj = _Reloj()
    return CronometroEtapas(reloj=reloj), reloj


def test_cada_etapa_registra_nombre_duracion_y_el_total():
    cronometro, reloj = _cronometro()

    with cronometro.etapa("① DerivGauss"):
        reloj.avanzar(2.0)
    with cronometro.etapa("② MagFase"):
        reloj.avanzar(0.5)

    resumen = cronometro.resumen()

    assert "① DerivGauss 2.00 s (80%)" in resumen
    assert "② MagFase 0.50 s (20%)" in resumen
    assert "total 2.50 s" in resumen


def test_las_etapas_del_mismo_nombre_se_acumulan():
    """En la rama del círculo ⑦ se mide dos veces: radio y centro."""
    cronometro, reloj = _cronometro()

    with cronometro.etapa("⑦ Hough de círculos"):
        reloj.avanzar(1.0)
    with cronometro.etapa("⑦ Hough de círculos"):
        reloj.avanzar(3.0)

    resumen = cronometro.resumen()

    assert resumen.count("⑦ Hough de círculos") == 1
    assert "⑦ Hough de círculos 4.00 s (100%)" in resumen


def test_una_etapa_que_falla_deja_su_duracion_y_propaga_el_error():
    cronometro, reloj = _cronometro()

    with pytest.raises(RuntimeError):
        with cronometro.etapa("⑦ Hough de círculos"):
            reloj.avanzar(1.25)
            raise RuntimeError("sin centros")
    reloj.avanzar(1.0)

    resumen = cronometro.resumen()

    assert "⑦ Hough de círculos 1.25 s" in resumen
    assert "total 2.25 s" in resumen


def test_sin_etapas_el_resumen_no_divide_por_cero():
    cronometro, reloj = _cronometro()
    reloj.avanzar(0.0)

    assert "total 0.00 s" in cronometro.resumen()
