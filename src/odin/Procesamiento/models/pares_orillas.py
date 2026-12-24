"""Emparejamiento de orillas de un trazo a partir de los picos de Hough.

Funciones puras: NumPy (geometría, no UI). Sin gi, Gtk, Gdk, Adw ni cairo.
Identificadores, comentarios y docstrings en español.

El problema que resuelve: una candidata de Hough es una recta `(rho, theta)`.
Las dos orillas de un trazo son dos candidatas casi paralelas (misma theta) y
separadas en `rho`. Este módulo empareja esas candidatas y asigna cada punto de
borde a la orilla más cercana de su par, sin cotas de distancia en px: la
pertenencia la decide el vecino más cercano entre las candidatas ya detectadas.

No se supone nada sobre los trazos: cuántos hay, cuánto miden y cómo se separan
cambia de una imagen a otra y entre trazos de la misma imagen. El ancho de un
trazo es justamente lo que se quiere medir, así que ninguna constante en px
puede describirlo; la única ventana admisible es la que aporta el propio dato
(la semianchura del pico de cada orilla).
"""

from __future__ import annotations

import numpy as np

from .hough_lineas import PASO_RHO, PERCENT_MIN

# Tolerancia angular para considerar dos candidatas paralelas. Justificación: las
# orillas reales de un trazo son casi paralelas y el acumulador cuantiza theta en
# `pi/360` (0.0087 rad); 0.1 rad cubre el error de cuantización con margen amplio
# sin llegar a mezclar direcciones visiblemente distintas.
TOLERANCIA_THETA: float = 0.1

# Separación mínima en `rho` para que dos candidatas sean orillas distintas y no
# el mismo borde contado dos veces. Un trazo tiene ancho positivo, y por debajo
# de este valor la diferencia cae dentro del ancho del pico del acumulador.
SEPARACION_MINIMA: float = 5.0

# Margen de borde: un par cuyas orillas tocan el borde de la imagen (a menos de
# este margen, en rho normalizado a la dirección del par) no es un trazo: es el
# marco del sensor. En Imag0000.bmp el borde derecho de la foto formaba un par de
# 289 px con interior negro que ganaba por contraste.
MARGEN_BORDE_PX: float = 30.0

# Contraste mínimo (unidades de intensidad) para que una franja cuente como tal.
UMBRAL_CONTRASTE: float = 5.0

# Fracción del contraste máximo de la familia que aún cuenta como la misma
# franja: dentro de ella se prefiere el par más angosto (el ancho real), porque
# un par ancho que encierra la franja tiene la misma línea media oscura.
MARGEN_CONTRASTE: float = 0.8


def _como_array(valor: np.ndarray | list[float], nombre: str) -> np.ndarray:
    """Normaliza a un array 1D de flotantes y valida que no esté vacío por forma."""
    arreglo = np.asarray(valor, dtype=float).ravel()
    if arreglo.ndim != 1:
        raise ValueError(f"pares_orillas::{nombre} debe ser un array 1D")
    return arreglo


