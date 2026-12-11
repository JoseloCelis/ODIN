"""Transformada de Hough y barrido de radios (etapa ⑦).

Funciones puras: NumPy + SciPy (procesamiento, no UI). Sin gi, Gtk, Gdk,
Adw ni cairo.

Funciones activas (en producción):
    - hough_circles_vectorizado(im_binary, r, thres, dist)
    - mejor_centro(x0, y0, acumulador)
    - estimar_radio(im_binary, r_min, r_max, paso, thres, dist,
                    separacion_px, indices)
    - estimar_radio_dominante(im_binary, r0, fraccion_min,
                              paso_grueso_rel, candidatos, paso_fino,
                              thres, dist, cronometro)
"""

from contextlib import nullcontext

import numpy as np
from typing import Any
from scipy.ndimage import maximum_filter

# Umbral de ambigüedad del barrido de radios (spec hough-circles, R5): si el
# segundo candidato supera esta fracción del primero, la detección se reporta
# como ambigua en lugar de presentarse como certera.
#
# Bajado de 0,8 a 0,5 con medición (S15 de fase3-salida, 2026-12-03): los cinco
# anillos reales medidos de `Imagenes_círculo_DICLECI/` dan 0,159–0,207, mientras
# el arco `1.575_9` da **0,727** y con 0,8 pasaba raspando. Ahí el perfil radial
# del gradiente es plano (−0,9 % sobre la mediana, sin máximo local en
# r∈[40,600]) mientras los anillos reales dan +38 % y +41 %: no hay círculo que
# medir, y sin embargo se reportaba r = 151,5 px. El umbral queda entre los dos
# regímenes medidos, con 2,4x de margen sobre el real más alto.
UMBRAL_AMBIGUEDAD = 0.5

# Separación mínima, en píxeles, para considerar que dos radios son candidatos
# distintos y no el mismo pico repartido entre radios vecinos.
SEPARACION_AMBIGUEDAD_PX = 6.0


def _validar_thres_y_dist(thres: float, dist: float) -> None:
    """Contrato de `hough_circles_vectorizado`, compartido con el barrido.

    `thres` y `dist` no intervienen en el voto —sólo filtran picos—, pero
    validarlos es parte del contrato: el barrido los validaba de rebote al
    llamar a `hough_circles_vectorizado`, y esa comprobación no se pierde
    cuando el barrido deja de pedirle los picos (#191).
    """
    if dist < 10:
        raise ValueError("HOUGHCIRCLE:: dist debe ser mayor o igual a 10 px")

    if thres < 0.5:
        raise ValueError("HOUGHCIRCLE:: thres debe ser mayor o igual a 0.5")


def _etapa(cronometro: Any | None, nombre: str) -> Any:
    """Etapa del cronómetro, o un bloque neutro cuando no hay cronómetro.

    El cronómetro entra por pato —sólo se le pide `.etapa(nombre)` como
    manejador de contexto— porque `models/` no importa `utils/` (AGENTS.md
    §6.1). Así el desglose de la etapa ⑦ lo informa el mismo
    `CronometroEtapas` del controlador sin acoplar el modelo a la
    instrumentación.
    """
    if cronometro is None:
        return nullcontext()
    return cronometro.etapa(nombre)


