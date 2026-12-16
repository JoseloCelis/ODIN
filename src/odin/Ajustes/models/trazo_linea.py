"""Modelo del trazo grueso: dos orillas, no una recta de grosor cero.

Función pura: numpy puro (medición geométrica, no UI). Sin gi, Gtk, Gdk, Adw
ni cairo. Identificadores, comentarios y docstrings en español.

Port optimizado de `CodigoMatlab/separaPuntos.m` + medición de ancho/centro
de `circle_detector.m` (rama `geometria==1`), con la optimización de S5:
separación por proyección del gradiente sobre la normal del Hough.

Contrato:
  - `separar_orillas(puntos, gx, gy, normal)` recibe una nube de puntos (N,2)
    y sus gradientes (N,), y los divide por signo de la proyección sobre una
    normal dada (2,). Devuelve dos nubes (M,2), una por lado.
  - `medir_trazo(puntos, gx, gy, theta)` ajusta dos rectas a las orillas
    separadas por `separar_orillas` y devuelve el ancho y centro del trazo.
    Si alguna orilla tiene menos de `minimo_puntos`, devuelve `None`.
  - `medir_trazo(..., rhos=..., imagen=...)` es el camino que usa el
    controlador: asigna cada punto a la orilla más cercana por rho (las dos
    orillas ya las conoce la etapa ⑪) y mide el ancho sobre el perfil de
    intensidad a media altura del contraste local (`ancho_por_perfil`).
  - `ancho_por_perfil(imagen, theta, rho_bajo, rho_alto)` mide el ancho a lo
    largo de la normal: fondo estimado por lado, cruces del 50 % interpolados.
  - `MedicionTrazo` contiene las dos rectas ajustadas, ancho, centro y puntos
    de cada orilla, y declara con qué definición se midió el ancho (`perfil`
    o `rectas`), que fija `medir_trazo` según el camino tomado (#214).

Desviaciones deliberadas del MATLAB original (documentadas, ver `odd/tasks/
linea-gruesa.md` y `odd/tasks/ancho-trazo-perfil.md`):
  - `separaPuntos.m` dividía por signo de Gx/Gy, asumiendo trazo casi
    horizontal/vertical. Aquí se separa por `signo(gradiente · normal)`,
    donde `normal` sale de la dirección θ del Hough.
  - El ancho se calcula como distancia perpendicular media entre las dos
    rectas, no por barrido 1D de filas/columnas.
  - Con las dos orillas conocidas (issue #208, decisión del usuario del
    2026-12-15) la separación por signo del gradiente se abandona en favor de
    la orilla más cercana por rho, porque en una franja ancha de foto real el
    signo mezcla ambas orillas (medido: los dos grupos abarcaban rho 1755-2075),
    y el ancho se mide sobre el perfil a media altura del contraste local, que
    es lo que mide un calibrador, en vez de la distancia entre las crestas del
    gradiente.
  - El centro es la recta media derivada, no ajustada a puntos: promedio de
    centros y direcciones de ambas orillas, normalizado.

No se migra `dibuja` ni `anchos` (S5: código muerto).
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np

from .linea_robusta import dist_p_recta, linea_mc


@dataclass(frozen=True, slots=True)
class MedicionTrazo:
    """Resultado de medir un trazo grueso.

    Attributes:
        linea_a (np.ndarray): Recta ajustada a la orilla A `[x0, y0, cos_x, cos_y]`.
        linea_b (np.ndarray): Recta ajustada a la orilla B `[x0, y0, cos_x, cos_y]`.
        ancho (float): Distancia perpendicular media entre las dos orillas.
        centro (np.ndarray): Recta media `[x0, y0, cos_x, cos_y]`.
        puntos_a (np.ndarray): Puntos de la orilla A (M, 2).
        puntos_b (np.ndarray): Puntos de la orilla B (N, 2).
        definicion (str): Definición que produjo `ancho`: `"perfil"` (a media
            altura del contraste local) o `"rectas"` (distancia perpendicular
            media entre las rectas ajustadas). La fija `medir_trazo` según el
            camino tomado (#214); es obligatoria, sin valor por omisión.
    """
    linea_a: np.ndarray
    linea_b: np.ndarray
    ancho: float
    centro: np.ndarray
    puntos_a: np.ndarray
    puntos_b: np.ndarray
    definicion: str


@dataclass(frozen=True, slots=True)
class BordesTrazo:
    """Orillas de un trazo medidas sobre el perfil de intensidad.

    Las cuatro cifras salen de la misma medición: los dos cruces al 50 % del
    contraste local y lo que de ellos se deriva. `ancho` es la distancia entre
    los cruces y `centro` su punto medio, ambos sobre la normal de la franja.

    Attributes:
        ancho (float): Distancia entre los dos cruces, en píxeles.
        centro (float): rho del punto medio de los cruces.
        borde_bajo (float): rho del cruce del fondo bajo.
        borde_alto (float): rho del cruce del fondo alto.
    """
    ancho: float
    centro: float
    borde_bajo: float
    borde_alto: float


def _como_puntos(puntos: np.ndarray, nombre: str) -> np.ndarray:
    """Valida y convierte una nube de puntos (N, 2) a float.

    Compartida por todos los helpers para no repetir las guardas. No impone
    una cantidad mínima de puntos: la decide cada función.
    """
    if not isinstance(puntos, np.ndarray):
        raise TypeError(f"{nombre}:: se esperaba un numpy.ndarray de forma (N, 2)")

    if puntos.ndim != 2 or puntos.shape[1] != 2:
        raise ValueError(
            f"{nombre}:: el arreglo debe tener forma (N, 2) con coordenadas (x, y); "
            f"recibido {puntos.shape}"
        )

    puntos = np.asarray(puntos, dtype=float)
    if not np.all(np.isfinite(puntos)):
        raise ValueError(f"{nombre}:: los puntos deben ser finitos (sin NaN ni Inf)")

    return puntos


def _como_gradientes(g: np.ndarray, nombre: str) -> np.ndarray:
    """Valida y convierte gradientes (N,) a float."""
    g = np.asarray(g, dtype=float)
    if g.ndim != 1:
        raise ValueError(f"{nombre}:: se esperaba un arreglo 1D; recibido {g.ndim}D")
    if not np.all(np.isfinite(g)):
        raise ValueError(f"{nombre}:: los gradientes deben ser finitos")

    return g


def _como_normal(normal: np.ndarray, nombre: str) -> np.ndarray:
    """Valida y normaliza un vector 2D no nulo."""
    normal = np.asarray(normal, dtype=float)
    if normal.shape != (2,):
        raise ValueError(f"{nombre}:: se esperaba un vector (2,); recibido {normal.shape}")
    norma = float(np.hypot(normal[0], normal[1]))
    if norma == 0.0 or not np.isfinite(norma):
        raise ValueError(f"{nombre}:: la normal no puede ser el vector cero")

    return normal / norma


def separar_orillas(
    puntos: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    normal: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Separa una nube de puntos en dos orillas por proyección del gradiente.

    La proyección es `proyeccion = gx * normal[0] + gy * normal[1]`. Los puntos
    con proyección positiva van a la primera orilla, los negativos a la segunda.

    Args:
        puntos (np.ndarray): Nube (N, 2) de puntos (x, y).
        gx (np.ndarray): Componente X del gradiente en cada punto (N,).
        gy (np.ndarray): Componente Y del gradiente en cada punto (N,).
        normal (np.ndarray): Vector normal unitario (2,) de separación.

    Returns:
        tuple[np.ndarray, np.ndarray]: Dos nubes (M, 2) con los puntos de cada
            orilla, en el mismo orden de entrada.

    Raises:
        TypeError: si `puntos` no es un numpy.ndarray.
        ValueError: si la forma o los valores de los argumentos son inválidos.
    """
    puntos = _como_puntos(puntos, "separar_orillas")
    gx = _como_gradientes(gx, "separar_orillas")
    gy = _como_gradientes(gy, "separar_orillas")
    normal = _como_normal(normal, "separar_orillas")

    if not (gx.shape == gy.shape == (puntos.shape[0],)):
        raise ValueError(
            "separar_orillas:: gx y gy deben tener la misma longitud que puntos"
        )

    proyeccion = gx * normal[0] + gy * normal[1]
    # Umbral pequeño para evitar puntos exactamente en la separación (proyección=0).
    epsilon = 1e-12
    mascara_a = proyeccion >= epsilon
    mascara_b = proyeccion <= -epsilon

    return puntos[mascara_a], puntos[mascara_b]


def _muestrear_bilineal(imagen: np.ndarray, xs: np.ndarray, ys: np.ndarray) -> np.ndarray:
    """Interpola la imagen en coordenadas continuas (x, y) fuera de rango → 0."""
    alto, ancho = imagen.shape
    x0 = np.floor(xs).astype(np.int64)
    y0 = np.floor(ys).astype(np.int64)
    fx = xs - x0
    fy = ys - y0
    dentro = (x0 >= 0) & (y0 >= 0) & (x0 < ancho - 1) & (y0 < alto - 1)
    x0 = np.clip(x0, 0, ancho - 2)
    y0 = np.clip(y0, 0, alto - 2)
    arriba = imagen[y0, x0] * (1.0 - fx) + imagen[y0, x0 + 1] * fx
    abajo = imagen[y0 + 1, x0] * (1.0 - fx) + imagen[y0 + 1, x0 + 1] * fx
    muestras = arriba * (1.0 - fy) + abajo * fy
    return np.where(dentro, muestras, np.nan)


def _cruce_por_nivel(rhos: np.ndarray, perfil: np.ndarray, nivel: float) -> Optional[float]:
    """Primer cruce del nivel, recorriendo el perfil en el orden recibido."""
    for i in range(1, perfil.size):
        a, b = perfil[i - 1], perfil[i]
        if a == b or not np.isfinite(a) or not np.isfinite(b):
            continue
        if (a - nivel) * (b - nivel) <= 0.0:
            t = (nivel - a) / (b - a)
            return float(rhos[i - 1] + t * (rhos[i] - rhos[i - 1]))
    return None


def ancho_por_perfil(
    imagen: np.ndarray,
    theta: float,
    rho_bajo: float,
    rho_alto: float,
    *,
    paso: float = 0.25,
    margen: Optional[float] = None,
) -> Optional[BordesTrazo]:
    """Mide los bordes de la franja entre dos rhos sobre el perfil de intensidad.

    El perfil se construye proyectando la imagen sobre la normal del trazo:
    para cada rho se toma la media de la intensidad a lo largo de la dirección
    del trazo, promediando la textura interna (marcas de graduación, ruido) en
    vez de seguirla punto a punto. El fondo se estima por lado —los dos lados
    de una foto real no comparten nivel— y las orillas son los dos cruces del
    50 % del contraste local, interpolados.

    Args:
        imagen (np.ndarray): Imagen 2D (alto, ancho).
        theta (float): Dirección del trazo en radianes.
        rho_bajo (float): Rho de la primera orilla (el menor).
        rho_alto (float): Rho de la segunda orilla (el mayor).
        paso (float): Paso de muestreo sobre la normal, en px.
        margen (float | None): Radio explorado fuera de cada orilla. Por
            defecto, la mitad del ancho de la franja.

    Returns:
        tuple[float, float] | None: `(ancho, rho_centro)`; `None` si el perfil
            no cruza el nivel de media altura en alguno de los dos lados.

    Raises:
        TypeError: si `imagen` no es un numpy.ndarray.
        ValueError: si la imagen no es 2D, si `theta` no es finito o si los
            rhos no describen una franja de ancho positivo.
    """
    if not isinstance(imagen, np.ndarray):
        raise TypeError("ancho_por_perfil:: se esperaba un numpy.ndarray 2D")
    if imagen.ndim != 2:
        raise ValueError(
            f"ancho_por_perfil:: la imagen debe ser 2D; recibido {imagen.ndim}D"
        )
    theta = float(theta)
    if not np.isfinite(theta):
        raise ValueError("ancho_por_perfil:: theta debe ser finito")

    bajo = float(rho_bajo)
    alto = float(rho_alto)
    if not (np.isfinite(bajo) and np.isfinite(alto)) or alto <= bajo:
        raise ValueError(
            "ancho_por_perfil:: rhos debe ser (rho_bajo, rho_alto) con "
            "rho_alto > rho_bajo"
        )

    ancho_nominal = alto - bajo
    if margen is None:
        margen = max(2.0, 0.5 * ancho_nominal)
    if paso <= 0.0 or not np.isfinite(paso):
        raise ValueError("ancho_por_perfil:: paso debe ser positivo y finito")

    normal = np.array([np.cos(theta), np.sin(theta)])
    direccion = np.array([-np.sin(theta), np.cos(theta)])
    alto_img, ancho_img = imagen.shape
    esquinas = np.array(
        [[0.0, 0.0], [ancho_img - 1.0, 0.0], [0.0, alto_img - 1.0],
         [ancho_img - 1.0, alto_img - 1.0]]
    )
    proyeccion_t = esquinas @ direccion
    t = np.linspace(float(proyeccion_t.min()), float(proyeccion_t.max()), 256)

    inicio = bajo - margen
    fin = alto + margen
    rhos = np.arange(inicio, fin + paso, paso)
    perfil = np.empty(rhos.size, dtype=float)
    for i, rho in enumerate(rhos):
        posiciones = rho * normal[None, :] + t[:, None] * direccion[None, :]
        muestras = _muestrear_bilineal(imagen, posiciones[:, 0], posiciones[:, 1])
        validas = muestras[np.isfinite(muestras)]
        # Media, no mediana: el perfil integra luz como el ojo y el sensor, y
        # es la definición que fija `Imag0000.bmp` en 1772,2 / 2067,1 px. La
        # mediana desplazaba la orilla izquierda 4 px hacia afuera.
        perfil[i] = float(np.mean(validas)) if validas.size else np.nan

    con_datos = np.isfinite(perfil)
    if con_datos.sum() < 8:
        return None

    interior_sel = (rhos >= bajo + 0.25 * ancho_nominal) & (
        rhos <= alto - 0.25 * ancho_nominal
    )
    fondo_bajo_sel = rhos <= bajo - 0.5 * margen
    fondo_alto_sel = rhos >= alto + 0.5 * margen
    if not (interior_sel.any() and fondo_bajo_sel.any() and fondo_alto_sel.any()):
        return None

    interior = float(np.median(perfil[interior_sel]))
    fondo_bajo = float(np.median(perfil[fondo_bajo_sel]))
    fondo_alto = float(np.median(perfil[fondo_alto_sel]))
    nivel_bajo = 0.5 * (fondo_bajo + interior)
    nivel_alto = 0.5 * (fondo_alto + interior)

    # Cada orilla se busca desde el fondo hacia adentro: es el cruce donde el
    # trazo empieza a existir, no una marca interna de la franja.
    cruce_bajo = _cruce_por_nivel(rhos, perfil, nivel_bajo)
    cruce_alto = _cruce_por_nivel(rhos[::-1], perfil[::-1], nivel_alto)
    if cruce_bajo is None or cruce_alto is None:
        return None
    if cruce_alto <= cruce_bajo:
        return None

    return BordesTrazo(
        ancho=float(cruce_alto - cruce_bajo),
        centro=float(0.5 * (cruce_bajo + cruce_alto)),
        borde_bajo=float(cruce_bajo),
        borde_alto=float(cruce_alto),
    )


def _recta_en_rho(normal: np.ndarray, rho: float, direccion: np.ndarray) -> np.ndarray:
    """Recta con dirección dada y desplazamiento `rho` sobre la normal.

    El punto de anclaje es `rho * normal`, de modo que su proyección sobre la
    normal vale `rho`: así la recta cae exactamente sobre el cruce medido.
    """
    return np.array(
        [
            float(rho * normal[0]),
            float(rho * normal[1]),
            float(direccion[0]),
            float(direccion[1]),
        ]
    )


def _como_rhos(rhos, nombre: str) -> tuple[float, float]:
    """Valida un par `(rho_bajo, rho_alto)` con `rho_alto > rho_bajo`."""
    try:
        bajo, alto = (float(valor) for valor in rhos)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"{nombre}:: rhos debe ser un par de números (rho_bajo, rho_alto)"
        ) from error
    if not (np.isfinite(bajo) and np.isfinite(alto)) or alto <= bajo:
        raise ValueError(
            f"{nombre}:: rhos debe ser (rho_bajo, rho_alto) con rho_alto > rho_bajo"
        )
    return bajo, alto


