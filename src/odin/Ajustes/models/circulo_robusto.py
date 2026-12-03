"""Ajuste de círculo por Gauss-Newton y ajuste robusto por poda (Fase 1).

Funciones puras: numpy puro (ajuste geométrico, no UI). Sin gi, Gtk, Gdk, Adw
ni cairo.

Port de `CodigoMatlab/Circulo_MC.m` y `CodigoMatlab/Circulo2.m` (spec
circulo-robusto, S1-S5), con banda derivada del dato en lugar de la constante
en px del original.
"""

import numpy as np

from .circulo_simple import Circulo_simple

# Constantes del algoritmo (adimensionales; ver odd/tasks/circulo-robusto.md S3-S4).
# Tope de iteraciones para Gauss-Newton y para la poda robusta: el original
# `Circulo_MC.m:25` no tiene tope (`while` que puede no terminar); aquí se
# limita a 32 para garantizar terminación.
MAX_ITERACIONES = 32

# Tolerancia de convergencia del paso de Gauss-Newton (norma del incremento).
TOLERANCIA_CONVERGENCIA = 1e-10

# Cuantil de los residuales que fija la banda inicial de aceptación. Se usa
# el cuantil 0.90 (y no el MAD) porque el sesgo del ajuste inicial NO es
# ruido: con 20 % de outliers el radio inicial se desvía ~8 px y su MAD sigue
# en ~0.7 px; una banda de 3*MAD no acepta nada (medido).
CUANTIL_BANDA_INICIAL = 0.90

# Factor de reducción de la banda por iteración (adimensional).
FACTOR_REDUCCION_BANDA = 0.6

# Factor de conversión MAD -> sigma para una distribución normal.
FACTOR_MAD_A_SIGMA = 1.4826

# Piso de la banda expresado en sigmas: la banda nunca baja de 2*sigma, para
# no descartar inliers reales por debajo del ruido del sensor.
PISO_EN_SIGMAS = 2.0

# Fracción mínima de supervivientes respecto a puntos_totales por debajo de la
# cual se detiene la poda (equivale a Circulo2.m:18).
FRACCION_MINIMA_SUPERVIVIENTES = 0.2

# Piso mínimo de la banda, en ULPs de la extensión del conjunto. Sin él, con
# datos exactos el MAD vale 0, el piso vale 0 y la banda se cierra hasta
# rechazar puntos limpios (medido: retenía 332 de 500). Es el mismo instrumento
# que `geometria._piso_de_ruido`, con otra unidad: allí el piso es una fracción
# de la extensión (`RUIDO_RELATIVO`), aquí unos pocos ulps.
ULPS_DE_RUIDO = 16


def _sigma_robusto(residuales: np.ndarray) -> float:
    """Sigma estimada por MAD sobre el conjunto de residuales que se le pase.

    Debe llamarse con los residuales de TODOS los puntos elegibles, no con los
    de los aceptados: el subconjunto aceptado está truncado por la propia banda
    y subestima el ruido, lo que cerraría la banda vuelta tras vuelta.
    """
    mediana = float(np.median(residuales))
    mad = float(np.median(np.abs(residuales - mediana)))
    return FACTOR_MAD_A_SIGMA * mad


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


