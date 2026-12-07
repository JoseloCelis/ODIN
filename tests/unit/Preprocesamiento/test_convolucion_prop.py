"""Property-based tests para la convolución separable de la etapa ① (Hypothesis).

Complementa `test_convolucion.py`: ahí la equivalencia se fija con casos
elegidos a mano (incluidos `nk` mayor que la imagen); acá se generan
dimensiones, radios de kernel y valores arbitrarios para cubrir el espacio
que los ejemplos no alcanzan.

El oráculo es `np.convolve` sobre la convolución completa, recortada por el
centro del kernel: la salida 'same' de estas funciones es exactamente
`convolve(f, gk, 'full')[nk : nk + n]`. Esa identidad vale también cuando el
kernel es más grande que la señal, que es el caso donde el recorte del soporte
a [0, n) y la guarda `abs(d) >= n` importan.
"""

import numpy as np
import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, settings, strategies as st
from hypothesis.extra import numpy as npst

from src.odin.Preprocesamiento.models.convolucion import Conv2D, ConvC, ConvR


def _oraculo_1d(senal: np.ndarray, gk: np.ndarray, nk: int, n: int) -> np.ndarray:
    """Salida 'same' de longitud `n` vía convolución completa centrada."""
    return np.convolve(np.asarray(senal, dtype=float), gk, mode="full")[nk : nk + n]


def _oraculo_2d(
    g: np.ndarray, gkr: np.ndarray, gkc: np.ndarray, nk: int, nr: int, nc: int
) -> np.ndarray:
    h = np.stack([_oraculo_1d(g[i, :], gkr, nk, nc) for i in range(nr)])
    return np.stack([_oraculo_1d(h[:, j], gkc, nk, nr) for j in range(nc)], axis=1)


_kernel = st.data()


@settings(max_examples=40, deadline=None)
@given(
    n=st.integers(min_value=1, max_value=60),
    datos=st.data(),
)
def test_prop_convr_y_convc_coinciden_con_oraculo(n: int, datos: st.DataObject) -> None:
    """ConvR/ConvC a lo largo de `n` con cualquier kernel (incluido nk >= n)."""
    nk = datos.draw(st.integers(min_value=0, max_value=20))
    gk = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=2 * nk + 1,
            elements=st.floats(min_value=-10.0, max_value=10.0, allow_nan=False),
        )
    )

    fila = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=n,
            elements=st.floats(min_value=-255.0, max_value=255.0, allow_nan=False),
        )
    )
    columna = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=n,
            elements=st.floats(min_value=-255.0, max_value=255.0, allow_nan=False),
        )
    )

    # ConvR y ConvC devuelven (1, n): el índice [0] es el vector completo ya
    # convolucionado, no una celda suelta. El assert de forma lo deja explícito.
    obtenido_r = ConvR(fila[None, :], gk, nk, n, 0)[0]
    obtenido_c = ConvC(columna[:, None], gk, nk, n, 0)[0]
    assert obtenido_r.shape == (n,)
    assert obtenido_c.shape == (n,)

    np.testing.assert_allclose(
        obtenido_r,
        _oraculo_1d(fila, gk, nk, n),
        rtol=1e-12,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        obtenido_c,
        _oraculo_1d(columna, gk, nk, n),
        rtol=1e-12,
        atol=1e-12,
    )


@settings(max_examples=25, deadline=None)
@given(
    nr=st.integers(min_value=1, max_value=30),
    nc=st.integers(min_value=1, max_value=30),
    datos=st.data(),
)
def test_prop_conv2d_coincide_con_oraculo(nr: int, nc: int, datos: st.DataObject) -> None:
    """Conv2D (filas después columnas) con radios de kernel arbitrarios."""
    nk = datos.draw(st.integers(min_value=0, max_value=12))
    gkr = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=2 * nk + 1,
            elements=st.floats(min_value=-1.0, max_value=1.0, allow_nan=False),
        )
    )
    gkc = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=2 * nk + 1,
            elements=st.floats(min_value=-1.0, max_value=1.0, allow_nan=False),
        )
    )
    g = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=(nr, nc),
            elements=st.floats(min_value=0.0, max_value=255.0, allow_nan=False),
        )
    )

    np.testing.assert_allclose(
        Conv2D(g, gkr, gkc, nk, nr, nc),
        _oraculo_2d(g, gkr, gkc, nk, nr, nc),
        rtol=1e-12,
        atol=1e-12,
    )


@settings(max_examples=15, deadline=None)
@given(
    n=st.integers(min_value=1, max_value=40),
    datos=st.data(),
)
def test_prop_conv_r_propaga_nan(n: int, datos: st.DataObject) -> None:
    """Un NaN de la señal se propaga igual que en el oráculo, ni más ni menos."""
    nk = datos.draw(st.integers(min_value=0, max_value=6))
    gk = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=2 * nk + 1,
            elements=st.floats(min_value=-1.0, max_value=1.0, allow_nan=False),
        )
    )
    fila = datos.draw(
        npst.arrays(
            dtype=np.float64,
            shape=n,
            elements=st.floats(min_value=0.0, max_value=255.0, allow_nan=False),
        )
    )
    fila[datos.draw(st.integers(min_value=0, max_value=n - 1))] = np.nan

    obtenido = ConvR(fila[None, :], gk, nk, n, 0)[0, :]
    esperado = _oraculo_1d(fila, gk, nk, n)
    np.testing.assert_array_equal(np.isnan(obtenido), np.isnan(esperado))


@settings(max_examples=15, deadline=None)
@given(
    n=st.integers(min_value=1, max_value=30),
    nk=st.integers(min_value=0, max_value=10),
    dtype=st.sampled_from([np.float64, np.int32, np.uint8]),
)
def test_prop_kernel_delta_devuelve_la_senal(n: int, nk: int, dtype) -> None:
    """Un kernel delta en el centro es la identidad: el tap correcto, sin invertir."""
    gk = np.zeros(2 * nk + 1)
    gk[nk] = 1.0
    datos = (np.arange(n, dtype=np.float64) % 97) + 1.0
    senal = datos.astype(dtype)

    obtenido = ConvR(senal[None, :], gk, nk, n, 0)
    assert obtenido.dtype == np.float64
    np.testing.assert_array_equal(obtenido[0, :], senal.astype(np.float64))