def _separar_orillas_por_rho(
    puntos: np.ndarray,
    normal: np.ndarray,
    rho_bajo: float,
    rho_alto: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Divide los puntos por la orilla más cercana, no por el signo del gradiente."""
    proyeccion = puntos @ normal
    ir_a_baja = np.abs(proyeccion - rho_bajo) <= np.abs(proyeccion - rho_alto)
    return puntos[ir_a_baja], puntos[~ir_a_baja]


def medir_trazo(
    puntos: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    theta: float,
    *,
    minimo_puntos: int = 3,
    rhos: Optional[tuple[float, float]] = None,
    imagen: Optional[np.ndarray] = None,
) -> Optional[MedicionTrazo]:
    """Mide el ancho y centro de un trazo grueso.

    Sin `rhos` separa las orillas por el signo de `gradiente · normal` y mide
    el ancho como la distancia perpendicular media entre las dos rectas. Con
    `rhos` asigna cada punto a la orilla más cercana y, si además recibe
    `imagen`, toma el ancho del perfil a media altura del contraste local
    (ver `ancho_por_perfil`): es la medición de un calibrador y no depende de
    la textura interna de la franja.

    Args:
        puntos (np.ndarray): Nube (N, 2) de puntos de borde.
        gx (np.ndarray): Componente X del gradiente en cada punto (N,).
        gy (np.ndarray): Componente Y del gradiente en cada punto (N,).
        theta (float): Dirección del trazo en radianes (del Hough).
        minimo_puntos (int): Mínimo de puntos por orilla para considerarla válida.
        rhos (tuple[float, float] | None): Rhos de las dos orillas, como
            `(rho_bajo, rho_alto)`. Si falta, se separa por gradiente.
        imagen (np.ndarray | None): Imagen 2D de la medición; sólo se usa con
            `rhos` para medir el ancho sobre el perfil.

    Returns:
        MedicionTrazo | None: Medición del trazo si ambas orillas tienen suficientes
            puntos; `None` en caso contrario. Cada medición declara en
            `definicion` la definición que produjo el ancho: `perfil` cuando
            se midió sobre el perfil con `imagen`, `rectas` en el resto de
            los caminos (#214).

    Raises:
        TypeError: si `puntos` no es un numpy.ndarray.
        ValueError: si la forma o los valores de los argumentos son inválidos.
    """
    puntos = _como_puntos(puntos, "medir_trazo")
    gx = _como_gradientes(gx, "medir_trazo")
    gy = _como_gradientes(gy, "medir_trazo")
    theta = float(theta)
    if not np.isfinite(theta):
        raise ValueError("medir_trazo:: theta debe ser finito")

    if not (gx.shape == gy.shape == (puntos.shape[0],)):
        raise ValueError(
            "medir_trazo:: gx y gy deben tener la misma longitud que puntos"
        )

    normal = np.array([np.cos(theta), np.sin(theta)])
    bordes: Optional[BordesTrazo] = None
    if rhos is None:
        if imagen is not None:
            raise ValueError(
                "medir_trazo:: la imagen sólo se usa junto con rhos para medir "
                "el ancho sobre el perfil"
            )
        puntos_a, puntos_b = separar_orillas(puntos, gx, gy, normal)
    else:
        rho_bajo, rho_alto = _como_rhos(rhos, "medir_trazo")
        puntos_a, puntos_b = _separar_orillas_por_rho(
            puntos, normal, rho_bajo, rho_alto
        )
        if imagen is not None:
            bordes = ancho_por_perfil(imagen, theta, rho_bajo, rho_alto)
            if bordes is None:
                # El ancho por perfil y el ancho por rectas son definiciones
                # distintas: si se pidió el perfil y no se puede medir, no hay
                # medición (None). Devolver el número de la otra definición
                # presentaría como pedido algo que no se midió (R2-001).
                return None

    if len(puntos_a) < minimo_puntos or len(puntos_b) < minimo_puntos:
        return None

    linea_a = linea_mc(puntos_a)
    linea_b = linea_mc(puntos_b)

    if bordes is None:
        # Ancho: distancia perpendicular media entre las dos rectas.
        dist_a_a_b = dist_p_recta(puntos_a, linea_b)
        dist_b_a_b = dist_p_recta(puntos_b, linea_a)
        ancho = float(np.mean(np.concatenate([dist_a_a_b, dist_b_a_b])))
    else:
        # Las orillas reportadas son los cruces medidos, no las crestas del
        # gradiente que alimentaron el Hough: una cresta cae fuera del borde
        # visible y la recta dibujada contradiría el ancho medido. La dirección
        # la aporta el ajuste de cada orilla; el rho, el perfil.
        ancho = bordes.ancho
        linea_a = _recta_en_rho(normal, bordes.borde_bajo, linea_a[2:4])
        linea_b = _recta_en_rho(normal, bordes.borde_alto, linea_b[2:4])

    # Centro: recta media derivada (promedio de centros y direcciones). Las
    # direcciones de SVD son unitarias pero su signo es arbitrario: se alinean
    # antes de promediar para que no se cancelen si salen opuestas.
    centro_x = (linea_a[0] + linea_b[0]) / 2
    centro_y = (linea_a[1] + linea_b[1]) / 2
    direccion_a = linea_a[2:4]
    direccion_b = linea_b[2:4]
    if float(np.dot(direccion_a, direccion_b)) < 0.0:
        direccion_b = -direccion_b
    centro_dir = direccion_a + direccion_b
    norma = float(np.hypot(centro_dir[0], centro_dir[1]))
    if norma > 0.0:
        centro_dir = centro_dir / norma
    if bordes is not None:
        # El centro pasa por el punto medio de los dos cruces, con la dirección
        # media de las rectas ajustadas: el ancho y el centro se refieren a la
        # misma referencia sobre la normal.
        base = 0.5 * (linea_a[:2] + linea_b[:2])
        base = base + (bordes.centro - float(base @ normal)) * normal
        centro_x, centro_y = float(base[0]), float(base[1])

    centro = np.array([centro_x, centro_y, centro_dir[0], centro_dir[1]])

    # Procedencia del ancho (#214): el número solo es auditable con la
    # definición que lo produjo. `bordes` sólo existe en el camino del perfil.
    definicion = "perfil" if bordes is not None else "rectas"

    return MedicionTrazo(
        linea_a, linea_b, ancho, centro, puntos_a, puntos_b, definicion
    )


def refinar_bordes_subpixel(
    puntos: np.ndarray,
    gx: np.ndarray,
    gy: np.ndarray,
    magnitud: np.ndarray,
) -> np.ndarray:
    """Refina la posición de los bordes mediante interpolación parabólica.

    Para cada punto (x, y) con gradiente (gx_i, gy_i), se calcula la normal
    n = (gx, gy)/|g| y se muestrea la magnitud en tres puntos a lo largo de
    esta dirección: p0 = p - n, p1 = p, p2 = p + n. Luego se ajusta una
    parábola y se encuentra el desplazamiento subpíxel óptimo.

    Args:
        puntos (np.ndarray): Coordenadas enteras (N, 2) de los puntos de borde.
        gx (np.ndarray): Componente X del gradiente en cada punto (N,).
        gy (np.ndarray): Componente Y del gradiente en cada punto (N,).
        magnitud (np.ndarray): Imagen 2D de magnitud del gradiente.

    Returns:
        np.ndarray: Puntos refinados (N, 2) con coordenadas subpíxel.
    """
    puntos = _como_puntos(puntos, "refinar_bordes_subpixel")
    gx = _como_gradientes(gx, "refinar_bordes_subpixel")
    gy = _como_gradientes(gy, "refinar_bordes_subpixel")

    if not (gx.shape == gy.shape == (puntos.shape[0],)):
        raise ValueError(
            "refinar_bordes_subpixel:: gx y gy deben tener la misma longitud que puntos"
        )

    if magnitud.ndim != 2:
        raise ValueError("refinar_bordes_subpixel:: magnitud debe ser una imagen 2D")

    # Calcular la norma del gradiente
    norma_g = np.hypot(gx, gy)
    
    # Inicializar puntos refinados como copia de los originales
    puntos_refinados = puntos.copy()
    
    # Crear máscara para gradientes válidos (no nulos)
    mascara_valida = norma_g > 1e-12
    
    # Procesar solo los puntos con gradiente significativo
    gx_validos = gx[mascara_valida]
    gy_validos = gy[mascara_valida]
    norma_validos = norma_g[mascara_valida]
    puntos_validos = puntos[mascara_valida]
    
    if len(puntos_validos) == 0:
        return puntos_refinados
    
    # Calcular dirección normal unitaria
    nx = gx_validos / norma_validos
    ny = gy_validos / norma_validos
    
    # Coordenadas de los puntos válidos
    x = puntos_validos[:, 0]
    y = puntos_validos[:, 1]
    
    # Muestrear magnitud en los tres puntos usando interpolación bilineal
    def interpolar(img, px, py):
        """Interpolación bilineal con recorte a los bordes de la imagen."""
        alto, ancho = img.shape
        px = np.clip(px, 0, ancho - 1)
        py = np.clip(py, 0, alto - 1)
        
        x0 = np.floor(px).astype(int)
        x1 = np.minimum(x0 + 1, ancho - 1)
        y0 = np.floor(py).astype(int)
        y1 = np.minimum(y0 + 1, alto - 1)
        
        wa = (x1 - px) * (y1 - py)
        wb = (px - x0) * (y1 - py)
        wc = (x1 - px) * (py - y0)
        wd = (px - x0) * (py - y0)
        
        return (wa * img[y0, x0] +
                wb * img[y0, x1] +
                wc * img[y1, x0] +
                wd * img[y1, x1])
    
    # Puntos para muestreo
    p0_x = x - nx
    p0_y = y - ny
    p1_x = x
    p1_y = y
    p2_x = x + nx
    p2_y = y + ny
    
    # Obtener valores de magnitud
    m0 = interpolar(magnitud, p0_x, p0_y)
    m1 = interpolar(magnitud, p1_x, p1_y)
    m2 = interpolar(magnitud, p2_x, p2_y)
    
    # Calcular desplazamiento parabólico
    denom = m0 - 2 * m1 + m2
    # Evitar división por cero o valores muy pequeños
    mascara_denom = np.abs(denom) > 1e-12
    # También evitar cuando todos los valores son iguales (picos planos)
    mascara_constante = (np.abs(m0 - m1) < 1e-12) & (np.abs(m1 - m2) < 1e-12)
    mascara_valida_offset = mascara_denom & ~mascara_constante
    with np.errstate(divide='ignore', invalid='ignore'):
        d = np.where(mascara_valida_offset, 0.5 * (m0 - m2) / denom, 0.0)

    # Cota: con muestras en -1, 0 y +1, la parábola m(x) = M - a(x - d)^2 tiene
    # a m1 = m(0) como máximo de las tres exactamente cuando |d| <= 0.5
    # (m(0) >= m(+1) <=> d <= 0.5 y m(0) >= m(-1) <=> d >= -0.5). Fuera de ese
    # rango la muestra central NO es el máximo, así que la vecindad no describe
    # un pico único —plateau, borde de imagen o una segunda orilla— y el vértice
    # se dispara: en `600mm_Imag0000.bmp` llega a 125 px y arrastra el ajuste
    # SVD de la orilla. ±0.5 px es entonces el dominio de validez del ajuste y,
    # a la vez, la mitad del espaciado de muestreo: lo máximo que el dato
    # sostiene cuando no hay pico que refinar.
    d = np.clip(d, -0.5, 0.5)
    
    # Aplicar desplazamiento solo donde es significativo
    dx = d * nx
    dy = d * ny
    
    # Actualizar coordenadas refinadas
    indices_validos = np.where(mascara_valida)[0]
    puntos_refinados[indices_validos, 0] += dx
    puntos_refinados[indices_validos, 1] += dy
    
    return puntos_refinados
