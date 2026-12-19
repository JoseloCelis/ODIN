"""Etapa ⑪ — Hough de rectas por bloques: equivalencia y pico de memoria.

Fix del issue #221 (spec `odd/tasks/hough-memoria-bloques.md`, S1/S2): la
votación vectorizada original creaba dos matrices `(N, 361)` (float64 +
int64) y con 733.393 bordes el pico llegaba a ≈3,95 GiB, matando el proceso
(OOM / swap masivo en WSL).

Estos tests fijan:

- **Equivalencia (S2):** la acumulación por bloques devuelve exactamente el
  mismo acumulador que la implementación de referencia vectorizada (sin
  bloques), copiada aquí como `_acumulador_referencia`: puntos aleatorios,
  casos borde (0/1 punto, bordes de imagen, índices rho limítrofes con
  clip) y más puntos que un bloque.
- **Pico de memoria (S1):** con N grande sobre una imagen de 3840×2748, el
  pico de `acumulador_lineas` medido con `tracemalloc` debe quedar por
  debajo de 300 MiB. Con la votación sin bloques el pico supera los 577
  MiB para N = 100.000 y el test falla (RED del issue #221).
- **Integración (S2):** `direcciones_candidatas` y `hough_lineas` producen
  las mismas candidatas (rho, θ, conteo, masa, desviación y orden) antes y
  después del cambio.
"""

import importlib
import tracemalloc

import numpy as np
import pytest

from src.odin.Procesamiento.models.hough_lineas import (
    NUM_THETAS,
    PASO_RHO,
    acumulador_lineas,
    direcciones_candidatas,
    hough_lineas,
)

# El paquete reexporta la función `hough_lineas`, que tapa al módulo del
# mismo nombre: el módulo se obtiene por importlib para poder parchear
# `acumulador_lineas` y ejecutar la API «antes» del fix.
modulo_hough = importlib.import_module("src.odin.Procesamiento.models.hough_lineas")

