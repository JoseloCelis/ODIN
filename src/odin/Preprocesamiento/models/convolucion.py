"""Convolución 1D separable por filas y columnas (etapa ①).

Funciones puras sobre numpy.ndarray. Usado exclusivamente por DerivGauss.
Vectorizadas por rendimiento (#148): shift-and-add sobre los 2nk+1 taps del
kernel, sin bucles por píxel, sin scipy/cv2 y sin trucos de stride.
"""

import numpy as np


def Conv2D(g: np.ndarray, gkr: np.ndarray, gkc: np.ndarray, nk: int, nr: int, nc: int) -> np.ndarray:
    """Convolución separable de `g`: primero filas con `gkr`, luego columnas con `gkc`.

    Salida 'same' con padding de ceros. Devuelve un ndarray (nr, nc) float64
    sin mutar `g`.
    """
    h = _misma_longitud(g[:nr, :nc], gkr, nk, nc, eje=1)
    f = _misma_longitud(h, gkc, nk, nr, eje=0)
    return f


def ConvR(f: np.ndarray, gk: np.ndarray, nk: int, n: int, ir: int) -> np.ndarray:
    """Convolución 1D 'same' de la fila `ir` de `f` con el kernel `gk`.

    Equivale a `np.convolve(fila, gk, mode='same')` con padding de ceros: el
    tap k del kernel pesa sobre el vecino de índice `i + (nk - k)`, es decir
    que los taps con k > nk pesan sobre el vecino izquierdo. Para un kernel
    antisimétrico (`dgk`) invertir el kernel cambia el signo del resultado, así
    que el gradiente apuntaría al revés. Salida de longitud `n` (recorte del
    soporte a [0, n), igual que la implementación por bucles). Devuelve un
    ndarray (1, n) float64 sin mutar `f`.

    `ir` debe estar en [0, f.shape[0]); fuera de rango lanza `IndexError` (una
    fila de salida, nunca un array vacío ni indexación negativa silenciosa).
    `ConvC` protege su contrato con el mismo error.
    """
    filas = int(f.shape[0])
    if not 0 <= ir < filas:
        raise IndexError(
            f"índice de fila fuera de rango: ir={ir}, filas={filas}"
        )
    return _misma_longitud(f[ir:ir + 1, :], gk, nk, n, eje=1)


def ConvC(f: np.ndarray, gk: np.ndarray, nk: int, n: int, ic: int) -> np.ndarray:
    """Convolución 1D 'same' de la columna `ic` de `f` con el kernel `gk`.

    Mismo criterio que ConvR (ver nota ahí). Devuelve un ndarray (1, n)
    float64 sin mutar `f`.
    """
    return _misma_longitud(f[:, ic][None, :], gk, nk, n, eje=1)


def _misma_longitud(fuente: np.ndarray, gk: np.ndarray, nk: int, n: int, eje: int) -> np.ndarray:
    """Convolución 1D 'same' con padding de ceros a lo largo de `eje`.

    Shift-and-add vectorizado: para cada uno de los 2nk+1 taps del kernel se
    acumula `gk[k] * desplazar(fuente, nk - k)` por slicing con relleno de
    ceros, en un array preasignado. No hay bucle por píxel ni copias de la
    imagen completa, y `fuente` nunca se muta.

    Los taps se recorren en orden descendente de k, es decir ascendente del
    desplazamiento d = nk - k, que es exactamente el orden en que la
    referencia por bucles suma los términos (j creciente): así la suma
    flotante coincide bit a bit con la implementación original.
    """
    forma = list(fuente.shape)
    forma[eje] = n
    salida = np.zeros(forma, dtype=np.float64)

    def recorte(inicio: int, fin: int) -> tuple[slice, ...]:
        """Índice de slicing con `eje` fijo a [inicio, fin) y los demás libres."""
        indice = [slice(None)] * fuente.ndim
        indice[eje] = slice(inicio, fin)
        return tuple(indice)

    for k in range(2 * nk, -1, -1):
        d = nk - k
        if abs(d) >= n:
            # Desplazamiento tan grande que su slice quedaría vacío o
            # invertido (índice negativo); el padding de ceros no aporta nada.
            continue
        peso = gk[k]
        if d >= 0:
            # Vecino a la derecha: fuente[d:n] alimenta salida[0:n-d].
            salida[recorte(0, n - d)] += peso * fuente[recorte(d, n)]
        else:
            # Vecino a la izquierda: fuente[0:n+d] alimenta salida[-d:n].
            salida[recorte(-d, n)] += peso * fuente[recorte(0, n + d)]
    return salida
