"""Ajuste de círculo por Gauss-Newton con la nube centrada.

Funciones puras: numpy puro (ajuste geométrico, no UI). Sin gi, Gtk, Gdk, Adw
ni cairo.

Port de `CodigoMatlab/Circulo_MC.m` (spec circulo-robusto, S1-S2).
"""

import numpy as np

from .circulo_simple import Circulo_simple

# Constantes del algoritmo (adimensionales; ver odd/tasks/circulo-robusto.md S3-S4).
# Tope de iteraciones de Gauss-Newton: el original
# `Circulo_MC.m:25` no tiene tope (`while` que puede no terminar); aquí se
# limita a 32 para garantizar terminación.
MAX_ITERACIONES = 32

# Tolerancia de convergencia del paso de Gauss-Newton (norma del incremento).
TOLERANCIA_CONVERGENCIA = 1e-10

def circulo_mc(puntos: np.ndarray) -> tuple[float, float, float]:
    """Ajuste de círculo por Gauss-Newton geométrico con la nube centrada.

    Replica `Circulo_MC.m`: centra la nube en su centroide, inicializa el
    círculo con `Circulo_simple` (mínimos cuadrados de Kåsa) y aplica
    Gauss-Newton minimizando el residual radial
    ``r_i = hypot(x_i - x_c, y_i - y_c) - r`` con Jacobiano
    ``J = [-dx/r, -dy/r, -1]`` y paso ``sol = lstsq(J, -residual)``.

    Parameters:
        puntos (numpy.ndarray): Matriz (N, 2) de coordenadas (x, y).

    Returns:
        (x_c, y_c, r): centro y radio en coordenadas originales.

    Raises:
        TypeError: si `puntos` no es un numpy.ndarray (propagado de
            `Circulo_simple`).
        ValueError: si la forma es inválida, N < 3, los puntos son colineales,
            o si `r` deja de ser finito o positivo durante la iteración.
    """
    # Validación temprana delegada a Circulo_simple (propaga TypeError/ValueError).
    Circulo_simple(puntos)

    centro = np.asarray(puntos, dtype=float).mean(axis=0)
    centrados = np.asarray(puntos, dtype=float) - centro

    # Inicialización con Kåsa sobre la nube centrada.
    xc, yc, r, _ = Circulo_simple(centrados)

    for _ in range(MAX_ITERACIONES):
        if not np.isfinite(r) or r <= 0.0:
            raise ValueError(
                "circulo_mc: el radio dejó de ser finito o positivo durante la "
                "iteración"
            )

        dx = centrados[:, 0] - xc
        dy = centrados[:, 1] - yc
        residual = np.hypot(dx, dy) - r

        J = np.column_stack((-dx / r, -dy / r, -np.ones(centrados.shape[0])))
        sol, *_ = np.linalg.lstsq(J, -residual, rcond=None)

        xc = xc + float(sol[0])
        yc = yc + float(sol[1])
        r = r + float(sol[2])

        if not np.isfinite(r) or r <= 0.0:
            raise ValueError(
                "circulo_mc: el radio dejó de ser finito o positivo durante la "
                "iteración"
            )

        if float(np.linalg.norm(sol)) <= TOLERANCIA_CONVERGENCIA:
            break

    return float(xc + centro[0]), float(yc + centro[1]), float(r)