# Límite de S1: pico de la etapa ⑪ < 300 MiB.
LIMITE_PICO_BYTES = 300 * 1024 * 1024
# Tamaño de bloque fijado en T2 (spec `odd/tasks/hough-memoria-bloques.md`).
PUNTOS_POR_BLOQUE = 32_768
# Puntos del test de pico: con la votación sin bloques da ≈577 MiB > 300.
N_PICO = 100_000
# Imagen real del issue #221: 3840×2748 (10,6 MP).
ALTO_REAL, ANCHO_REAL = 2748, 3840


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _acumulador_referencia(puntos, imagen):
    """Votación vectorizada original SIN bloques: el «antes» del fix #221.

    Copia fiel de `acumulador_lineas` antes de votar por bloques; los tests
    de equivalencia comparan la implementación bajo prueba contra esta.
    """
    arr = np.asarray(puntos, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError("hough_lineas:: puntos debe ser un arreglo (N, 2)")
    if not np.isfinite(arr).all():
        raise ValueError("hough_lineas:: los puntos deben ser finitos")
    img = np.asarray(imagen)
    if img.ndim != 2:
        raise ValueError("hough_lineas:: imagen debe ser una matriz 2D")
    alto, ancho = int(img.shape[0]), int(img.shape[1])
    diag_len = int(np.ceil(np.hypot(ancho, alto)))
    num_rho = 4 * diag_len + 1
    rhos = -diag_len + PASO_RHO * np.arange(num_rho, dtype=float)
    thetas = np.linspace(-np.pi / 2.0, np.pi / 2.0, NUM_THETAS)
    acumulador = np.zeros((num_rho, NUM_THETAS), dtype=np.int64)
    if arr.shape[0] == 0:
        return acumulador, rhos, thetas
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    x = arr[:, 0]
    y = arr[:, 1]
    rho_real = x[:, None] * cos_t[None, :] + y[:, None] * sin_t[None, :]
    idx_rho = np.rint(rho_real / PASO_RHO).astype(np.int64) + 2 * diag_len
    np.clip(idx_rho, 0, num_rho - 1, out=idx_rho)
    idx_theta = np.broadcast_to(np.arange(NUM_THETAS), idx_rho.shape)
    np.add.at(acumulador, (idx_rho, idx_theta), 1)
    return acumulador, rhos, thetas


def _misma_acumulacion(puntos, imagen):
    """Compara la acumulación bajo prueba contra la referencia, exacta."""
    esperado = _acumulador_referencia(puntos, imagen)
    obtenido = acumulador_lineas(puntos, imagen)

    assert obtenido[0].shape == esperado[0].shape
    assert obtenido[0].dtype == esperado[0].dtype == np.int64
    assert np.array_equal(obtenido[1], esperado[1])
    assert np.array_equal(obtenido[2], esperado[2])
    assert np.array_equal(obtenido[0], esperado[0])


def _escena_candidatas():
    """Escena con rectas vertical, horizontal, diagonal y ruido uniforme."""
    alto, ancho = 400, 400
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    rng = np.random.default_rng(221)
    vertical = np.column_stack(
        [np.full(360, 100.0), np.arange(20, 380, dtype=float)]
    )
    horizontal = np.column_stack(
        [np.arange(20, 380, dtype=float), np.full(360, 200.0)]
    )
    diagonal = np.column_stack(
        [np.arange(20, 380, dtype=float), np.arange(20, 380, dtype=float)]
    )
    ruido = np.column_stack(
        [rng.uniform(0, ancho - 1, 400), rng.uniform(0, alto - 1, 400)]
    )
    puntos = np.vstack([vertical, horizontal, diagonal, ruido])
    return puntos, imagen


# ---------------------------------------------------------------------------
# Equivalencia (S2): bloques vs. referencia vectorizada sin bloques
# ---------------------------------------------------------------------------

def test_equivalencia_puntos_aleatorios():
    """7.000 puntos aleatorios en una imagen chica acumulan idéntico."""
    rng = np.random.default_rng(221)
    alto, ancho = 240, 320
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.column_stack(
        [rng.uniform(0, ancho - 1, 7_000), rng.uniform(0, alto - 1, 7_000)]
    )

    _misma_acumulacion(puntos, imagen)


@pytest.mark.parametrize(
    "puntos",
    [
        np.empty((0, 2), dtype=float),
        np.array([[12.0, 34.0]]),
        # Esquinas exactas de la imagen (bordes incluidos).
        np.array([[0.0, 0.0], [319.0, 0.0], [0.0, 239.0], [319.0, 239.0]]),
        # Coordenadas fraccionarias sobre mitades de bin (rint).
        np.array([[0.5, 0.5], [10.25, 20.75], [318.75, 238.25]]),
        # Fuera de la imagen: rho fuera de rango, dispara el clip de idx_rho.
        np.array([[-1_000.0, -1_000.0], [10_000.0, 10_000.0]]),
        # Clip en ambos extremos de la fila rho (índice 0 y num_rho - 1).
        np.array([[-1_000.5, 3.5], [5_000.25, -2_000.75]]),
    ],
    ids=[
        "cero_puntos",
        "un_punto",
        "esquinas_de_la_imagen",
        "coordenadas_fraccionarias",
        "fuera_de_la_imagen_con_clip",
        "clip_en_ambos_extremos",
    ],
)
def test_equivalencia_casos_borde(puntos):
    """Casos borde: vacío, unitario, bordes de imagen y rho limítrofe."""
    imagen = np.zeros((240, 320), dtype=np.uint8)

    _misma_acumulacion(puntos, imagen)


def test_equivalencia_mas_puntos_que_un_bloque():
    """N = bloque + 513 cruza el corte de bloque sin cambiar el resultado."""
    rng = np.random.default_rng(2212)
    alto, ancho = 120, 160
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    n = PUNTOS_POR_BLOQUE + 513
    puntos = np.column_stack(
        [rng.uniform(0, ancho - 1, n), rng.uniform(0, alto - 1, n)]
    )
    # Punto duplicado justo en el corte de bloque: si el orden de votos o el
    # recuento por bloque se rompen, esta celda deja de coincidir.
    puntos[PUNTOS_POR_BLOQUE] = puntos[PUNTOS_POR_BLOQUE - 1]

    _misma_acumulacion(puntos, imagen)


# ---------------------------------------------------------------------------
# Pico de memoria (S1): < 300 MiB con N grande
# ---------------------------------------------------------------------------

def test_pico_de_memoria_de_la_etapa():
    """S1: la etapa ⑪ con N grande queda por debajo de 300 MiB (tracemalloc).

    Con la votación sin bloques, dos matrices (N, 361) de 8 bytes dan
    ≈577 MiB para N = 100.000 y este test falla (RED del issue #221).
    """
    rng = np.random.default_rng(221)
    imagen = np.zeros((ALTO_REAL, ANCHO_REAL), dtype=np.uint8)
    puntos = np.column_stack(
        [rng.uniform(0, ANCHO_REAL - 1, N_PICO), rng.uniform(0, ALTO_REAL - 1, N_PICO)]
    )

    # Imagen y puntos se asignan fuera de la medición: sólo se mide la etapa.
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        acumulador_lineas(puntos, imagen)
        _, pico = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert pico < LIMITE_PICO_BYTES, (
        f"pico de memoria {pico / (1024 * 1024):.1f} MiB con N = {N_PICO} "
        f"(límite {LIMITE_PICO_BYTES // (1024 * 1024)} MiB)"
    )


# ---------------------------------------------------------------------------
# Integración (S2): misma API, mismas candidatas antes y después
# ---------------------------------------------------------------------------

def test_direcciones_candidatas_antes_y_despues_son_identicas(monkeypatch):
    """S2: mismas candidatas (rho, θ, conteo, masa, desviación y orden)."""
    puntos, imagen = _escena_candidatas()

    # «Después»: la implementación bajo prueba (votación por bloques).
    despues = direcciones_candidatas(puntos, imagen)
    # «Antes»: la misma API con la referencia vectorizada sin bloques.
    monkeypatch.setattr(modulo_hough, "acumulador_lineas", _acumulador_referencia)
    antes = direcciones_candidatas(puntos, imagen)

    assert antes, "la escena debe producir candidatas para comparar"
    assert len(antes) == len(despues)
    assert np.array_equal(np.asarray(antes), np.asarray(despues))


def test_hough_lineas_antes_y_despues_son_identicas(monkeypatch):
    """S2: `hough_lineas` devuelve el mismo tuple antes y después."""
    puntos, imagen = _escena_candidatas()

    despues = hough_lineas(puntos, imagen)
    monkeypatch.setattr(modulo_hough, "acumulador_lineas", _acumulador_referencia)
    antes = hough_lineas(puntos, imagen)

    assert antes is not None, "la escena debe producir una candidata"
    assert antes == despues