def _indices_borde(im_binary: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Índices `(y, x)` de los píxeles de borde, en orden de barrido.

    El barrido de radios lo calcula UNA vez y lo reutiliza en cada radio: el
    conjunto de bordes no cambia con el radio, y recalcularlo en cada paso
    recorría la imagen completa ~80 veces por corrida (#191).

    El par vale para la imagen de la que se obtuvo y para ninguna otra: pasa
    los de `im_binary` tal cual, sin recortar, reescalar ni reordenar.
    """
    return np.nonzero(im_binary)


def _acumulador(
    im_binary: np.ndarray,
    r: float,
    indices: tuple[np.ndarray, np.ndarray] | None = None,
) -> np.ndarray:
    """Acumulador de votos del radio `r`, de tamaño completo de la imagen.

    Única fuente del voto de Hough: la usan `hough_circles_vectorizado` (que
    además busca los picos) y el barrido de radios (que sólo necesita el
    máximo). Tener dos copias de esta cuenta sería tener dos verdades sobre la
    misma matemática.

    `indices` es el caché de `_indices_borde(im_binary)` para esa misma
    imagen: si viene de otra —recortada, reescalada o con otro umbral— los
    picos son silenciosamente falsos. Pasarlo sólo si es el mismo arreglo.

    `im_binary` debe ser booleana ya; el llamador la normaliza una vez para no
    copiar 15 Mpx en cada uno de los ~80 pasos del barrido.
    """
    if im_binary.size == 0:
        return np.zeros(im_binary.shape, dtype=int)

    num_row, num_col = im_binary.shape
    if indices is None:
        indices = _indices_borde(im_binary)
    y_index, x_index = indices

    theta = np.deg2rad(np.arange(0, 360))
    cos_t = np.cos(theta)
    sin_t = np.sin(theta)

    a = np.round(x_index[:, None] - (r * cos_t)).astype(int)
    b = np.round(y_index[:, None] - (r * sin_t)).astype(int)

    valid_mask = (a >= 0) & (a < num_col) & (b >= 0) & (b < num_row)
    a_valid = a[valid_mask]
    b_valid = b[valid_mask]

    # `np.bincount` sobre el índice aplanado en vez de `np.add.at`: la suma de
    # votos enteros es conmutativa, así el acumulador sale idéntico, y la ufunc
    # sin buffer de `np.add.at` era el paso más caro del barrido (#191).
    # `b_valid` se reusa como buffer del índice aplanado en vez de crear un
    # tercer arreglo: es una copia local que nadie más lee, y con bordes densos
    # el temporal extra son cientos de MB de pico.
    lineales = b_valid
    lineales *= num_col
    lineales += a_valid
    conteo = np.bincount(lineales, minlength=num_row * num_col)
    # `np.bincount` siempre devuelve `int64`; `np.int_` sólo es de 64 bits en las
    # plataformas de 64 bits. Con `copy=False` ahí el molde no copia, y donde
    # `np.int_` es de 32 bits sí copia: el resultado es el mismo, el pico de
    # memoria no.
    return conteo.reshape(num_row, num_col).astype(np.int_, copy=False)


def _pico_maximo(
    im_binary: np.ndarray,
    r: float,
    indices: tuple[np.ndarray, np.ndarray] | None = None,
) -> int:
    """Votos del centro más votado para el radio `r`.

    El barrido de radios sólo consume este entero del acumulador. Buscar todos
    los picos —`maximum_filter` sobre 15 Mpx más la máscara de picos— y tirarlos
    era la mitad del costo de la etapa ⑦ (#191).
    """
    return int(_acumulador(im_binary, r, indices).max())


def hough_circles_vectorizado(im_binary: np.ndarray, r: float, thres: float = 0.5, dist: float = 20) -> tuple[np.ndarray, np.ndarray, int, np.ndarray]:
    """
    Detecta círculos en una imagen binaria de bordes usando la Transformada
    de Hough.

    Parámetros:
        im_binary (numpy.ndarray): Imagen binaria (mapa de bordes).
        r (int o float): Radio del círculo a detectar.
        thres (float): Umbral relativo al valor máximo del acumulador
            (0.5 a 1.0).
        dist (int): Distancia mínima entre centros de círculos detectados.

    Retorna:
        x0_detected (numpy.ndarray): Coordenadas X de los centros.
        y0_detected (numpy.ndarray): Coordenadas Y de los centros.
        n (int): Número de círculos detectados.
        accumulator (numpy.ndarray): Matriz de votación del espacio de Hough.
    """
    _validar_thres_y_dist(thres, dist)

    if r <= 0:
        raise ValueError("HOUGHCIRCLE:: el radio debe ser mayor que 0 px")

    # Asegurarnos de que sea una matriz booleana
    im_binary = np.asarray(im_binary, dtype=bool)

    # Entrada vacía: np.max no tiene identidad para tamaño cero (spec
    # hough-circles, R1.4). Se devuelve la salida vacía, como en la etapa 6.
    if im_binary.size == 0:
        vacio = np.empty(0, dtype=int)
        return vacio, vacio, 0, np.zeros(im_binary.shape, dtype=int)

    # 1-5. Acumulador de votos, construcción compartida con el barrido de
    # radios (misma cuenta, una sola fuente).
    accumulator = _acumulador(im_binary, r)

    # 6. Encontrar los picos locales (Reemplaza el bucle while de agrupación
    # de MATLAB)
    local_max = maximum_filter(accumulator, size=dist) == accumulator

    # 7. Aplicar el umbral (Threshold)
    threshold_value = np.max(accumulator) * thres

    # Un pico válido es un máximo local que supera el umbral y tiene votos > 0
    peak_mask = local_max & (accumulator >= threshold_value) & (accumulator > 0)

    # Extraer las coordenadas finales
    y0_detected, x0_detected = np.nonzero(peak_mask)
    n = len(y0_detected)

    return x0_detected, y0_detected, n, accumulator


def mejor_centro(x0: np.ndarray, y0: np.ndarray, acumulador: np.ndarray) -> tuple[int, int, int] | None:
    """Devuelve `(x, y, votos)` del pico con más votos, o `None` sin picos.

    `hough_circles_vectorizado` devuelve TODOS los picos, en orden de barrido
    de la imagen (no de votos). El llamador debe quedarse con uno solo: pasar
    el arreglo completo a `find_circle` rompe el broadcasting (spec
    hough-circles, R9).
    """
    x0 = np.asarray(x0)
    y0 = np.asarray(y0)

    if x0.size == 0 or y0.size == 0:
        return None

    votos = np.asarray(acumulador)[y0, x0]
    mejor = int(np.argmax(votos))

    return int(x0[mejor]), int(y0[mejor]), int(votos[mejor])


def estimar_radio(im_binary: np.ndarray, r_min: float, r_max: float, paso: float = 2.0, thres: float = 0.99, dist: float = 20,
                  separacion_px: float = SEPARACION_AMBIGUEDAD_PX,
                  indices: tuple[np.ndarray, np.ndarray] | None = None) -> tuple[float, int, float]:
    """Estima el radio dominante barriendo la banda `[r_min, r_max]`.

    Devuelve `(radio, pico, ambiguedad)`:

    - `radio`: el radio cuyo pico del acumulador es mayor (0.0 si no hay
      bordes).
    - `pico`: votos de ese radio.
    - `ambiguedad`: relación entre el segundo candidato y el primero. Los
      radios vecinos (a menos de `separacion_px`) no cuentan como candidatos
      distintos: son el mismo pico repartido por la discretización.

    La banda la deriva el llamador del recorte: `r0 = min(alto, ancho) / 2`
    y `[0.08 * r0, r0]` (spec hough-circles, R10.1).

    Limitación conocida: el pico bruto crece con el radio (más puntos de
    borde), así que un círculo grande domina a uno mucho más chico y la
    ambigüedad no se reporta. Ver `design.md` §3.4.
    """
    def _a_escalar(v: Any) -> float:
        a = np.asarray(v)
        return float(a.item() if a.size == 1 else v)
    r_min = _a_escalar(r_min)
    r_max = _a_escalar(r_max)
    paso = _a_escalar(paso)

    if not np.isfinite([r_min, r_max, paso]).all():
        raise ValueError("estimar_radio:: los límites y el paso deben ser finitos")
    if r_min <= 0:
        raise ValueError("estimar_radio:: r_min debe ser mayor que 0")
    if r_min > r_max:
        raise ValueError("estimar_radio:: r_min no puede superar a r_max")
    if paso <= 0:
        raise ValueError("estimar_radio:: el paso debe ser mayor que 0")

    im_binary = np.asarray(im_binary)
    if im_binary.size == 0 or not np.any(im_binary > 0):
        return 0.0, 0, 0.0

    # `thres` y `dist` no entran en el voto: sólo filtran picos, y el barrido
    # lee el máximo del acumulador. Se validan igual porque su contrato los
    # validaba al pasar por `hough_circles_vectorizado` (#191).
    _validar_thres_y_dist(thres, dist)

    im_binary = np.asarray(im_binary, dtype=bool)
    if indices is None:
        indices = _indices_borde(im_binary)

    radios = np.arange(r_min, r_max + paso * 0.5, paso)
    picos = np.array([
        _pico_maximo(im_binary, float(radio), indices)
        for radio in radios
    ])

    mejor = int(np.argmax(picos))
    if picos[mejor] <= 0:
        return 0.0, 0, 0.0

    pasos_separacion = max(1, int(round(separacion_px / paso)))
    otros = [p for j, p in enumerate(picos) if abs(j - mejor) >= pasos_separacion]
    segundo = max(otros) if otros else 0

    return float(radios[mejor]), int(picos[mejor]), float(segundo / picos[mejor])


def estimar_radio_dominante(im_binary: np.ndarray, r0: float, fraccion_min: float = 0.08, paso_grueso_rel: float = 0.02,
                            candidatos: int = 2, paso_fino: float | None = None, thres: float = 0.99, dist: float = 20,
                            cronometro: Any | None = None) -> tuple[float, int, float]:
    """Estima el radio dominante de un recorte, holgado o ajustado.

    Barrido en dos escalas (spec hough-circles, R10):

    1. **Grueso**: recorre `[fraccion_min * r0, r0]` con un paso proporcional a
       `r0`, así el costo no crece con el tamaño de la imagen.
    2. **Fino**: refina los `candidatos` máximos gruesos mejor separados, con
       un paso absoluto pequeño.

    Refinar varios candidatos es lo que hace robusta la decisión: en el
    recorte holgado de `img100`, el barrido grueso daba 68 votos al disco y 58
    al texto (1.17:1), mientras que al refinar quedan 211 contra 80 (2.6:1).

    Devuelve `(radio, pico, ambiguedad)` con el mismo contrato que
    `estimar_radio`. La ambigüedad se calcula entre estructuras ya refinadas y
    separadas, no entre radios vecinos.

    `cronometro` es opcional y entra por pato (`.etapa(nombre)`): informa el
    desglose interno del barrido como `⑦.1 Bordes del barrido`, `⑦.2 Barrido
    grueso` y `⑦.3 Refinado fino` en la misma línea de tiempos del pipeline
    (#191). Sin cronómetro, el barrido es idéntico.
    """
    r0 = float(r0)
    if not np.isfinite(r0) or r0 <= 0:
        raise ValueError("estimar_radio_dominante:: r0 debe ser mayor que 0")

    _validar_thres_y_dist(thres, dist)

    r_max = r0
    r_min = max(4.0, fraccion_min * r0)
    if r_min >= r_max:
        r_min = max(1.0, r_max / 2.0)

    paso_grueso = max(4.0, paso_grueso_rel * r0)
    if paso_fino is None:
        paso_fino = max(1.0, min(4.0, paso_grueso / 5.0))

    with _etapa(cronometro, "⑦.1 Bordes del barrido"):
        mascara = np.asarray(im_binary, dtype=bool)
        indices = _indices_borde(mascara)

    radios = np.arange(r_min, r_max + paso_grueso * 0.5, paso_grueso)
    with _etapa(cronometro, "⑦.2 Barrido grueso"):
        picos = np.array([
            _pico_maximo(mascara, float(radio), indices)
            for radio in radios
        ])

    if picos.size == 0 or picos.max() <= 0:
        return 0.0, 0, 0.0

    # Candidatos gruesos: los picos más altos, separados al menos dos pasos
    # para no refinar tres veces la misma estructura.
    candidatos_idx = []
    for j in np.argsort(-picos):
        if all(abs(radios[j] - radios[e]) >= 2 * paso_grueso for e in candidatos_idx):
            candidatos_idx.append(int(j))
        if len(candidatos_idx) >= max(1, int(candidatos)):
            break

    refinados = []
    with _etapa(cronometro, "⑦.3 Refinado fino"):
        for j in candidatos_idx:
            bajo = max(r_min, radios[j] - paso_grueso)
            alto = min(r_max, radios[j] + paso_grueso)
            refinados.append(
                estimar_radio(mascara, bajo, alto, paso_fino, thres, dist,
                              indices=indices)
            )

    refinados.sort(key=lambda salida: -salida[1])

    # Dos candidatos pueden converger al mismo radio: cuentan como uno solo.
    unicos = []
    for radio, pico, _ in refinados:
        if all(abs(radio - otro) >= 2 * paso_fino for otro, _ in unicos):
            unicos.append((radio, pico))

    radio, pico = unicos[0]
    segundo = unicos[1][1] if len(unicos) > 1 else 0

    return float(radio), int(pico), float(segundo / pico)
