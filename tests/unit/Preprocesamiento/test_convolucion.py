"""Equivalencia de la convolución separable de la etapa ① (#148).

Las funciones se vectorizaron por rendimiento, pero la semántica debe ser
idéntica a la implementación por bucles de referencia: convolución con padding
de ceros, salida 'same' y kernel en orden invertido (crítico para `dgk`, que es
antisimétrico). La referencia vive acá, en el test, para no depender de la
implementación de producción.
"""

import numpy as np
import pytest

from src.odin.Preprocesamiento.models.convolucion import Conv2D, ConvC, ConvR

RTOL = 1e-12
ATOL = 1e-12


def _convr_ref(f: np.ndarray, gk: np.ndarray, nk: int, n: int, ir: int) -> np.ndarray:
    """Referencia por bucles: fila `ir` de `f`, soporte inclusivo [i-nk, i+nk]."""
    g = np.zeros((1, n))
    for i in range(n):
        s = 0.0
        j0 = max(i - nk, 0)
        j1 = min(i + nk + 1, n)
        for j in range(j0, j1):
            s += f[ir, j] * gk[i - j + nk]
        g[0, i] = s
    return g


def _convc_ref(f: np.ndarray, gk: np.ndarray, nk: int, n: int, ic: int) -> np.ndarray:
    """Referencia por bucles: columna `ic` de `f`, soporte inclusivo [i-nk, i+nk]."""
    g = np.zeros((1, n))
    for i in range(n):
        s = 0.0
        j0 = max(i - nk, 0)
        j1 = min(i + nk + 1, n)
        for j in range(j0, j1):
            s += f[j, ic] * gk[i - j + nk]
        g[0, i] = s
    return g


def _conv2d_ref(
    g: np.ndarray, gkr: np.ndarray, gkc: np.ndarray, nk: int, nr: int, nc: int
) -> np.ndarray:
    """Referencia por bucles: filas con `gkr`, después columnas con `gkc`."""
    h = np.zeros((nr, nc))
    for i in range(nr):
        h[i, :] = _convr_ref(g, gkr, nk, nc, i)
    f = np.zeros((nr, nc))
    for i in range(nc):
        f[:, i] = _convc_ref(h, gkc, nk, nr, i)
    return f


def _gauss(nk: int) -> np.ndarray:
    """Kernel gaussiano simétrico normalizado de radio `nk`."""
    i = np.arange(-nk, nk + 1, dtype=float)
    gk = np.exp(-(i**2) / 2.0)
    return gk / gk.sum()


def _d_gauss(nk: int) -> np.ndarray:
    """Kernel derivada-gaussiana antisimétrico de radio `nk`."""
    i = np.arange(-nk, nk + 1, dtype=float)
    gk = np.exp(-(i**2) / 2.0)
    return -(i / 1.0) * (gk / gk.sum())


def _imagen(nr: int, nc: int, semilla: int = 7) -> np.ndarray:
    return np.random.default_rng(semilla).random((nr, nc)) * 255.0


@pytest.mark.parametrize("nk", [0, 1, 2, 4])
def test_convr_coincide_con_referencia(nk: int) -> None:
    nr, nc = 6, 11
    g = _imagen(nr, nc)
    gk = _d_gauss(nk)
    for ir in range(nr):
        obtenido = ConvR(g, gk, nk, nc, ir)
        esperado = _convr_ref(g, gk, nk, nc, ir)
        assert obtenido.shape == esperado.shape == (1, nc)
        np.testing.assert_allclose(obtenido, esperado, rtol=RTOL, atol=ATOL)


@pytest.mark.parametrize("nk", [0, 1, 2, 4])
def test_convc_coincide_con_referencia(nk: int) -> None:
    nr, nc = 11, 6
    g = _imagen(nr, nc)
    gk = _d_gauss(nk)
    for ic in range(nc):
        obtenido = ConvC(g, gk, nk, nr, ic)
        esperado = _convc_ref(g, gk, nk, nr, ic)
        assert obtenido.shape == esperado.shape == (1, nr)
        np.testing.assert_allclose(obtenido, esperado, rtol=RTOL, atol=ATOL)


