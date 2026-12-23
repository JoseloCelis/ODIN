"""Transformada de Hough para rectas (etapa ⑩, migrada de `houghLines.m`).

Funciones puras: NumPy (procesamiento, no UI). Sin gi, Gtk, Gdk, Adw ni
cairo.

Funciones activas:
    - acumulador_lineas(puntos, imagen)
    - candidatas_lineas(puntos, imagen, percent, max_dist_px)
    - reducir_candidatas(candidatas, sigma)
    - hough_lineas(puntos, imagen, percent, max_dist_px)

Contrato (spec migracion-lineas-geometria, S1):
    - theta en [-pi/2, pi/2] en paso pi/360 (361 valores).
    - rho cuantizado a 0.5 px en [-diag_len, diag_len], con
      diag_len = ceil(hypot(alto, ancho)).
    - cada candidata expone DOS métricas:
        * `conteos`: conteo de picos agrupados (el `p` del original,
          `houghLines.m:92,105`); es el criterio de selección;
        * `masas`: masa del acumulador sumada sobre las celdas del grupo
          (información de fuerza de evidencia).
      Además se expone `desviaciones`, la desviación estándar muestral de rho
      entre los picos del grupo, que alimenta `sigma`.
    - antes de seleccionar, las candidatas se fusionan con `reducir_candidatas`
      y `sigma = min(2.7 * max(desviaciones), MAX_SIGMA_FUSION)` (techo añadido;
      el original usa `houghLines.m:114` sin cota).
    - `hough_lineas` devuelve la candidata con mayor **masa** de votos; ante
      empate, la de más picos agrupados.
    - rechaza `percent` fuera de [0.6, 0.9] y `max_dist_px` menor a 30.

Diferencias deliberadas con `houghLines.m`:
    - el original cuantiza rho a 1 px (`rhos = linspace(-diag_len, diag_len,
      diag_len*2)`); S1 fija 0.5 px, que es el `rhos1` comentado del archivo.
    - el guard original `percent < 0.6 && percent > 0.9` nunca se cumple; S1
      exige rechazar fuera de [0.6, 0.9] y se implementa así.
    - no se migra `dibuja` (gráfica de MATLAB).
    - `reduce` no existe como archivo en `CodigoMatlab/`; es una función anidada
      de `houghLines.m`. Se reconstruyó la fusión por proximidad de rho según
      S1: el original ordena por `p` y compara
      `abs(abs(rho_i) - abs(rho_{i-1}))`, mientras que su línea comentada
      ordena por rho, que es el criterio implementado aquí.
    - el ángulo medio usa `arctan2` sobre las medias de seno y coseno;
      `meanAngles` del original es equivalente en [-pi/2, pi/2] y su rama
      degenerada no se reproduce.
    - **pico = máximo local del acumulador** (no toda celda >= umbral, como en
      `houghLines.m:55-57`), el grupo exige rho y theta cercanos (el original
      agrupa solo por rho, `houghLines.m:76`), la dirección del grupo es la
      del pico más votado (no `meanAngles` de direcciones ajenas), y se
      rechazan las candidatas con dispersión angular > `MAX_DESV_THETA` o de
      rho > `MAX_DESV_RHO` (el original no limita la dispersión de rho y una
      colina de ruido horizontal gana por conteo sin ser recta). La selección
      es por masa de votos, no por conteo de picos. Con un trazo ancho el
      criterio del original inventa una recta: en Imag0000.bmp devolvía
      theta 8,20° con desviación 2004,6 px. Decisión del usuario, 2026-12-14:
      no conservar la fidelidad al original aquí.
"""

from dataclasses import dataclass

import numpy as np

# Paso angular del acumulador: theta en [-pi/2, pi/2] con 361 valores.
PASO_THETA = np.pi / 360.0
NUM_THETAS = 361

# Cuantización de rho: 0.5 px por bin.
PASO_RHO = 0.5