def circulo_robusto(
    puntos_iniciales: np.ndarray, puntos_totales: np.ndarray
) -> tuple[float, float, float, np.ndarray, float]:
    """Ajuste robusto de círculo por poda iterativa por banda relativa.

    Equivalente a `Circulo2(puntos0, puntos1)`: el primer ajuste se hace sobre
    `puntos_iniciales` (subconjunto ya filtrado) y la poda se aplica sobre
    `puntos_totales` (todos los bordes). La banda se deriva del dato: cuantil
    0.90 de los residuales del ajuste inicial, reducida por 0.6 en cada vuelta
    con piso en 2*sigma (sigma = 1.4826*MAD). Los rechazos son monótonos.

    Parameters:
        puntos_iniciales (numpy.ndarray): Matriz (K, 2) ya filtrada por el
            anillo de tolerancia; hace el primer ajuste.
        puntos_totales (numpy.ndarray): Matriz (N, 2) con todos los bordes; se
            poda en cada vuelta.

    Returns:
        (x, y, r, puntos_aceptados, pv): centro, radio, copia (M, 2) de las
        filas aceptadas de `puntos_totales`, y pico a valle del residual.

    Raises:
        ValueError: si `puntos_iniciales` tiene menos de 3 puntos, si en algún
            momento los aceptados quedan por debajo de 3, o si `circulo_mc`
            falla.
    """
    puntos_totales = np.asarray(puntos_totales, dtype=float)
    if puntos_totales.ndim != 2 or puntos_totales.shape[1] != 2:
        raise ValueError(
            "circulo_robusto: puntos_totales debe tener forma (N, 2)"
        )

    # Primer ajuste sobre el subconjunto filtrado (circulo_mc valida y puede
    # lanzar TypeError/ValueError).
    x, y, r = circulo_mc(puntos_iniciales)

    n_total = puntos_totales.shape[0]

    def residuales_firmados(cx: float, cy: float, cr: float) -> np.ndarray:
        return np.hypot(puntos_totales[:, 0] - cx, puntos_totales[:, 1] - cy) - cr

    def residuales_abs(cx: float, cy: float, cr: float) -> np.ndarray:
        return np.abs(residuales_firmados(cx, cy, cr))

    res0 = residuales_abs(x, y, r)
    sigma0 = _sigma_robusto(residuales_firmados(x, y, r))
    # La banda inicial no puede ser más fina que el piso: el cuantil 0.90 de un
    # error gaussiano vale ~1.64 sigma y recortaría la cola limpia antes de que
    # la primera vuelta pudiera aceptarla (medido: retenía 450 de 500 con datos
    # casi exactos).
    banda = max(
        float(np.quantile(res0, CUANTIL_BANDA_INICIAL)),
        PISO_EN_SIGMAS * sigma0,
    )

    eligible = np.ones(n_total, dtype=bool)
    aceptados_actuales = puntos_totales.copy()

    # El piso nunca baja de unos pocos ULPs de la extensión del conjunto: con
    # datos exactos el ruido medido es 0 y una banda de 0 px rechazaría puntos
    # válidos por error de redondeo.
    extension = float(np.max(np.ptp(puntos_totales, axis=0)))
    piso_minimo = ULPS_DE_RUIDO * float(np.spacing(max(extension, 1.0)))
    banda = max(banda, piso_minimo)

    for _ in range(MAX_ITERACIONES):
        res = residuales_abs(x, y, r)
        nueva_eligible = eligible & (res <= banda)
        pts_nuevos = puntos_totales[nueva_eligible]

        if pts_nuevos.shape[0] < 3:
            raise ValueError(
                "circulo_robusto: quedan menos de 3 puntos aceptados; no hay "
                "círculo determinable"
            )

        if pts_nuevos.shape[0] < FRACCION_MINIMA_SUPERVIVIENTES * n_total:
            # Se detiene sin refitar: se devuelve lo último aceptado.
            break

        x_nuevo, y_nuevo, r_nuevo = circulo_mc(pts_nuevos)

        # Sigma sobre los residuales de TODOS los puntos (no de los aceptados),
        # medido con el ajuste nuevo.
        # Residual FIRMADO: el MAD de los valores absolutos mide la mitad de la
        # dispersión de un error centrado y subestimaría sigma (y con él el piso).
        sigma = _sigma_robusto(residuales_firmados(x_nuevo, y_nuevo, r_nuevo))
        piso = max(PISO_EN_SIGMAS * sigma, piso_minimo)

        # Actualizar estado. `banda_aplicada` es la que filtró esta vuelta: si ya
        # estaba en el piso, la próxima no podría filtrar más fino y se corta.
        banda_aplicada = banda
        x, y, r = x_nuevo, y_nuevo, r_nuevo
        eligible = nueva_eligible
        aceptados_actuales = pts_nuevos
        banda = max(banda * FACTOR_REDUCCION_BANDA, piso)

        if banda_aplicada <= piso:
            break

    res_final = np.abs(
        np.hypot(aceptados_actuales[:, 0] - x, aceptados_actuales[:, 1] - y) - r
    )
    pv = float(np.max(res_final) - np.min(res_final))

    return (
        float(x),
        float(y),
        float(r),
        np.array(aceptados_actuales, dtype=float).copy(),
        pv,
    )