@pytest.mark.parametrize("nk", [1, 2, 3])
def test_conv2d_coincide_con_referencia(nk: int) -> None:
    nr, nc = 9, 13
    g = _imagen(nr, nc)
    gk, dgk = _gauss(nk), _d_gauss(nk)

    np.testing.assert_allclose(
        Conv2D(g, dgk, gk, nk, nr, nc),
        _conv2d_ref(g, dgk, gk, nk, nr, nc),
        rtol=RTOL,
        atol=ATOL,
    )
    np.testing.assert_allclose(
        Conv2D(g, gk, dgk, nk, nr, nc),
        _conv2d_ref(g, gk, dgk, nk, nr, nc),
        rtol=RTOL,
        atol=ATOL,
    )


def test_conv2d_kernel_mas_grande_que_la_imagen() -> None:
    """Con nk >= n el soporte se recorta a la imagen; no debe romper ni desalinear."""
    nr, nc = 3, 4
    nk = 5
    g = _imagen(nr, nc)
    gk, dgk = _gauss(nk), _d_gauss(nk)
    np.testing.assert_allclose(
        Conv2D(g, gk, dgk, nk, nr, nc),
        _conv2d_ref(g, gk, dgk, nk, nr, nc),
        rtol=RTOL,
        atol=ATOL,
    )


def test_conv2d_imagen_de_una_sola_fila_y_una_sola_columna() -> None:
    nk = 2
    gk, dgk = _gauss(nk), _d_gauss(nk)
    for forma in [(1, 7), (7, 1)]:
        g = _imagen(*forma)
        nr, nc = forma
        np.testing.assert_allclose(
            Conv2D(g, dgk, gk, nk, nr, nc),
            _conv2d_ref(g, dgk, gk, nk, nr, nc),
            rtol=RTOL,
            atol=ATOL,
        )


def test_convr_no_invierte_el_kernel() -> None:
    """Orientación del kernel contra `np.convolve` (oráculo 1D independiente).

    Si la vectorización flipeara el kernel, `dgk` (antisimétrico) cambiaría de
    signo y el gradiente apuntaría al revés.
    """
    nc, nk = 9, 2
    f = _imagen(1, nc, semilla=3)
    gk = np.array([-1.5, -0.75, 0.0, 0.75, 1.5])  # asimétrico, longitud 2nk+1
    esperado = np.convolve(f[0, :], gk, mode="same")
    np.testing.assert_allclose(ConvR(f, gk, nk, nc, 0)[0, :], esperado, rtol=RTOL, atol=ATOL)


def test_conv2d_preserva_dtype_float64() -> None:
    nr, nc = 4, 4
    nk = 1
    g = np.arange(nr * nc, dtype=np.uint8).reshape(nr, nc)
    salida = Conv2D(g, _gauss(nk), _d_gauss(nk), nk, nr, nc)
    assert salida.dtype == np.float64


def test_conv2d_no_modifica_la_entrada() -> None:
    nr, nc = 6, 6
    nk = 2
    g = _imagen(nr, nc)
    copia = g.copy()
    Conv2D(g, _gauss(nk), _d_gauss(nk), nk, nr, nc)
    np.testing.assert_array_equal(g, copia)


@pytest.mark.parametrize("ir", [0, 5])
def test_convr_conserva_la_forma_de_una_fila_para_indices_validos(ir: int) -> None:
    """S1: con `ir` en [0, nr) la salida es (1, n) y coincide con la referencia."""
    nr, nc, nk = 6, 11, 2
    f = _imagen(nr, nc)
    gk = _gauss(nk)

    salida = ConvR(f, gk, nk, nc, ir)

    assert salida.shape == (1, nc)
    assert np.allclose(salida, _convr_ref(f, gk, nk, nc, ir), rtol=RTOL, atol=ATOL)


@pytest.mark.parametrize("ir", [-1, -6, 6, 99])
def test_convr_rechaza_indices_de_fila_fuera_de_rango(ir: int) -> None:
    """S2: `ir` fuera de [0, nr) falla con IndexError, nunca devuelve (0, n).

    La implementación por bucles levantaba `IndexError` al leer `f[ir, j]`, y
    `ConvC` sigue protegiendo su contrato con el mismo error: la fila y la
    columna no pueden divergir.
    """
    nr, nc, nk = 6, 11, 2
    f = _imagen(nr, nc)
    gk = _gauss(nk)

    with pytest.raises(IndexError):
        ConvR(f, gk, nk, nc, ir)

    with pytest.raises(IndexError):
        ConvC(f, gk, nk, nr, nc)