# Puntos por bloque de la votación del acumulador (issue #221): acota el pico
# de memoria de la etapa ⑪ — con todos los puntos a la vez, dos matrices
# (N, 361) llegaban a ≈3,95 GiB con 733.393 bordes (OOM / swap en WSL).
BLOQUE_PUNTOS = 32_768

# Guardas de la spec S1, espejo de los umbrales del original.
PERCENT_MIN = 0.6
PERCENT_MAX = 0.9
MAX_DIST_PX_MIN = 30.0

# Factor de la fusión `reduce` del original (`sigma = 2.7 * max(DesvStd)`).
FACTOR_SIGMA = 2.7

# --- Divergencia deliberada con `houghLines.m` (decisión del usuario, 2026-12-14) ---
# El original toma como «pico» toda celda >= percent*max (`houghLines.m:55-57`),
# agrupa solo por rho (`houghLines.m:76`) y promedia después ángulos distintos
# (`meanAngles`). Con un trazo ancho eso produce una candidata inventada (en
# Imag0000.bmp: theta 8,20°, desviación 2004,6 px). Aquí pico = máximo local,
# el grupo exige rho Y theta cercanos, la dirección del grupo es la del pico
# más votado (nunca un promedio de direcciones ajenas) y se rechazan las
# candidatas con demasiada dispersión angular (falla cerrado).
# Máxima separación angular entre picos de un mismo grupo (2°).
TOL_AGRUPACION_THETA = np.pi / 90.0
# Dispersión angular máxima de una candidata; por encima se rechaza (10°).
MAX_DESV_THETA = np.pi / 18.0
# Dispersión máxima de rho dentro de una candidata (20 px). El original no la
# limita: una colina del acumulador (p. ej. todo el ruido horizontal de la
# escena encadenado en theta = -90°) junta picos a lo largo de cientos de px de
# rho y gana por conteo sin ser una recta. Falla cerrado.
MAX_DESV_RHO = 20.0
# Techo de `sigma` en la fusión: el original usa 2.7*max(desv), que con una
# candidata inventada de desv 2004,6 px valía 5413 px y fundía todo el
# acumulador en una sola recta.
MAX_SIGMA_FUSION = 60.0


@dataclass(frozen=True, slots=True)
class CandidatasLineas:
    """Picos agrupados del acumulador, ordenados por candidata.

    Contenedor inmutable de las candidatas devueltas por `candidatas_lineas`
    y de las fusionadas por `reducir_candidatas`.

    Atributos:
        rhos (numpy.ndarray): Rho medio de cada candidata.
        thetas (numpy.ndarray): Theta medio (dirección) de cada candidata.
        conteos (numpy.ndarray): Conteo de picos agrupados de cada candidata
            (el `p` del original; criterio de selección).
        masas (numpy.ndarray): Masa del acumulador sumada sobre las celdas del
            grupo (fuerza de evidencia).
        desviaciones (numpy.ndarray): Desviación estándar muestral (N-1) de rho
            entre los picos del grupo; 0.0 si el grupo tiene un pico.
    """

    rhos: np.ndarray
    thetas: np.ndarray
    conteos: np.ndarray
    masas: np.ndarray
    desviaciones: np.ndarray