def picos_de_rho(
    puntos: np.ndarray,
    theta: float,
    paso: float = PASO_RHO,
    percent: float = PERCENT_MIN,
    pesos: np.ndarray | None = None,
    fusionar: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Máximos locales del perfil de `rho` de los puntos proyectados sobre `theta`.

    Con `theta` fijo, la coordenada normal de cada punto es
    `rho = x·cos(theta) + y·sin(theta)`. El histograma de esos valores es la
    columna del acumulador de Hough para ese ángulo, así que sus máximos locales
    son las rectas paralelas a `theta` que sostienen los bordes: las orillas de
    los trazos, a la resolución de un bin y sin depender del agrupamiento de
    `candidatas_lineas` (que fusiona picos a menos de 30 px y por eso no puede
    separar las dos orillas de un trazo fino).

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        theta (float): Ángulo de la normal, en rad.
        paso (float): Ancho del bin en `rho`, en px; por defecto el paso del
            acumulador de Hough.
        percent (float): Fracción del pico máximo que actúa como umbral, en
            `[0.6, 0.9]`; el mismo criterio relativo que usa `candidatas_lineas`.
        pesos (numpy.ndarray | None): Vector `(N,)` con la magnitud/NMS de cada
            punto. Si se da, la evidencia `conteos` de cada orilla es la suma de
            pesos de sus votos; la geometría del perfil (dónde están los picos)
            sigue siendo la del conteo sin ponderar, para no perder orillas
            débiles frente a otras de mayor gradiente.
        fusionar (bool): Si es `True`, aplica histéresis al perfil: los picos
            por encima de `percent` se agrupan cuando el valle que los separa no
            cae por debajo de `percent²`, igual que la doble umbralización de las
            etapas ⑤–⑥. Una rampa dentada de una misma orilla se reporta como un
            solo pico; dos orillas separadas por un valle real siguen separadas.

    Retorna:
        tuple[numpy.ndarray, numpy.ndarray, numpy.ndarray]: `rhos`, `conteos` y
        `semianchuras` de cada orilla, ordenados por `rho` ascendente. Una orilla
        es una región conexa del perfil por encima del umbral, no un máximo
        local: así un borde desenfocado, que reparte su gradiente en una rampa y
        produce varios máximos locales, cuenta como la orilla única que es. `rho`
        es el centroide de la región ponderado por votos, en px. La semianchura
        es la mitad del ancho de la región a media altura de su propio pico, en
        px: mide el desenfoque de esa orilla y es la ventana con la que se decide
        qué puntos le pertenecen, sin ninguna cota fija. Vacíos si el perfil no
        tiene regiones por encima del umbral.
    """
    puntos = np.asarray(puntos, dtype=float)
    if puntos.ndim != 2 or puntos.shape[1] != 2:
        raise ValueError("pares_orillas:: puntos debe tener forma (N, 2)")
    if not 0.6 <= percent <= 0.9:
        raise ValueError("pares_orillas:: percent debe estar en [0.6, 0.9]")
    if pesos is not None:
        pesos = np.asarray(pesos, dtype=float)
        if pesos.ndim != 1 or pesos.shape[0] != puntos.shape[0]:
            raise ValueError("pares_orillas:: pesos debe tener forma (N,)")
        if not np.isfinite(pesos).all() or np.any(pesos < 0.0):
            raise ValueError("pares_orillas:: pesos debe ser finito y no negativo")
    if puntos.shape[0] == 0:
        vacio = np.empty(0, dtype=float)
        return vacio, vacio.copy(), vacio.copy()

    proyeccion = puntos[:, 0] * np.cos(theta) + puntos[:, 1] * np.sin(theta)
    indices = np.rint(proyeccion / paso).astype(np.int64)
    desplazamiento = int(indices.min())
    perfil = np.bincount(indices - desplazamiento).astype(float)
    perfil_pesos = (
        np.bincount(indices - desplazamiento, weights=pesos).astype(float)
        if pesos is not None
        else None
    )

    # Una orilla no es un máximo local: es una región conexa por encima del
    # umbral de ruido. Un borde nítido ocupa un bin; uno desenfocado ocupa una
    # rampa entera y produce varios máximos locales que son la MISMA orilla
    # (medido sobre 500mm_Imag0000.bmp, cuyas dos transiciones dan cinco picos
    # cada una). Agrupar por región y no por máximo local evita inventar orillas
    # donde solo hay desenfoque.
    # Un bin nulo entre dos bins con densidad no es un hueco del dato: los puntos
    # de borde tienen coordenadas enteras y el bin mide `paso`, así que la malla
    # de los puntos puede no coincidir con la del acumulador y dejar bins vacíos
    # alternados (sobre 500mm_Imag0000.bmp ocurre en todo el perfil). La densidad
    # es continua, así que ese bin se interpola con sus vecinos.
    hueco = np.zeros(perfil.size, dtype=bool)
    if perfil.size >= 3:
        hueco[1:-1] = (perfil[1:-1] == 0.0) & (perfil[:-2] > 0.0) & (perfil[2:] > 0.0)
        if np.any(hueco):
            perfil[hueco] = 0.5 * (perfil[:-2][hueco[1:-1]] + perfil[2:][hueco[1:-1]])

    umbral = percent * float(perfil.max())
    es_soporte = np.concatenate(([False], perfil >= umbral, [False]))
    cambios = np.flatnonzero(np.diff(es_soporte.astype(np.int8)))
    if cambios.size == 0:
        vacio = np.empty(0, dtype=float)
        return vacio, vacio.copy(), vacio.copy()

    inicios = cambios[0::2]
    finales = cambios[1::2] - 1

    # Posición de cada orilla: centroide de su región ponderado por votos, que es
    # subpíxel y no depende de dónde cayó el bin más alto.
    posiciones = np.empty(inicios.size, dtype=float)
    conteos = np.empty(inicios.size, dtype=float)
    semianchuras = np.empty(inicios.size, dtype=float)
    for indice, (inicio, final) in enumerate(zip(inicios.tolist(), finales.tolist())):
        pesos_region = perfil[inicio:final + 1]
        bins = np.arange(inicio, final + 1, dtype=float)
        centro = float(np.dot(bins, pesos_region) / pesos_region.sum())
        posiciones[indice] = centro
        if perfil_pesos is not None:
            conteos[indice] = float(perfil_pesos[inicio:final + 1].sum())
        else:
            conteos[indice] = float(pesos_region.sum())

        # Semianchura a media altura del pico propio de la orilla, y no del global:
        # así cada una mide su desenfoque. Nítida: un bin. Desenfocada: la rampa
        # entera, y esa amplitud es la incertidumbre real del ancho. Se expande
        # fuera de la región del umbral de ruido, porque el desenfoque está
        # justamente en los bins que ese umbral deja afuera; se detiene al caer de
        # media altura o al empezar a subir, que es el valle entre dos orillas.
        mitad = 0.5 * float(pesos_region.max())
        desde = inicio + int(np.argmax(pesos_region))
        izquierda = desde
        while izquierda > 0 and perfil[izquierda - 1] >= mitad and perfil[izquierda - 1] <= perfil[izquierda]:
            izquierda -= 1
        derecha = desde
        while (
            derecha < perfil.size - 1
            and perfil[derecha + 1] >= mitad
            and perfil[derecha + 1] <= perfil[derecha]
        ):
            derecha += 1
        semianchuras[indice] = max(centro - izquierda, derecha - centro, 1.0) * paso

    if fusionar:
        umbral_bajo = percent * percent * float(perfil.max())
        es_bajo = np.concatenate(([False], perfil >= umbral_bajo, [False]))
        cambios_bajo = np.flatnonzero(np.diff(es_bajo.astype(np.int8)))
        if cambios_bajo.size:
            bajos_inicios = cambios_bajo[0::2]
            bajos_finales = cambios_bajo[1::2] - 1
            grupos: list[tuple[int | None, list[int]]] = []
            componente = 0
            for indice, inicio in enumerate(inicios.tolist()):
                while (
                    componente < bajos_inicios.size
                    and inicio > bajos_finales[componente]
                ):
                    componente += 1
                dentro = (
                    componente < bajos_inicios.size
                    and bajos_inicios[componente] <= inicio <= bajos_finales[componente]
                )
                actual = componente if dentro else None
                if actual is not None and grupos and grupos[-1][0] == actual:
                    grupos[-1][1].append(indice)
                else:
                    grupos.append((actual, [indice]))

            nuevas_posiciones: list[float] = []
            nuevos_conteos: list[float] = []
            nuevas_semianchuras: list[float] = []
            for _, indices_grupo in grupos:
                if len(indices_grupo) == 1:
                    idx = indices_grupo[0]
                    nuevas_posiciones.append(float(posiciones[idx]))
                    nuevos_conteos.append(float(conteos[idx]))
                    nuevas_semianchuras.append(float(semianchuras[idx]))
                    continue
                mejor = max(
                    indices_grupo,
                    key=lambda i: float(perfil[inicios[i]:finales[i] + 1].sum()),
                )
                nuevas_posiciones.append(float(posiciones[mejor]))
                nuevos_conteos.append(float(sum(conteos[i] for i in indices_grupo)))
                nuevas_semianchuras.append(float(semianchuras[mejor]))
            posiciones = np.asarray(nuevas_posiciones, dtype=float)
            conteos = np.asarray(nuevos_conteos, dtype=float)
            semianchuras = np.asarray(nuevas_semianchuras, dtype=float)

    rhos = (posiciones + desplazamiento) * paso
    return rhos, conteos, semianchuras

def distancias_perpendiculares(
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
) -> np.ndarray:
    """Distancia perpendicular de cada punto a cada candidata.

    Calcula `|x·cos(theta) + y·sin(theta) - rho|`, la definición de distancia de
    una recta en coordenadas normales.

    La matriz `(N, K)` puede ser enorme: con 733.393 bordes y K = 2.370 picos
    (Imag0000.bmp completa) pide 13,9 GB y el kernel mata el proceso (issue
    #248). Las rutas internas de este módulo no la materializan: usan
    `_asignar_mas_cercana` y `_distancias_a_candidata`.

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        rhos (numpy.ndarray): `(K,)` rho de cada candidata, en px.
        thetas (numpy.ndarray): `(K,)` theta de cada candidata, en rad.

    Retorna:
        numpy.ndarray: Matriz `(N, K)` de distancias, en px.
    """
    puntos = np.asarray(puntos, dtype=float)
    if puntos.ndim != 2 or puntos.shape[1] != 2:
        raise ValueError("pares_orillas:: puntos debe tener forma (N, 2)")
    rhos = _como_array(rhos, "rhos")
    thetas = _como_array(thetas, "thetas")
    if rhos.shape != thetas.shape:
        raise ValueError("pares_orillas:: rhos y thetas deben tener la misma longitud")
    if puntos.shape[0] == 0:
        return np.empty((0, rhos.size), dtype=float)

    coseno = np.cos(thetas)
    seno = np.sin(thetas)
    proyeccion = puntos[:, 0:1] * coseno[None, :] + puntos[:, 1:2] * seno[None, :]
    return np.abs(proyeccion - rhos[None, :])


def _indice_minimo_por_rho_igual(
    rhos_ord: np.ndarray, orden: np.ndarray
) -> np.ndarray:
    """Índice original mínimo de la corrida de rhos iguales de cada posición.

    Con rhos repetidos, `np.argmin` de la matriz completa se queda con el índice
    original menor entre los empatados (mismo rho implica misma distancia); esta
    tabla replica ese desempate para la búsqueda binaria de `_asignar_mas_cercana`.
    """
    if rhos_ord.size == 0:
        return np.empty(0, dtype=np.int64)
    nuevo = np.empty(rhos_ord.size, dtype=bool)
    nuevo[0] = True
    nuevo[1:] = rhos_ord[1:] != rhos_ord[:-1]
    grupo = np.cumsum(nuevo) - 1
    minimo = np.full(int(grupo[-1]) + 1, rhos_ord.size, dtype=np.int64)
    np.minimum.at(minimo, grupo, orden)
    return minimo[grupo]


def _distancias_a_candidata(
    puntos: np.ndarray,
    rho: float,
    theta: float,
    idx: np.ndarray | None = None,
    proyeccion: np.ndarray | None = None,
) -> np.ndarray:
    """`|x·cos(θ) + y·sin(θ) - rho|` para todos los puntos o el subconjunto `idx`.

    Con `proyeccion` dada (theta única) es la misma operación que una columna de
    `distancias_perpendiculares`, bit a bit; sin ella se proyecta solo lo pedido.
    """
    if proyeccion is not None:
        proyectado = proyeccion if idx is None else proyeccion[idx]
    else:
        coseno = np.cos(theta)
        seno = np.sin(theta)
        if idx is None:
            proyectado = puntos[:, 0] * coseno + puntos[:, 1] * seno
        else:
            proyectado = puntos[idx, 0] * coseno + puntos[idx, 1] * seno
    return np.abs(proyectado - rho)


def _asignar_mas_cercana(
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Candidata más cercana de cada punto, sin materializar la matriz (N, K).

    `distancias_perpendiculares` sobre 733.393 bordes y K = 2.370 picos
    (Imag0000.bmp completa) pide 13,9 GB y el kernel mata el proceso (issue
    #248). El vecino más cercano no necesita la matriz: con theta única —los
    picos de `picos_de_rho` comparten theta, que es el caso del pipeline— la
    distancia es `|proyeccion - rho|` y la candidata más cercana se resuelve con
    búsqueda binaria sobre rhos ordenados, en O(N log K) y memoria O(N). Con
    thetas mezclados se hace argmin por bloques de renglones: idéntico al de la
    matriz completa, con temporal acotado a ~64 MB.

    Retorna:
        tuple[numpy.ndarray, numpy.ndarray | None]: `mas_cercana` `(N,)` con el
        índice de la candidata más cercana de cada punto —mismos valores y
        mismos desempates que `np.argmin` de la matriz completa— y
        `proyeccion` `(N,)` sobre la normal común cuando todas las candidatas
        comparten theta (`None` si no, para que cada columna se calcule con su
        propio theta).
    """
    puntos = np.asarray(puntos, dtype=float)
    if puntos.ndim != 2 or puntos.shape[1] != 2:
        raise ValueError("pares_orillas:: puntos debe tener forma (N, 2)")
    rhos = np.asarray(rhos, dtype=float).ravel()
    thetas = np.asarray(thetas, dtype=float).ravel()

    n = puntos.shape[0]
    k = rhos.size
    if n == 0 or k == 0:
        # Sin puntos o sin candidatas no hay asignación que devolver.
        return np.empty(0, dtype=np.int64), None
    mas_cercana = np.empty(n, dtype=np.int64)

    if bool(np.all(thetas == thetas[0])):
        # Theta única: la distancia a cada candidata es |proyeccion - rho_k| y el
        # vecino más cercano en 1D se resuelve con búsqueda binaria, sin (N, K).
        coseno = float(np.cos(thetas[0]))
        seno = float(np.sin(thetas[0]))
        proyeccion = puntos[:, 0] * coseno + puntos[:, 1] * seno
        orden = np.argsort(rhos, kind="stable")
        rhos_ord = rhos[orden]
        canonico = _indice_minimo_por_rho_igual(rhos_ord, orden)
        pos = np.searchsorted(rhos_ord, proyeccion)
        izq = np.clip(pos - 1, 0, k - 1)
        der = np.clip(pos, 0, k - 1)
        d_izq = np.abs(proyeccion - rhos_ord[izq])
        d_der = np.abs(proyeccion - rhos_ord[der])
        # Los dos vecinos de la proyección contienen el mínimo (la distancia a
        # rho ordenado es en V). A igual distancia exacta, np.argmin se queda
        # con el índice original menor: se replica, y con rhos repetidos decide
        # la tabla canónica (mismo rho, misma distancia).
        mejor = np.where(d_izq < d_der, canonico[izq], canonico[der])
        empate = d_izq == d_der
        if np.any(empate):
            mejor = np.where(empate, np.minimum(canonico[izq], canonico[der]), mejor)
        mas_cercana[:] = mejor
        return mas_cercana, proyeccion

    # Thetas mezclados: argmin por bloques de renglones, que es exactamente el
    # argmin de la matriz completa (argmin es por fila) con temporal acotado.
    bloque = max(1, int(np.ceil(8_388_608 / k)))
    cosenos = np.cos(thetas)
    senos = np.sin(thetas)
    for inicio in range(0, n, bloque):
        final = min(inicio + bloque, n)
        proyecciones = (
            puntos[inicio:final, 0:1] * cosenos[None, :]
            + puntos[inicio:final, 1:2] * senos[None, :]
        )
        mas_cercana[inicio:final] = np.argmin(
            np.abs(proyecciones - rhos[None, :]), axis=1
        )
    return mas_cercana, None


def emparejar_orillas(
    rhos: np.ndarray,
    thetas: np.ndarray,
    conteos: np.ndarray | None = None,
    todas: bool = False,
    max_separacion: float | None = None,
) -> list[tuple[int, int]]:
    """Empareja las candidatas de Hough que forman las orillas de un mismo trazo.

    Por defecto cada candidata se empareja con su **vecina más cercana en rho**
    entre las que cumplen las dos condiciones de orilla:

        - `|theta_i - theta_j| < TOLERANCIA_THETA` (casi paralelas), y
        - `|rho_i - rho_j| >= SEPARACION_MINIMA` (bordes distintos).

    Emparejar con la vecina más cercana, y no con cualquier candidata compatible,
    evita cruzar orillas de trazos distintos: con cuatro picos paralelos en
    `rho = 0, 20, 200, 220` los pares son `(0, 20)` y `(200, 220)`, nunca
    `(0, 220)`.

    Con `todas=True` devuelve **todos** los pares compatibles (y no solo la
    vecina más cercana): necesario cuando picos intermedios débiles (textura,
    desenfoque) se interponen entre las dos orillas reales de un trazo ancho,
    como en Imag0000.bmp, donde la vecina de la orilla izquierda (1761 px) es un
    pico a 28 px y no la orilla derecha (a 311 px). El filtrado de esos pares
    extra es trabajo de `seleccionar_trazo_por_intensidad`, que elige por
    contraste. `max_separacion` acota el ancho máximo del par (un trazo no puede
    ser más ancho que una fracción de la imagen).

    Parámetros:
        rhos (numpy.ndarray): `(K,)` rho de cada candidata, en px.
        thetas (numpy.ndarray): `(K,)` theta de cada candidata, en rad.
        conteos (numpy.ndarray | None): `(K,)` evidencia de cada candidata; se
            usa solo para ordenar el resultado.
        todas (bool): Si es `True`, todos los pares compatibles; si no, solo la
            vecina más cercana de cada candidata.
        max_separacion (float | None): Ancho máximo del par en px; sin cota si es
            `None`.

    Retorna:
        list[tuple[int, int]]: Pares `(i, j)` con `i < j`, ordenados por
        evidencia combinada descendente; sin evidencia, por `rho` ascendente.
    """
    rhos = _como_array(rhos, "rhos")
    thetas = _como_array(thetas, "thetas")
    if rhos.shape != thetas.shape:
        raise ValueError("pares_orillas:: rhos y thetas deben tener la misma longitud")
    if conteos is not None:
        conteos = _como_array(conteos, "conteos")
        if conteos.shape != rhos.shape:
            raise ValueError("pares_orillas:: conteos debe tener la longitud de rhos")
    if max_separacion is not None and max_separacion < SEPARACION_MINIMA:
        raise ValueError("pares_orillas:: max_separacion debe ser >= SEPARACION_MINIMA")

    total = rhos.size
    pares: list[tuple[int, int]] = []
    vistos: set[tuple[int, int]] = set()

    for i in range(total):
        compatibles = [
            j
            for j in range(total)
            if j != i
            and abs(thetas[i] - thetas[j]) < TOLERANCIA_THETA
            and abs(rhos[i] - rhos[j]) >= SEPARACION_MINIMA
            and (max_separacion is None or abs(rhos[i] - rhos[j]) <= max_separacion)
        ]
        if not compatibles:
            continue
        if todas:
            for j in compatibles:
                par = (min(i, j), max(i, j))
                if par not in vistos:
                    vistos.add(par)
                    pares.append(par)
            continue
        # El desempate es por rho y no por índice: así el emparejamiento depende
        # solo de las distancias y no del orden en que llegaron las candidatas.
        j = min(compatibles, key=lambda k: (abs(rhos[i] - rhos[k]), rhos[k]))
        par = (min(i, j), max(i, j))
        if par in vistos:
            continue
        vistos.add(par)
        pares.append(par)

    def clave(par: tuple[int, int]) -> tuple[float, float]:
        """Evidencia combinada del par; el rho menor desempata de forma estable."""
        evidencia = float(conteos[par[0]] + conteos[par[1]]) if conteos is not None else 0.0
        return (evidencia, -float(min(rhos[par[0]], rhos[par[1]])))

    pares.sort(key=clave, reverse=True)
    return pares


def _rango_rho_imagen(theta: float, alto: int, ancho: int) -> tuple[float, float]:
    """Rango de `rho = x·cosθ + y·sinθ` sobre los cuatro vértices de la imagen."""
    c, s = np.cos(theta), np.sin(theta)
    valores = np.array([0.0, ancho * c, alto * s, ancho * c + alto * s])
    return float(valores.min()), float(valores.max())


def asignar_puntos_a_orillas(
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    par: tuple[int, int],
    semianchuras: np.ndarray | None = None,
    distancias: np.ndarray | None = None,
    mas_cercana: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Asigna cada punto de borde a una de las dos orillas del par.

    Un punto pertenece al par solo si su candidata más cercana —entre **todas**
    las candidatas, no solo las del par— es una de las dos orillas. Si su
    candidata más cercana es otra, el punto pertenece a otro trazo y se descarta.
    Dentro del par, se asigna a la orilla con menor distancia perpendicular.

    Parámetros:
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        rhos (numpy.ndarray): `(K,)` rho de todas las candidatas, en px.
        thetas (numpy.ndarray): `(K,)` theta de todas las candidatas, en rad.
        par (tuple[int, int]): Índices de las dos orillas.
        semianchuras (numpy.ndarray | None): `(K,)` semianchura a media altura de
            cada pico, en px. Si se pasa, un punto pertenece a una orilla solo si
            su distancia perpendicular no supera esa semianchura: así se descarta
            la textura que no sostiene el pico. Si es `None` no se acota.
        distancias (numpy.ndarray | None): Matriz `(N, K)` ya calculada con
            `distancias_perpendiculares`; si se pasa, se usa tal cual. Si es
            `None` **no** se materializa la matriz: pedía 13,9 GB con 733.393
            bordes y K = 2.370 (Imag0000.bmp completa, issue #248); la candidata
            más cercana y las dos distancias del par se calculan sin matriz,
            con el mismo resultado bit a bit.

    Retorna:
        tuple[numpy.ndarray, numpy.ndarray]: Dos máscaras booleanas de longitud
        `N`, una por orilla, con `True` en los puntos asignados. Son
        mutuamente excluyentes y preservan el orden de entrada, así que sirven
        para indexar también los gradientes del mismo tamaño.
    """
    puntos = np.asarray(puntos, dtype=float)
    rhos = _como_array(rhos, "rhos")
    thetas = _como_array(thetas, "thetas")
    if distancias is not None:
        distancias = np.asarray(distancias, dtype=float)
        if distancias.shape != (puntos.shape[0], rhos.size):
            raise ValueError(
                "pares_orillas:: distancias debe tener forma (N, K) de puntos y candidatas"
            )

    indice_a, indice_b = int(par[0]), int(par[1])
    if not 0 <= indice_a < rhos.size or not 0 <= indice_b < rhos.size:
        raise ValueError("pares_orillas:: el par debe referenciar candidatas existentes")

    if puntos.shape[0] == 0:
        vacia = np.zeros(0, dtype=bool)
        return vacia, vacia.copy()

    proyeccion: np.ndarray | None = None
    if mas_cercana is None:
        if distancias is not None:
            mas_cercana = np.argmin(distancias, axis=1)
        else:
            mas_cercana, proyeccion = _asignar_mas_cercana(puntos, rhos, thetas)
    else:
        mas_cercana = np.asarray(mas_cercana)
        if mas_cercana.shape != (puntos.shape[0],):
            raise ValueError(
                "pares_orillas:: mas_cercana debe tener una entrada por punto"
            )
    en_par = (mas_cercana == indice_a) | (mas_cercana == indice_b)

    if distancias is not None:
        distancia_a = distancias[:, indice_a]
        distancia_b = distancias[:, indice_b]
    else:
        # Sin matriz: distancia a cada orilla del par, calculada a demanda.
        distancia_a = _distancias_a_candidata(
            puntos, float(rhos[indice_a]), thetas[indice_a], None, proyeccion
        )
        distancia_b = _distancias_a_candidata(
            puntos, float(rhos[indice_b]), thetas[indice_b], None, proyeccion
        )
    mascara_a = en_par & (distancia_a <= distancia_b)
    mascara_b = en_par & (distancia_b < distancia_a)

    if semianchuras is not None:
        semianchuras = _como_array(semianchuras, "semianchuras")
        if semianchuras.shape != rhos.shape:
            raise ValueError("pares_orillas:: semianchuras debe tener la longitud de rhos")
        mascara_a = mascara_a & (distancia_a <= semianchuras[indice_a])
        mascara_b = mascara_b & (distancia_b <= semianchuras[indice_b])

    return mascara_a, mascara_b


def _muestrear_bilineal(
    imagen: np.ndarray, x: np.ndarray, y: np.ndarray
) -> np.ndarray:
    """Interpola la imagen en coordenadas continuas `(x, y)`.

    Recorta a los bordes de la imagen, que es el comportamiento correcto para el
    muestreo de una franja que puede empezar o terminar en el límite del recorte.
    """
    alto, ancho = imagen.shape
    x = np.clip(np.asarray(x, dtype=float), 0.0, ancho - 1.0)
    y = np.clip(np.asarray(y, dtype=float), 0.0, alto - 1.0)

    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    x1 = np.minimum(x0 + 1, ancho - 1)
    y1 = np.minimum(y0 + 1, alto - 1)
    peso_x = x - x0
    peso_y = y - y0

    return (
        imagen[y0, x0] * (1.0 - peso_x) * (1.0 - peso_y)
        + imagen[y0, x1] * peso_x * (1.0 - peso_y)
        + imagen[y1, x0] * (1.0 - peso_x) * peso_y
        + imagen[y1, x1] * peso_x * peso_y
    )


def intensidad_interior(
    imagen: np.ndarray,
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    par: tuple[int, int],
    semianchuras: np.ndarray | None = None,
    distancias: np.ndarray | None = None,
    mas_cercana: np.ndarray | None = None,
) -> float:
    """Intensidad mediana del interior de una franja, en unidades de la imagen.

    El interior de un par de orillas es la línea media entre las dos: `rho_m` es
    el promedio de los dos `rho` y la posición de muestreo es
    `rho_m·n + t·d`, con `n = (cos θ, sin θ)` la normal y `d = (−sin θ, cos θ)` la
    dirección. Los valores de `t` no se inventan: son las proyecciones de los
    puntos que el par tiene asignados, o sea las posiciones donde el dato existe.
    Muestrear sobre esos `t` mide la franja solo donde hay borde que la sostenga.

    Parámetros:
        imagen (numpy.ndarray): Matriz `(H, W)` con la intensidad de la escena.
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        rhos (numpy.ndarray): `(K,)` rho de cada orilla, en px.
        thetas (numpy.ndarray): `(K,)` theta de cada orilla, en rad.
        par (tuple[int, int]): Índices de las dos orillas de la franja.
        semianchuras (numpy.ndarray | None): `(K,)` semianchura de cada pico; si se
            pasa, acota la pertenencia igual que en `asignar_puntos_a_orillas`.
        distancias (numpy.ndarray | None): Matriz `(N, K)` opcional ya calculada
            con `distancias_perpendiculares`. Si es `None` no se materializa la
            matriz (con N grande y K picos llega a decenas de GB, issue #248):
            el resultado es el mismo bit a bit.

    Retorna:
        float: Mediana de la intensidad muestreada, o `nan` si el par no tiene
        puntos asignados y por lo tanto no hay interior que medir.
    """
    imagen = np.asarray(imagen, dtype=float)
    if imagen.ndim != 2:
        raise ValueError("pares_orillas:: imagen debe ser 2D (intensidad)")

    mascara_a, mascara_b = asignar_puntos_a_orillas(
        puntos, rhos, thetas, par, semianchuras, distancias, mas_cercana
    )
    del_par = mascara_a | mascara_b
    if not np.any(del_par):
        return float("nan")

    indice_a, indice_b = int(par[0]), int(par[1])
    theta = 0.5 * (float(thetas[indice_a]) + float(thetas[indice_b]))
    rho_medio = 0.5 * (float(rhos[indice_a]) + float(rhos[indice_b]))

    normal = np.array([np.cos(theta), np.sin(theta)], dtype=float)
    direccion = np.array([-np.sin(theta), np.cos(theta)], dtype=float)
    sobre_la_franja = np.asarray(puntos, dtype=float)[del_par]
    parametro = sobre_la_franja @ direccion

    base = rho_medio * normal
    posiciones = base[None, :] + parametro[:, None] * direccion[None, :]
    muestras = _muestrear_bilineal(imagen, posiciones[:, 0], posiciones[:, 1])
    return float(np.median(muestras))


def _interior_por_grupos(
    imagen: np.ndarray,
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    par: tuple[int, int],
    semianchuras: np.ndarray | None,
    proyeccion: np.ndarray | None,
    grupos: list[np.ndarray],
) -> float:
    """Igual que `intensidad_interior`, pero sin recorrer los N puntos por par.

    Usa los índices precalculados de cada candidata (`grupos[k]` = índices de
    los puntos cuya candidata más cercana es `k`): el costo por par es la suma
    de los dos grupos, no N. Con miles de pares sobre 733k puntos (Imag0000.bmp)
    la diferencia es 469 s contra segundos. Las distancias a las dos orillas se
    calculan a demanda con `_distancias_a_candidata`, sin matriz `(N, K)`.
    """
    a, b = int(par[0]), int(par[1])
    idx = np.concatenate([grupos[a], grupos[b]])
    if idx.size == 0:
        return float("nan")
    da = _distancias_a_candidata(puntos, float(rhos[a]), thetas[a], idx, proyeccion)
    db = _distancias_a_candidata(puntos, float(rhos[b]), thetas[b], idx, proyeccion)
    usar_a = da <= db
    usar_b = ~usar_a
    if semianchuras is not None:
        usar_a &= da <= semianchuras[a]
        usar_b &= db <= semianchuras[b]
    dentro = idx[usar_a | usar_b]
    if dentro.size == 0:
        return float("nan")

    theta = 0.5 * (float(thetas[a]) + float(thetas[b]))
    rho_medio = 0.5 * (float(rhos[a]) + float(rhos[b]))
    normal = np.array([np.cos(theta), np.sin(theta)], dtype=float)
    direccion = np.array([-np.sin(theta), np.cos(theta)], dtype=float)
    sobre_la_franja = np.asarray(puntos, dtype=float)[dentro]
    parametro = sobre_la_franja @ direccion
    base = rho_medio * normal
    posiciones = base[None, :] + parametro[:, None] * direccion[None, :]
    muestras = _muestrear_bilineal(imagen, posiciones[:, 0], posiciones[:, 1])
    return float(np.median(muestras))


def _desviaciones_de_pares(
    imagen: np.ndarray,
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    candidatos: list[tuple[int, int]],
    semianchuras: np.ndarray | None,
) -> np.ndarray:
    """Contraste de cada par candidato respecto de la mediana de la escena.

    Calcula una sola vez la candidata más cercana de cada punto y los grupos de
    puntos por orilla —sin materializar la matriz de distancias `(N, K)`, que
    con 733.393 bordes y 2.370 picos (Imag0000.bmp completa) pedía 13,9 GB y
    mataba el proceso por OOM (issue #248)— y evalúa todos los pares sobre
    ellos; las distancias a las dos orillas de cada par se calculan a demanda.
    Devuelve `nan` en los pares que tocan el borde del sensor.
    """
    mediana_escena = float(np.median(np.asarray(imagen, dtype=float)))
    alto, ancho = np.asarray(imagen).shape
    mas_cercana, proyeccion = _asignar_mas_cercana(puntos, rhos, thetas)
    orden = np.argsort(mas_cercana, kind="stable")
    mas_cercana_ord = mas_cercana[orden]
    k = rhos.size
    inicios = np.searchsorted(mas_cercana_ord, np.arange(k))
    finales = np.searchsorted(mas_cercana_ord, np.arange(k), side="right")
    grupos = [orden[inicios[c]:finales[c]] for c in range(k)]

    desviaciones = np.empty(len(candidatos), dtype=float)
    for indice, par in enumerate(candidatos):
        theta_par = 0.5 * (float(thetas[par[0]]) + float(thetas[par[1]]))
        rho_min, rho_max = _rango_rho_imagen(theta_par, alto, ancho)
        toca_borde = (
            float(rhos[par[0]]) < rho_min + MARGEN_BORDE_PX
            or float(rhos[par[1]]) > rho_max - MARGEN_BORDE_PX
        )
        if toca_borde:
            desviaciones[indice] = np.nan  # marco del sensor, no trazo
            continue
        interior = _interior_por_grupos(
            np.asarray(imagen, dtype=float), puntos, rhos, thetas, par,
            semianchuras, proyeccion, grupos,
        )
        desviaciones[indice] = interior - mediana_escena
    return desviaciones


def seleccionar_trazo_por_intensidad(
    imagen: np.ndarray,
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    pares: list[tuple[int, int]],
    conteos: np.ndarray | None = None,
    semianchuras: np.ndarray | None = None,
) -> tuple[int, int] | None:
    """Elige el par de orillas que corresponde a un trazo, mirando la imagen (S9).

    La evidencia de Hough mide alineación de bordes, no intensidad, así que no
    distingue una franja oscura de una clara: en `600mm_Imag0000.bmp` todos los
    pares consecutivos de orillas son franjas y el par de mayor evidencia resultó
    ser una franja clara intermedia (96.69 px) en vez del trazo (58.37 px).

    Criterio: se mide la intensidad del interior de cada par y se compara con la
    mediana de la escena, que es el fondo. Las franjas se agrupan en dos familias
    por el lado del fondo en que caen —más oscuras o más claras—, cada familia se
    identifica por su miembro más contrastado, y gana la familia que más se aparta
    del fondo. Dentro de esa familia manda la evidencia, como en `emparejar_orillas`.

    La polaridad se **deriva** de la imagen y no se supone: con un trazo claro
    sobre fondo oscuro la familia ganadora es la clara, sin intervención del
    operador. Si ninguna franja se aparta del fondo, el criterio se abstiene
    (`None`) y el llamador conserva la evidencia de Hough: no hay base para
    descartarla.

    Parámetros:
        imagen (numpy.ndarray): Matriz `(H, W)` con la intensidad de la escena.
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        rhos (numpy.ndarray): `(K,)` rho de cada orilla, en px.
        thetas (numpy.ndarray): `(K,)` theta de cada orilla, en rad.
        pares (list[tuple[int, int]]): Pares de orillas candidatos.
        conteos (numpy.ndarray | None): `(K,)` evidencia de cada orilla.
        semianchuras (numpy.ndarray | None): `(K,)` semianchura de cada pico.

    Retorna:
        tuple[int, int] | None: El par del trazo, o `None` si no hay pares o si
        ninguna franja se aparta del fondo.
    """
    rhos = _como_array(rhos, "rhos")
    thetas = _como_array(thetas, "thetas")
    if rhos.shape != thetas.shape:
        raise ValueError("pares_orillas:: rhos y thetas deben tener la misma longitud")
    if conteos is not None:
        conteos = _como_array(conteos, "conteos")
        if conteos.shape != rhos.shape:
            raise ValueError("pares_orillas:: conteos debe tener la longitud de rhos")
    candidatos = list(pares)
    if not candidatos:
        return None

    # La candidata más cercana de cada punto y los grupos por candidata se
    # calculan una vez para todos los pares y sin materializar la matriz de
    # distancias (N, K): con 733.393 bordes y 2.370 picos (Imag0000.bmp
    # completa) la matriz pedía 13,9 GB y mataba el proceso (issue #248). Los
    # grupos bajan además el costo por par de O(N) a O(puntos del par).
    desviaciones = _desviaciones_de_pares(
        imagen, puntos, rhos, thetas, candidatos, semianchuras
    )

    medibles = np.isfinite(desviaciones)
    if not np.any(medibles):
        return None

    # El trazo es la franja que más se aparta del fondo, sea oscura o clara: la
    # polaridad la pone la imagen (S9). Dentro de un margen del contraste
    # máximo se prefiere el par más angosto (un par ancho que encierra la franja
    # tiene la misma línea media) y desempata la evidencia de Hough.
    max_contraste = float(np.max(np.abs(desviaciones[medibles])))
    if max_contraste < UMBRAL_CONTRASTE:
        return None  # ninguna franja se aparta del fondo: el criterio se abstiene

    fuertes = medibles & (np.abs(desviaciones) >= MARGEN_CONTRASTE * max_contraste)

    def clave(indice: int) -> tuple[float, float]:
        par = candidatos[int(indice)]
        ancho_par = abs(float(rhos[par[1]]) - float(rhos[par[0]]))
        evidencia = float(conteos[par[0]] + conteos[par[1]]) if conteos is not None else 0.0
        return (ancho_par, -evidencia)

    elegido = min(np.flatnonzero(fuertes).tolist(), key=clave)
    return candidatos[int(elegido)]


def seleccionar_trazos_por_intensidad(
    imagen: np.ndarray,
    puntos: np.ndarray,
    rhos: np.ndarray,
    thetas: np.ndarray,
    pares: list[tuple[int, int]],
    conteos: np.ndarray | None = None,
    semianchuras: np.ndarray | None = None,
) -> list[tuple[int, int]]:
    """Elige todos los pares de orillas que corresponden a trazos distintos (S1/S7).

    Usa el mismo contraste contra el fondo que `seleccionar_trazo_por_intensidad`:
    la familia ganadora fija la polaridad y el umbral relativo `MARGEN_CONTRASTE`.
    Dentro de esa familia se recorren los pares por la misma clave que la
    selección única (más angosto primero, luego más evidencia) y se acepta cada
    par sólo si su intervalo de rho no se solapa con ninguno ya aceptado, de modo
    que un mismo trazo no aparezca dos veces por pares anidados o compartidos.

    Retorna:
        list[tuple[int, int]]: Un par por trazo, ordenados por rho creciente.
        Lista vacía si no hay pares o si ninguna franja se aparta del fondo.
    """
    rhos = _como_array(rhos, "rhos")
    thetas = _como_array(thetas, "thetas")
    if rhos.shape != thetas.shape:
        raise ValueError("pares_orillas:: rhos y thetas deben tener la misma longitud")
    if conteos is not None:
        conteos = _como_array(conteos, "conteos")
        if conteos.shape != rhos.shape:
            raise ValueError("pares_orillas:: conteos debe tener la longitud de rhos")
    candidatos = list(pares)
    if not candidatos:
        return []

    desviaciones = _desviaciones_de_pares(
        imagen, puntos, rhos, thetas, candidatos, semianchuras
    )
    medibles = np.isfinite(desviaciones)
    if not np.any(medibles):
        return []

    max_contraste = float(np.max(np.abs(desviaciones[medibles])))
    if max_contraste < UMBRAL_CONTRASTE:
        return []

    fuertes = medibles & (np.abs(desviaciones) >= MARGEN_CONTRASTE * max_contraste)

    def clave(indice: int) -> tuple[float, float, int]:
        par = candidatos[int(indice)]
        ancho_par = abs(float(rhos[par[1]]) - float(rhos[par[0]]))
        evidencia = (
            float(conteos[par[0]] + conteos[par[1]]) if conteos is not None else 0.0
        )
        return (ancho_par, -evidencia, int(indice))

    indices = sorted(np.flatnonzero(fuertes).tolist(), key=clave)
    principal = indices[0]
    signo = 1.0 if desviaciones[principal] > 0.0 else -1.0
    # La familia de la polaridad ganadora: el resto de franjas con el mismo lado
    # del fondo que el trazo principal. Una franja del lado opuesto no es trazo.
    familia = [i for i in indices if desviaciones[i] * signo > 0.0]

    aceptados: list[tuple[int, int]] = []
    intervalos: list[tuple[float, float]] = []
    for indice in familia:
        a, b = candidatos[indice]
        inicio = min(float(rhos[a]), float(rhos[b]))
        fin = max(float(rhos[a]), float(rhos[b]))
        solapa = any(inicio < fin_ajeno and fin > inicio_ajeno for inicio_ajeno, fin_ajeno in intervalos)
        comparte = any(a in par or b in par for par in aceptados)
        if solapa or comparte:
            continue
        aceptados.append((a, b))
        intervalos.append((inicio, fin))

    ordenados = [
        par for _, par in sorted(
            zip(intervalos, aceptados), key=lambda item: item[0][0]
        )
    ]
    return ordenados


def mejor_direccion_trazo(
    imagen: np.ndarray,
    puntos: np.ndarray,
    direcciones: list[tuple[float, float, int, int, float]],
    percent: float = 0.6,
    *,
    pesos: np.ndarray | None = None,
    fusionar: bool = False,
    max_separacion: float | None = None,
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, tuple[int, int], float] | None:
    """Prueba varias direcciones de Hough y devuelve el mejor trazo encontrado.

    La dirección del trazo no siempre es la estructura dominante del Hough (en
    Imag0000.bmp los bordes horizontales de la escena superan en masa a las
    orillas verticales del trazo). Para cada dirección se calculan las orillas
    del perfil de rho, los pares y el par de trazo por contraste; gana la
    dirección cuyo par elegido tiene mayor contraste contra el fondo.

    Parámetros:
        imagen (numpy.ndarray): Matriz `(H, W)` con la intensidad de la escena.
        puntos (numpy.ndarray): Matriz `(N, 2)` con las coordenadas `(x, y)`.
        direcciones (list): Tuplas `(rho, theta, conteo, masa, desv)` como las
            devuelve `direcciones_candidatas`, ordenadas por masa.
        percent (float): Umbral relativo del perfil de rho, en [0.6, 0.9].

    Retorna:
        `(theta, rhos, thetas, conteos, semianchuras, par, contraste)` de la
        dirección ganadora, o `None` si ninguna dirección produjo un par con
        contraste.
    """
    imagen = np.asarray(imagen, dtype=float)
    mediana = float(np.median(imagen)) if imagen.size else 0.0
    # Un trazo no puede ser más ancho que una fracción de la imagen: acota los
    # pares (con `todas=True` pueden ser miles) y baja el costo de la selección.
    if max_separacion is None:
        max_separacion = max(2.0 * SEPARACION_MINIMA, 0.3 * float(min(imagen.shape)))
    else:
        max_separacion = float(max_separacion)
    mejor: tuple | None = None
    for _, theta, *_ in direcciones:
        rhos_p, conteos_p, semianchuras = picos_de_rho(
            puntos, theta, percent=percent, pesos=pesos, fusionar=fusionar
        )
        thetas_p = np.full(rhos_p.shape, float(theta))
        pares = emparejar_orillas(
            rhos_p, thetas_p, conteos_p, todas=True, max_separacion=max_separacion
        )
        if not pares:
            continue
        par = seleccionar_trazo_por_intensidad(
            imagen, puntos, rhos_p, thetas_p, pares, conteos_p, semianchuras
        )
        if par is None:
            continue
        interior = intensidad_interior(
            imagen, puntos, rhos_p, thetas_p, par, semianchuras
        )
        contraste = abs(interior - mediana)
        if mejor is None or contraste > mejor[-1]:
            mejor = (float(theta), rhos_p, thetas_p, conteos_p, semianchuras, par, contraste)
    return mejor


def mejor_direccion_trazos(
    imagen: np.ndarray,
    puntos: np.ndarray,
    direcciones: list[tuple[float, float, int, int, float]],
    percent: float = 0.6,
    *,
    pesos: np.ndarray | None = None,
    fusionar: bool = False,
    max_separacion: float | None = None,
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, list[tuple[int, int]], float] | None:
    """Como `mejor_direccion_trazo`, pero devuelve todos los trazos de la dirección ganadora.

    Evalúa cada dirección con `seleccionar_trazos_por_intensidad` y elige la que
    tiene el mayor contraste individual; luego conserva todos los pares de esa
    dirección (S1/S7), ordenados por rho.

    Retorna:
        `(theta, rhos, thetas, conteos, semianchuras, pares, contraste)` o `None`.
    """
    imagen = np.asarray(imagen, dtype=float)
    mediana = float(np.median(imagen)) if imagen.size else 0.0
    if max_separacion is None:
        max_separacion = max(2.0 * SEPARACION_MINIMA, 0.3 * float(min(imagen.shape)))
    else:
        max_separacion = float(max_separacion)
    mejor: tuple | None = None
    for _, theta, *_ in direcciones:
        rhos_p, conteos_p, semianchuras = picos_de_rho(
            puntos, theta, percent=percent, pesos=pesos, fusionar=fusionar
        )
        thetas_p = np.full(rhos_p.shape, float(theta))
        pares = emparejar_orillas(
            rhos_p, thetas_p, conteos_p, todas=True, max_separacion=max_separacion
        )
        if not pares:
            continue
        elegidos = seleccionar_trazos_por_intensidad(
            imagen, puntos, rhos_p, thetas_p, pares, conteos_p, semianchuras
        )
        if not elegidos:
            continue
        contraste = max(
            abs(
                intensidad_interior(
                    imagen, puntos, rhos_p, thetas_p, par, semianchuras
                )
                - mediana
            )
            for par in elegidos
        )
        if mejor is None or contraste > mejor[-1]:
            mejor = (
                float(theta), rhos_p, thetas_p, conteos_p, semianchuras,
                elegidos, float(contraste),
            )
    return mejor