def _validar_puntos(puntos: np.ndarray) -> np.ndarray:
    """Devuelve los puntos como matriz `(N, 2)` de valores finitos."""
    arr = np.asarray(puntos, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError("hough_lineas:: puntos debe ser un arreglo (N, 2)")
    if not np.isfinite(arr).all():
        raise ValueError("hough_lineas:: los puntos deben ser finitos")
    return arr


def _dimensiones(imagen: np.ndarray) -> tuple[int, int]:
    """Devuelve `(alto, ancho)`; el modelo solo usa la forma de la imagen."""
    arr = np.asarray(imagen)
    if arr.ndim != 2:
        raise ValueError("hough_lineas:: imagen debe ser una matriz 2D")
    return int(arr.shape[0]), int(arr.shape[1])


def _validar_parametros(percent: float, max_dist_px: float) -> tuple[float, float]:
    """Validación de las guardas de S1: percent en [0.6, 0.9] y dist >= 30."""
    percent = float(percent)
    max_dist_px = float(max_dist_px)
    if not np.isfinite(percent) or percent < PERCENT_MIN or percent > PERCENT_MAX:
        raise ValueError("hough_lineas:: percent debe estar entre 0.6 y 0.9")
    if not np.isfinite(max_dist_px) or max_dist_px < MAX_DIST_PX_MIN:
        raise ValueError("hough_lineas:: max_dist_px debe ser mayor o igual a 30 px")
    return percent, max_dist_px


def _delta_angular(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Diferencia angular mínima entre ángulos de recta (período pi), en rad."""
    d = np.abs(np.asarray(a, dtype=float) - np.asarray(b, dtype=float))
    return np.minimum(d, np.pi - d)


def _delta_angular_escalar(a: float, b: float) -> float:
    """Igual que `_delta_angular`, pero devuelve un `float` de Python.

    `float()` sobre un array de tamaño uno no es portable: en versiones de
    numpy anteriores a 1.25 lanza `TypeError`, así que la comparación escalar
    del bucle no puede pasar por la versión vectorizada.
    """
    d = abs(float(a) - float(b))
    return d if d <= np.pi - d else np.pi - d


def _maximos_locales(acumulador: np.ndarray) -> np.ndarray:
    """Máscara booleana de las celdas >= que sus 8 vecinas (máximo local)."""
    alto, ancho = acumulador.shape
    pad = np.zeros((alto + 2, ancho + 2), dtype=acumulador.dtype)
    pad[1:-1, 1:-1] = acumulador
    es_maximo = np.ones(acumulador.shape, dtype=bool)
    for df in range(3):
        for dc in range(3):
            if df == 1 and dc == 1:
                continue
            es_maximo &= acumulador >= pad[df:df + alto, dc:dc + ancho]
    return es_maximo


def _dispersion_angular(thetas: np.ndarray) -> float:
    """Desviación estándar circular de ángulos de recta (período pi), en rad."""
    z = np.exp(2j * np.asarray(thetas, dtype=float))
    r = min(float(np.abs(z.mean())), 1.0)
    if r <= 0.0:
        return np.pi / 2.0
    return float(0.5 * np.sqrt(-2.0 * np.log(r)))


def _validar_pesos(pesos: np.ndarray | None, n: int) -> np.ndarray | None:
    """Valida pesos por punto: vector `(N,)` finito y no negativo."""
    if pesos is None:
        return None
    arr = np.asarray(pesos, dtype=float)
    if arr.ndim != 1 or arr.shape[0] != n:
        raise ValueError("hough_lineas:: pesos debe tener forma (N,)")
    if not np.isfinite(arr).all() or np.any(arr < 0.0):
        raise ValueError("hough_lineas:: pesos debe ser finito y no negativo")
    return arr


def acumulador_lineas(
    puntos: np.ndarray,
    imagen: np.ndarray,
    pesos: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Construye el acumulador de Hough en el espacio (rho, theta).

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`
            de los puntos de borde.
        imagen (numpy.ndarray): Imagen 2D; solo se usa su forma para acotar
            el rango de rho con la diagonal.
        pesos (numpy.ndarray | None): Vector `(N,)` con la magnitud/NMS de cada
            punto. Si se da, cada voto pesa `pesos[i]` y el acumulador es float;
            si se omite, cada voto pesa 1 y el acumulador es entero (contrato
            histórico).

    Retorna:
        acumulador (numpy.ndarray): Matriz `(4 * diag_len + 1, 361)` con los
            votos por cada `(rho, theta)`; entera sin `pesos`, float con ellos.
        rhos (numpy.ndarray): Valores de rho de cada fila, de `-diag_len` a
            `diag_len` en paso de 0.5 px.
        thetas (numpy.ndarray): Valores de theta de cada columna, de `-pi/2` a
            `pi/2` en paso de `pi/360`.
    """
    puntos = _validar_puntos(puntos)
    pesos = _validar_pesos(pesos, puntos.shape[0])
    alto, ancho = _dimensiones(imagen)
    diag_len = int(np.ceil(np.hypot(ancho, alto)))
    num_rho = 4 * diag_len + 1
    rhos = -diag_len + PASO_RHO * np.arange(num_rho, dtype=float)
    thetas = np.linspace(-np.pi / 2.0, np.pi / 2.0, NUM_THETAS)
    tipo = np.float64 if pesos is not None else np.int64
    acumulador = np.zeros((num_rho, NUM_THETAS), dtype=tipo)

    if puntos.shape[0] == 0:
        return acumulador, rhos, thetas

    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    x = puntos[:, 0]
    y = puntos[:, 1]

    # Votación por bloques (issue #221): cada punto emite un voto por cada
    # theta, pero procesando BLOQUE_PUNTOS puntos por bloque se reutiliza el mismo
    # acumulador con np.add.at en el mismo orden de votos, así que el
    # resultado es idéntico y el pico de memoria queda en ≈180 MiB en vez de
    # ≈3,95 GiB. Los temporales se escriben in place para que el pico por
    # bloque no supere dos matrices (bloque, 361).
    indice_theta = np.arange(NUM_THETAS)
    for inicio in range(0, x.size, BLOQUE_PUNTOS):
        bloque_x = x[inicio:inicio + BLOQUE_PUNTOS]
        bloque_y = y[inicio:inicio + BLOQUE_PUNTOS]
        rho_real = np.empty((bloque_x.size, NUM_THETAS), dtype=float)
        np.multiply(bloque_x[:, None], cos_t, out=rho_real)
        rho_real += bloque_y[:, None] * sin_t
        rho_real /= PASO_RHO
        np.rint(rho_real, out=rho_real)
        idx_rho = rho_real.astype(np.int64)
        idx_rho += 2 * diag_len
        np.clip(idx_rho, 0, num_rho - 1, out=idx_rho)
        idx_theta = np.broadcast_to(indice_theta, idx_rho.shape)
        if pesos is None:
            np.add.at(acumulador, (idx_rho, idx_theta), 1)
        else:
            bloque_pesos = pesos[inicio:inicio + BLOQUE_PUNTOS]
            valores = np.broadcast_to(bloque_pesos[:, None], idx_rho.shape)
            np.add.at(acumulador, (idx_rho, idx_theta), valores)
        # Libera el bloque antes del siguiente: evita que los temporales de
        # dos bloques convivan y eleven el pico.
        del rho_real, idx_rho

    return acumulador, rhos, thetas


def candidatas_lineas(
    puntos: np.ndarray,
    imagen: np.ndarray,
    percent: float = PERCENT_MIN,
    max_dist_px: float = MAX_DIST_PX_MIN,
    pesos: np.ndarray | None = None,
) -> CandidatasLineas:
    """Agrupa los picos del acumulador y devuelve las candidatas coherentes.

    Divergencia deliberada con `houghLines.m` (decisión del usuario,
    2026-12-14): un **pico** es un máximo local del acumulador (no toda celda
    sobre el umbral), y dos picos forman el mismo grupo cuando distan en rho
    menos o igual a `max_dist_px` **y** en theta menos o igual a
    `TOL_AGRUPACION_THETA`. La dirección de un grupo es la del pico con más
    votos, nunca un promedio de direcciones distintas, y los grupos con
    dispersión angular mayor a `MAX_DESV_THETA` se rechazan (falla cerrado).

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        imagen (numpy.ndarray): Imagen 2D; solo se usa su forma.
        percent (float): Fracción del máximo del acumulador que actúa como
            umbral de pico; debe estar en [0.6, 0.9].
        max_dist_px (float): Distancia máxima en rho px para agrupar picos;
            debe ser mayor o igual a 30.

    Retorna:
        candidatas (CandidatasLineas): Las candidatas agrupadas, con los
            arrays `rhos`, `thetas`, `conteos`, `masas` y `desviaciones`.
    """
    percent, max_dist_px = _validar_parametros(percent, max_dist_px)
    if pesos is None:
        acumulador, rhos, thetas = acumulador_lineas(puntos, imagen)
        tipo_masa = np.int64
    else:
        acumulador, rhos, thetas = acumulador_lineas(puntos, imagen, pesos=pesos)
        tipo_masa = np.float64

    vacio = CandidatasLineas(
        rhos=np.empty(0, dtype=float),
        thetas=np.empty(0, dtype=float),
        conteos=np.empty(0, dtype=np.int64),
        masas=np.empty(0, dtype=tipo_masa),
        desviaciones=np.empty(0, dtype=float),
    )
    maximo = float(acumulador.max())
    if maximo == 0.0:
        return vacio

    umbral = maximo * percent
    picos = _maximos_locales(acumulador) & (acumulador >= umbral)
    filas, columnas = np.nonzero(picos)
    if filas.size == 0:
        return vacio

    # Orden por rho creciente y, dentro de cada rho, por theta creciente.
    orden = np.lexsort((columnas, filas))
    filas = filas[orden]
    columnas = columnas[orden]
    rhos_pico = rhos[filas]
    thetas_pico = thetas[columnas]
    votos_pico = acumulador[filas, columnas]

    cortes = np.flatnonzero(
        (np.diff(rhos_pico) > max_dist_px)
        | (_delta_angular(thetas_pico[1:], thetas_pico[:-1]) > TOL_AGRUPACION_THETA)
    ) + 1
    grupos = np.split(np.arange(filas.size), cortes)

    rhos_c = []
    thetas_c = []
    conteo_c = []
    masa_c = []
    desviaciones = []
    for grupo in grupos:
        desv_rho = (
            0.0 if grupo.size == 1 else float(np.std(rhos_pico[grupo], ddof=1))
        )
        if desv_rho > MAX_DESV_RHO:
            continue  # falla cerrado: el grupo se extiende demasiado en rho
        if _dispersion_angular(thetas_pico[grupo]) > MAX_DESV_THETA:
            continue  # falla cerrado: el grupo mezcla direcciones ajenas
        rhos_c.append(float(rhos_pico[grupo].mean()))
        # Dirección del pico más votado del grupo, no la media angular.
        thetas_c.append(float(thetas_pico[grupo][int(np.argmax(votos_pico[grupo]))]))
        conteo_c.append(int(grupo.size))
        if pesos is None:
            masa_c.append(int(votos_pico[grupo].sum()))
        else:
            masa_c.append(float(votos_pico[grupo].sum()))
        desviaciones.append(desv_rho)

    if not rhos_c:
        return vacio
    return CandidatasLineas(
        rhos=np.asarray(rhos_c, dtype=float),
        thetas=np.asarray(thetas_c, dtype=float),
        conteos=np.asarray(conteo_c, dtype=np.int64),
        masas=np.asarray(masa_c, dtype=tipo_masa),
        desviaciones=np.asarray(desviaciones, dtype=float),
    )


def reducir_candidatas(candidatas: CandidatasLineas, sigma: float) -> CandidatasLineas:
    """Fusiona candidatas cercanas en rho **y** en theta.

    Divergencia deliberada con `houghLines.m` (decisión del usuario,
    2026-12-14): el original fusiona solo por rho, así que candidatas de
    direcciones distintas se promedian en una recta que no existe. Aquí se
    fusionan las consecutivas (ordenadas por rho) cuya diferencia de rho no
    supera `sigma` **y** cuya diferencia angular no supera
    `TOL_AGRUPACION_THETA`; la dirección del grupo fusionado es la de la
    candidata de mayor masa, no la media angular.

    Parámetros:
        candidatas (CandidatasLineas): Candidatas tal como las devuelve
            `candidatas_lineas`.
        sigma (float): Distancia máxima de fusión en rho; en el pipeline es
            `min(2.7 * max(candidatas.desviaciones), MAX_SIGMA_FUSION)`.

    Retorna:
        Un nuevo `CandidatasLineas` fusionado. La desviación de un grupo de una
        sola candidata se conserva; la de un grupo fusionado es la desviación
        estándar muestral de las rho fusionadas.
    """
    rhos = np.asarray(candidatas.rhos, dtype=float)
    thetas = np.asarray(candidatas.thetas, dtype=float)
    conteo_picos = np.asarray(candidatas.conteos, dtype=np.int64)
    masas_originales = np.asarray(candidatas.masas)
    tipo_masa = (
        np.float64
        if np.issubdtype(masas_originales.dtype, np.floating)
        else np.int64
    )
    masa_votos = np.asarray(masas_originales, dtype=tipo_masa)
    desviaciones = np.asarray(candidatas.desviaciones, dtype=float)
    sigma = float(sigma)

    if rhos.size <= 1 or sigma < 0.0:
        return CandidatasLineas(
            rhos=rhos,
            thetas=thetas,
            conteos=conteo_picos,
            masas=masa_votos,
            desviaciones=desviaciones,
        )

    orden = np.argsort(rhos, kind="stable")
    rhos = rhos[orden]
    thetas = thetas[orden]
    conteo_picos = conteo_picos[orden]
    masa_votos = masa_votos[orden]
    desviaciones = desviaciones[orden]

    cortes = np.flatnonzero(
        (np.diff(rhos) > sigma)
        | (_delta_angular(thetas[1:], thetas[:-1]) > TOL_AGRUPACION_THETA)
    ) + 1
    grupos = np.split(np.arange(rhos.size), cortes)

    rhos_r = np.empty(len(grupos), dtype=float)
    thetas_r = np.empty(len(grupos), dtype=float)
    conteo_r = np.empty(len(grupos), dtype=np.int64)
    masa_r = np.empty(len(grupos), dtype=tipo_masa)
    desviaciones_r = np.empty(len(grupos), dtype=float)
    for i, grupo in enumerate(grupos):
        rhos_r[i] = rhos[grupo].mean()
        # Dirección de la candidata más votada del grupo, no la media angular.
        thetas_r[i] = thetas[grupo][int(np.argmax(masa_votos[grupo]))]
        conteo_r[i] = int(conteo_picos[grupo].sum())
        if tipo_masa is np.int64:
            masa_r[i] = int(masa_votos[grupo].sum())
        else:
            masa_r[i] = float(masa_votos[grupo].sum())
        desviaciones_r[i] = (
            float(desviaciones[grupo][0])
            if grupo.size == 1
            else float(np.std(rhos[grupo], ddof=1))
        )

    return CandidatasLineas(
        rhos=rhos_r,
        thetas=thetas_r,
        conteos=conteo_r,
        masas=masa_r,
        desviaciones=desviaciones_r,
    )


def direcciones_candidatas(
    puntos: np.ndarray,
    imagen: np.ndarray,
    percent: float = PERCENT_MIN,
    max_dist_px: float = MAX_DIST_PX_MIN,
    max_direcciones: int = 3,
    separacion_min: float = np.pi / 12.0,
    pesos: np.ndarray | None = None,
) -> list[tuple[float, float, int, int | float, float]]:
    """Las mejores candidatas con direcciones mutuamente separadas, por masa.

    La dirección del trazo no siempre es la estructura dominante del Hough: en
    Imag0000.bmp los bordes horizontales de la escena superan en masa a las
    orillas verticales del trazo. Por eso el llamador puede probar varias
    direcciones (p. ej. hasta que el contraste de la franja elija una) en vez
    de quedarse solo con la de mayor masa.

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        imagen (numpy.ndarray): Imagen 2D; solo se usa su forma.
        percent (float): Fracción del máximo del acumulador; en [0.6, 0.9].
        max_dist_px (float): Distancia máxima de agrupación; mayor o igual a 30.
        max_direcciones (int): Máximo de direcciones devueltas.
        separacion_min (float): Separación angular mínima entre dos direcciones
            devueltas (por defecto 15°); las candidatas más cercanas en theta se
            descartan en favor de la de mayor masa.

    Retorna:
        Lista de tuplas `(rho, theta, conteo_picos, masa_votos, desviacion)`,
        ordenadas por masa descendente. Vacía si no hay candidatas.
    """
    if pesos is None:
        candidatas = candidatas_lineas(puntos, imagen, percent, max_dist_px)
    else:
        candidatas = candidatas_lineas(
            puntos, imagen, percent, max_dist_px, pesos=pesos
        )
    if candidatas.rhos.size == 0:
        return []

    sigma = min(FACTOR_SIGMA * float(candidatas.desviaciones.max()), MAX_SIGMA_FUSION)
    fusionadas = reducir_candidatas(candidatas, sigma)

    orden = np.argsort(-fusionadas.masas, kind="stable")
    resultado: list[tuple[float, float, int, int | float, float]] = []
    masa_es_float = np.issubdtype(fusionadas.masas.dtype, np.floating)
    for i in orden.tolist():
        theta = float(fusionadas.thetas[i])
        if any(
            _delta_angular_escalar(theta, t) < separacion_min
            for _, t, _, _, _ in resultado
        ):
            continue
        masa = (
            float(fusionadas.masas[i])
            if masa_es_float
            else int(fusionadas.masas[i])
        )
        resultado.append(
            (
                float(fusionadas.rhos[i]),
                theta,
                int(fusionadas.conteos[i]),
                masa,
                float(fusionadas.desviaciones[i]),
            )
        )
        if len(resultado) >= max_direcciones:
            break
    return resultado


def hough_lineas(
    puntos: np.ndarray,
    imagen: np.ndarray,
    percent: float = PERCENT_MIN,
    max_dist_px: float = MAX_DIST_PX_MIN,
    pesos: np.ndarray | None = None,
) -> tuple[float, float, int, int | float, float] | None:
    """Devuelve la recta candidata con mayor masa de votos.

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        imagen (numpy.ndarray): Imagen 2D; solo se usa su forma.
        percent (float): Fracción del máximo del acumulador; en [0.6, 0.9].
        max_dist_px (float): Distancia máxima de agrupación; mayor o igual a
            30.

    Retorna:
        `(rho, theta, conteo_picos, masa_votos, desviacion)` de la candidata
        con mayor masa de votos; en empate, la de más picos agrupados. `None`
        si no hay puntos o ninguna celda supera el umbral.
    """
    if pesos is None:
        candidatas = candidatas_lineas(puntos, imagen, percent, max_dist_px)
    else:
        candidatas = candidatas_lineas(
            puntos, imagen, percent, max_dist_px, pesos=pesos
        )
    if candidatas.rhos.size == 0:
        return None

    # Techo de sigma (d divergencia con el original): sin cota, una candidata
    # inventada de desviación grande funde todo el acumulador en una recta.
    sigma = min(FACTOR_SIGMA * float(candidatas.desviaciones.max()), MAX_SIGMA_FUSION)
    fusionadas = reducir_candidatas(candidatas, sigma)

    # Clave primaria: mayor masa (votos del grupo); desempate: más picos.
    # Con picos = máximos locales el conteo ya no discrimina (el ruido fino
    # produce muchos máximos débiles); la masa concentra la evidencia real.
    orden = np.lexsort((-fusionadas.conteos, -fusionadas.masas))
    indice = int(orden[0])

    masa = (
        float(fusionadas.masas[indice])
        if np.issubdtype(fusionadas.masas.dtype, np.floating)
        else int(fusionadas.masas[indice])
    )
    return (
        float(fusionadas.rhos[indice]),
        float(fusionadas.thetas[indice]),
        int(fusionadas.conteos[indice]),
        masa,
        float(fusionadas.desviaciones[indice]),
    )
