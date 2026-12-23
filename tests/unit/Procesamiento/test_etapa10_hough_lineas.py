"""Etapa ⑩ — houghLines: transformada de Hough para rectas.

Caracterización del comportamiento esperado (spec migracion-lineas-geometria,
S1 y S6):

- Acumulador (rho, theta) con theta en [-pi/2, pi/2] en paso pi/360 y rho
  cuantizado a 0.5 px (S1).
- Cada candidata expone DOS métricas: el conteo de picos agrupados (`p` del
  original, su criterio de selección) y la masa del acumulador sumada sobre
  las celdas del grupo (S1).
- Divergencia deliberada con `houghLines.m` (decisión del usuario,
  2026-12-14): pico = **máximo local** del acumulador (no toda celda sobre el
  umbral), el grupo exige rho y theta cercanos, la dirección del grupo es la
  del pico más votado y se rechazan las candidatas con dispersión angular >
  `MAX_DESV_THETA`.
- Antes de seleccionar, las candidatas se fusionan con `reduce` con
  `sigma = min(2.7 * max(desv_std), MAX_SIGMA_FUSION)` (techo añadido).
- `hough_lineas` devuelve la candidata con más picos agrupados; ante empate,
  la de mayor masa (S1).
- Rechaza `percent` fuera de [0.6, 0.9] y `max_dist_px` menor a 30 (S1).
- El modelo es NumPy puro: no importa gi, Gtk, Gdk, Adw ni cairo (S6).
"""

import re
from dataclasses import FrozenInstanceError
from pathlib import Path

import numpy as np
import pytest

from src.odin.Procesamiento.models.hough_lineas import (
    NUM_THETAS,
    PASO_RHO,
    PASO_THETA,
    CandidatasLineas,
    acumulador_lineas,
    candidatas_lineas,
    direcciones_candidatas,
    hough_lineas,
    reducir_candidatas,
)
# El paquete reexporta la función `hough_lineas`, que tapa al módulo del mismo
# nombre: el helper privado se importa directo de su módulo.
from src.odin.Procesamiento.models.hough_lineas import _delta_angular_escalar

RAIZ = Path(__file__).resolve().parents[3]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _recta_vertical(ancho, alto, x, y0=10, y1=None):
    """Puntos de una recta vertical `x` entre `y0` e `y1` (inclusive)."""
    y1 = alto - 10 if y1 is None else y1
    y = np.arange(y0, y1 + 1, dtype=float)
    return np.column_stack([np.full(y.size, float(x)), y])


def _recta_horizontal(ancho, alto, y, x0=10, x1=None):
    """Puntos de una recta horizontal `y` entre `x0` y `x1` (inclusive)."""
    x1 = ancho - 10 if x1 is None else x1
    x = np.arange(x0, x1 + 1, dtype=float)
    return np.column_stack([x, np.full(x.size, float(y))])


def _recta_diagonal(ancho, alto, x0, x1):
    """Puntos de la recta `y = x` entre `x0` y `x1` (inclusive)."""
    x = np.arange(x0, x1 + 1, dtype=float)
    return np.column_stack([x, x])


def _diag_len(alto, ancho):
    return int(np.ceil(np.hypot(ancho, alto)))


def _candidatas(rhos, thetas, conteos, masas, desviaciones):
    """Construye un `CandidatasLineas` para probar `reducir_candidatas`."""
    return CandidatasLineas(
        rhos=np.asarray(rhos, dtype=float),
        thetas=np.asarray(thetas, dtype=float),
        conteos=np.asarray(conteos, dtype=np.int64),
        masas=np.asarray(masas, dtype=np.int64),
        desviaciones=np.asarray(desviaciones, dtype=float),
    )


# ---------------------------------------------------------------------------
# S1 — acumulador (rho, theta)
# ---------------------------------------------------------------------------

def test_acumulador_forma_dtype_y_pasos():
    alto, ancho = 60, 80
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.array([[10.0, 20.0], [30.0, 40.0]])

    acumulador, rhos, thetas = acumulador_lineas(puntos, imagen)

    assert acumulador.shape == (4 * _diag_len(alto, ancho) + 1, NUM_THETAS)
    assert np.issubdtype(acumulador.dtype, np.integer)
    assert thetas[0] == pytest.approx(-np.pi / 2)
    assert thetas[-1] == pytest.approx(np.pi / 2)
    assert np.allclose(np.diff(thetas), PASO_THETA)
    assert rhos[0] == pytest.approx(-_diag_len(alto, ancho))
    assert rhos[-1] == pytest.approx(_diag_len(alto, ancho))
    assert np.allclose(np.diff(rhos), PASO_RHO)


def test_los_votos_se_conservan():
    """Cada punto vota una vez por cada theta: total = N * 361."""
    alto, ancho = 60, 80
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.array([[10.0, 20.0], [30.0, 40.0], [59.0, 59.0]])

    acumulador, _, _ = acumulador_lineas(puntos, imagen)

    assert acumulador.sum() == puntos.shape[0] * NUM_THETAS
    assert acumulador.max() <= puntos.shape[0]


def test_el_acumulador_es_no_negativo():
    alto, ancho = 40, 40
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.array([[5.0, 5.0], [30.0, 20.0]])

    acumulador, _, _ = acumulador_lineas(puntos, imagen)

    assert np.all(acumulador >= 0)


# ---------------------------------------------------------------------------
# S1 — detección de rectas
# ---------------------------------------------------------------------------

def test_detecta_recta_vertical():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)  # 181 puntos

    rho, theta, conteo, masa, desviacion = hough_lineas(puntos, imagen)

    assert rho == pytest.approx(100.0, abs=0.6)
    assert theta == pytest.approx(0.0, abs=0.02)
    assert conteo == 1
    assert masa == 181
    assert desviacion == pytest.approx(0.0, abs=1e-9)


def test_detecta_recta_diagonal():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_diagonal(ancho, alto, 20, 180)  # 161 puntos

    rho, theta, conteo, masa, desviacion = hough_lineas(puntos, imagen)

    assert theta == pytest.approx(-np.pi / 4, abs=0.02)
    assert rho == pytest.approx(0.0, abs=0.6)
    assert conteo == 1
    assert masa == 161
    assert desviacion == pytest.approx(0.0, abs=1e-9)


def test_recta_horizontal_cae_en_el_borde_de_theta():
    """Con theta en [-pi/2, pi/2], la horizontal tiene dos representaciones."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_horizontal(ancho, alto, 100)  # 181 puntos

    rho, theta, conteo, masa, _ = hough_lineas(puntos, imagen)

    assert abs(rho) == pytest.approx(100.0, abs=0.6)
    assert abs(theta) == pytest.approx(np.pi / 2, abs=0.02)
    assert conteo == 1
    assert masa == 181


def test_recta_con_ruido_aumenta_la_desviacion():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    limpio = _recta_vertical(ancho, alto, 100)
    rng = np.random.default_rng(7)
    y = np.arange(10, 191, dtype=float)
    ruidoso = np.column_stack([100.0 + rng.uniform(-5.0, 5.0, size=y.size), y])

    _, _, _, _, desviacion_limpia = hough_lineas(limpio, imagen)
    rho_ruidoso, _, _, _, desviacion_ruidosa = hough_lineas(ruidoso, imagen)

    assert desviacion_limpia == pytest.approx(0.0, abs=1e-9)
    assert desviacion_ruidosa > 0.5
    assert abs(rho_ruidoso - 100.0) < 10.0


# ---------------------------------------------------------------------------
# S1 — guards de parámetros
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("percent", [0.59, 0.91, -0.1, 1.5, np.nan])
def test_rechaza_percent_fuera_de_rango(percent):
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)

    with pytest.raises(ValueError):
        hough_lineas(puntos, imagen, percent=percent)


@pytest.mark.parametrize("percent", [0.6, 0.9])
def test_acepta_percent_en_los_extremos(percent):
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)

    rho, theta, conteo, masa, _ = hough_lineas(puntos, imagen, percent=percent)

    assert rho == pytest.approx(100.0, abs=0.6)
    assert theta == pytest.approx(0.0, abs=0.02)
    assert conteo == 1
    assert masa == 181


def test_rechaza_max_dist_px_menor_a_30():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)

    with pytest.raises(ValueError):
        hough_lineas(puntos, imagen, max_dist_px=29.9)

    with pytest.raises(ValueError):
        hough_lineas(puntos, imagen, max_dist_px=np.nan)


def test_acepta_max_dist_px_30():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)

    rho, theta, conteo, masa, _ = hough_lineas(puntos, imagen, max_dist_px=30.0)

    assert rho == pytest.approx(100.0, abs=0.6)
    assert theta == pytest.approx(0.0, abs=0.02)
    assert conteo == 1
    assert masa == 181


# ---------------------------------------------------------------------------
# S1 — las dos métricas de la candidata
# ---------------------------------------------------------------------------

def test_candidata_expone_conteo_de_picos_y_masa():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 100)  # 181 puntos

    candidatas = candidatas_lineas(puntos, imagen)

    assert candidatas.rhos.size == 1
    assert candidatas.conteos[0] == 1          # un único pico agrupado
    assert candidatas.masas[0] == 181          # masa = votos del acumulador en ese pico
    assert candidatas.desviaciones[0] == pytest.approx(0.0, abs=1e-9)


def test_la_masa_es_la_suma_de_los_picos_maximos_locales():
    """Pico = máximo local >= umbral; conteo y masa se toman solo de esos picos."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = _recta_vertical(ancho, alto, 40, y0=10, y1=89)  # 80 puntos

    acumulador, _, _ = acumulador_lineas(puntos, imagen)
    umbral = acumulador.max() * 0.6
    pad = np.zeros((acumulador.shape[0] + 2, acumulador.shape[1] + 2), dtype=acumulador.dtype)
    pad[1:-1, 1:-1] = acumulador
    es_maximo = np.ones(acumulador.shape, dtype=bool)
    for df in range(3):
        for dc in range(3):
            if df == 1 and dc == 1:
                continue
            es_maximo &= acumulador >= pad[df:df + acumulador.shape[0], dc:dc + acumulador.shape[1]]
    filas, columnas = np.nonzero(es_maximo & (acumulador >= umbral))
    assert filas.size >= 1
    masa_esperada = int(acumulador[filas, columnas].sum())

    candidatas = candidatas_lineas(puntos, imagen)

    assert candidatas.conteos[0] == filas.size
    assert candidatas.masas[0] == masa_esperada


def test_ranking_por_masa_de_votos():
    """Dos picos en un grupo (misma dirección, masa 160) ganan a un pico suelto (masa 80)."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    vertical_a = _recta_vertical(ancho, alto, 40, y0=10, y1=89)   # 80 puntos
    vertical_b = _recta_vertical(ancho, alto, 55, y0=10, y1=89)   # 80 puntos, 15 px de a
    vertical_c = _recta_vertical(ancho, alto, 150, y0=10, y1=89)  # 80 puntos, lejos
    puntos = np.vstack([vertical_a, vertical_b, vertical_c])

    candidatas = candidatas_lineas(puntos, imagen)
    assert sorted(candidatas.conteos.tolist()) == [1, 2]

    rho, theta, conteo_mejor, masa_mejor, _ = hough_lineas(puntos, imagen)

    assert masa_mejor == 160
    assert conteo_mejor == 2
    assert theta == pytest.approx(0.0, abs=np.radians(1.0))
    assert 40.0 <= rho <= 55.0
    assert masa_mejor == int(candidatas.masas[candidatas.masas.argmax()])


def test_empate_por_conteo_se_resuelve_por_masa():
    """Ambas rectas tienen 1 pico: gana la de mayor masa (la más larga)."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    larga = _recta_vertical(ancho, alto, 40)                     # 181 puntos
    corta = _recta_vertical(ancho, alto, 120, y0=25, y1=174)     # 150 puntos
    puntos = np.vstack([larga, corta])

    rho, theta, conteo, masa, _ = hough_lineas(puntos, imagen)

    assert rho == pytest.approx(40.0, abs=0.6)
    assert conteo == 1
    assert masa == 181


# ---------------------------------------------------------------------------
# S1 — agrupación de picos y desviación estándar de rho
# ---------------------------------------------------------------------------

def test_dos_rectas_separadas_generan_dos_candidatas():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack([
        _recta_vertical(ancho, alto, 40),
        _recta_vertical(ancho, alto, 120),
    ])

    candidatas = candidatas_lineas(puntos, imagen)

    assert candidatas.rhos.size == 2
    assert set(np.round(candidatas.rhos, 1)) == {40.0, 120.0}
    assert np.all(candidatas.conteos == 1)
    assert np.all(candidatas.masas == 181)


def test_dos_rectas_cercanas_se_unen_con_max_dist_grande():
    """Con max_dist_px grande las dos rectas caen en un grupo, pero ese grupo
    abarca 80 px de rho (desv ≈ 56,6 px > MAX_DESV_RHO) y se rechaza: no es una
    recta. Con el max_dist por defecto son dos candidatas separadas."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack([
        _recta_vertical(ancho, alto, 40),
        _recta_vertical(ancho, alto, 120),
    ])

    candidatas = candidatas_lineas(puntos, imagen, max_dist_px=90.0)
    assert candidatas.rhos.size == 0  # grupo con desv 56,6 px > MAX_DESV_RHO: se rechaza

    separadas = candidatas_lineas(puntos, imagen)  # max_dist_px = 30 por defecto
    assert separadas.rhos.size == 2
    assert separadas.conteos.tolist() == [1, 1]


def test_hough_lineas_cuadra_con_la_candidata_de_mas_picos():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack([
        _recta_vertical(ancho, alto, 40),
        _recta_vertical(ancho, alto, 120, y0=25, y1=174),
    ])

    candidatas = candidatas_lineas(puntos, imagen)
    rho, theta, conteo_mejor, masa_mejor, desviacion = hough_lineas(puntos, imagen)

    orden = np.lexsort((-candidatas.masas, -candidatas.conteos))
    indice = int(orden[0])
    assert rho == pytest.approx(candidatas.rhos[indice])
    assert theta == pytest.approx(candidatas.thetas[indice])
    assert conteo_mejor == int(candidatas.conteos[indice])
    assert masa_mejor == int(candidatas.masas[indice])
    assert desviacion == pytest.approx(candidatas.desviaciones[indice])


# ---------------------------------------------------------------------------
# S1 — reduce (fusión de candidatas cercanas)
# ---------------------------------------------------------------------------

def test_reducir_fusiona_candidatas_cercanas():
    candidatas = _candidatas(
        rhos=[40.0, 45.0],
        thetas=[0.0, 0.0],
        conteos=[3, 2],
        masas=[100, 80],
        desviaciones=[1.0, 1.0],
    )

    fusion = reducir_candidatas(candidatas, sigma=10.0)

    assert fusion.rhos.size == 1
    assert fusion.rhos[0] == pytest.approx(42.5)
    assert fusion.conteos[0] == 5
    assert fusion.masas[0] == 180


def test_reducir_no_fusiona_candidatas_lejanas():
    candidatas = _candidatas(
        rhos=[40.0, 120.0],
        thetas=[0.0, 0.1],
        conteos=[3, 2],
        masas=[100, 80],
        desviaciones=[1.0, 1.0],
    )

    fusion = reducir_candidatas(candidatas, sigma=30.0)

    assert fusion.rhos.size == 2
    assert np.allclose(fusion.rhos, [40.0, 120.0])
    assert np.array_equal(fusion.conteos, [3, 2])
    assert np.array_equal(fusion.masas, [100, 80])


def test_reducir_combina_conteo_y_masa():
    candidatas = _candidatas(
        rhos=[10.0, 15.0, 100.0],
        thetas=[0.0, 0.0, 0.2],
        conteos=[3, 2, 4],
        masas=[100, 80, 90],
        desviaciones=[1.0, 1.0, 2.0],
    )

    fusion = reducir_candidatas(candidatas, sigma=10.0)

    assert fusion.rhos.size == 2
    assert fusion.rhos[0] == pytest.approx(12.5)
    assert fusion.conteos[0] == 5
    assert fusion.masas[0] == 180
    assert fusion.rhos[1] == pytest.approx(100.0)
    assert fusion.conteos[1] == 4
    assert fusion.masas[1] == 90


def test_reducir_una_sola_candidata_la_devuelve_igual():
    candidatas = _candidatas(
        rhos=[55.0],
        thetas=[0.3],
        conteos=[7],
        masas=[123],
        desviaciones=[4.0],
    )

    fusion = reducir_candidatas(candidatas, sigma=50.0)

    assert np.allclose(fusion.rhos, [55.0])
    assert np.array_equal(fusion.conteos, [7])
    assert np.array_equal(fusion.masas, [123])


def test_hough_lineas_aplica_reduce_antes_de_seleccionar():
    """Con candidatas que sí se fusionan: el resultado es el fusionado."""
    rng = np.random.default_rng(1)
    n_ruido, ruido, x_limpia, n_limpia = 1500, 120, 230, 10
    alto = 10 + max(n_ruido, n_limpia) + 10
    ancho = 300
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    y1 = np.arange(10, 10 + n_ruido, dtype=float)
    ruidoso = np.column_stack([100.0 + rng.uniform(-ruido, ruido, size=y1.size), y1])
    y2 = np.arange(10, 10 + n_limpia, dtype=float)
    limpia = np.column_stack([np.full(y2.size, float(x_limpia)), y2])
    puntos = np.vstack([ruidoso, limpia])

    candidatas = candidatas_lineas(puntos, imagen)
    sigma = 2.7 * float(candidatas.desviaciones.max())
    fusion = reducir_candidatas(candidatas, sigma)
    assert fusion.rhos.size < candidatas.rhos.size  # la fusión realmente ocurre

    orden = np.lexsort((-fusion.masas, -fusion.conteos))
    indice = int(orden[0])

    rho, theta, conteo_mejor, masa_mejor, desviacion = hough_lineas(puntos, imagen)

    assert rho == pytest.approx(float(fusion.rhos[indice]))
    assert theta == pytest.approx(float(fusion.thetas[indice]))
    assert conteo_mejor == int(fusion.conteos[indice])
    assert masa_mejor == int(fusion.masas[indice])
    assert desviacion == pytest.approx(float(fusion.desviaciones[indice]))


# ---------------------------------------------------------------------------
# S1 — casos degenerados
# ---------------------------------------------------------------------------

def test_sin_puntos_no_devuelve_candidatas():
    imagen = np.zeros((50, 50), dtype=np.uint8)
    puntos = np.empty((0, 2), dtype=float)

    candidatas = candidatas_lineas(puntos, imagen)

    assert candidatas.rhos.size == 0
    assert candidatas.thetas.size == 0
    assert candidatas.conteos.size == 0
    assert candidatas.masas.size == 0
    assert candidatas.desviaciones.size == 0
    assert hough_lineas(puntos, imagen) is None


def test_una_imagen_de_un_solo_pixel_no_lanza_excepcion():
    imagen = np.zeros((1, 1), dtype=np.uint8)
    puntos = np.array([[0.0, 0.0]])

    acumulador, rhos, thetas = acumulador_lineas(puntos, imagen)

    assert acumulador.shape == (4 * _diag_len(1, 1) + 1, NUM_THETAS)
    assert acumulador.sum() == NUM_THETAS
    assert rhos.size == 4 * _diag_len(1, 1) + 1


def test_rechaza_puntos_no_finitos():
    imagen = np.zeros((50, 50), dtype=np.uint8)

    with pytest.raises(ValueError):
        hough_lineas(np.array([[1.0, np.nan], [2.0, 3.0]]), imagen)

    with pytest.raises(ValueError):
        hough_lineas(np.array([[np.inf, 1.0]]), imagen)


def test_rechaza_puntos_de_shape_invalido():
    imagen = np.zeros((50, 50), dtype=np.uint8)

    with pytest.raises(ValueError):
        hough_lineas(np.array([1.0, 2.0]), imagen)

    with pytest.raises(ValueError):
        hough_lineas(np.array([[1.0, 2.0, 3.0]]), imagen)


def test_rechaza_imagen_no_matricial():
    puntos = np.array([[1.0, 2.0]])

    with pytest.raises(ValueError):
        hough_lineas(puntos, np.zeros((10, 10, 3), dtype=np.uint8))


# ---------------------------------------------------------------------------
# S6 — aislamiento de la capa de modelo
# ---------------------------------------------------------------------------

def test_candidatas_es_un_dataclass_inmutable():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    candidatas = candidatas_lineas(_recta_vertical(ancho, alto, 100), imagen)

    assert hasattr(CandidatasLineas, "__slots__")
    assert hasattr(candidatas, "__dataclass_fields__")
    with pytest.raises(FrozenInstanceError):
        candidatas.rhos = np.array([1.0])


def test_el_modelo_no_importa_capas_de_ui():
    ruta = RAIZ / "src" / "odin" / "Procesamiento" / "models" / "hough_lineas.py"
    fuente = ruta.read_text(encoding="utf-8")

    importados = re.findall(
        r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", fuente, re.MULTILINE
    )
    prohibidos = {"gi", "cairo", "Gtk", "Gdk", "Adw"}

    assert not (set(importados) & prohibidos)


# ---------------------------------------------------------------------------
# Divergencia deliberada con el original: la dirección devuelta debe existir
# ---------------------------------------------------------------------------

def _recta_por_rho_theta(rho: float, theta: float, alto: int, ancho: int) -> np.ndarray:
    """Puntos de la recta `x*cos(theta) + y*sin(theta) = rho` dentro de la imagen."""
    coseno, seno = np.cos(theta), np.sin(theta)
    y = np.arange(0, alto, dtype=float)
    if abs(seno) > 1e-9:
        x = (rho - y * seno) / coseno
    else:
        x = np.full(alto, rho / coseno, dtype=float)
    dentro = (x >= 0) & (x < ancho) & (y >= 0) & (y < alto)
    return np.column_stack([x[dentro], y[dentro]])


def test_no_devuelve_una_direccion_que_no_esta_en_los_datos():
    """Dos rectas de direcciones distintas no pueden promediarse en una tercera.

    `houghLines.m:76` agrupa los picos solo por rho, así que dos rectas con el
    mismo rho y direcciones distintas caen en el mismo grupo y su theta sale del
    promedio angular: una recta que no existe en la imagen. En el BMP real ese
    promedio fue `theta` 8,20° con desviación de 2004,6 px. Divergencia
    deliberada con el original (decisión del usuario, 2026-12-14).
    """
    alto, ancho = 1200, 1200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    direcciones = (0.10, -0.10)
    puntos = np.vstack(
        [_recta_por_rho_theta(600.0, theta, alto, ancho) for theta in direcciones]
    )

    resultado = hough_lineas(puntos, imagen)

    assert resultado is not None
    theta = resultado[1]
    assert any(abs(theta - real) < np.radians(1.0) for real in direcciones), (
        "theta devuelto "
        f"{np.degrees(theta):.2f}° no es ninguna de las direcciones reales "
        f"{sorted(round(float(np.degrees(real)), 2) for real in direcciones)}"
    )


def test_dos_orillas_paralelas_no_se_promedian_en_un_rho_intermedio():
    """Un trazo de 291 px tiene dos orillas: la candidata no puede caer entre ellas."""
    alto, ancho = 1200, 1200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    orillas = (100.0, 391.0)
    puntos = np.vstack(
        [_recta_por_rho_theta(rho, 0.0, alto, ancho) for rho in orillas]
    )

    resultado = hough_lineas(puntos, imagen)

    assert resultado is not None
    rho = resultado[0]
    assert min(abs(rho - orilla) for orilla in orillas) <= 2.0, (
        f"rho devuelto {rho:.1f} px no es ninguna orilla real {orillas}"
    )


def test_ninguna_candidata_tiene_direccion_intermedia_inexistente():
    """Con dos direcciones reales a ±5,73° ninguna candidata puede tener |theta| chico."""
    alto, ancho = 1200, 1200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack(
        [_recta_por_rho_theta(600.0, theta, alto, ancho) for theta in (0.10, -0.10)]
    )

    candidatas = candidatas_lineas(puntos, imagen)

    assert candidatas.rhos.size >= 1
    assert np.all(np.abs(candidatas.thetas) > np.radians(3.0)), (
        "hay candidatas con theta intermedio: "
        f"{np.round(np.degrees(candidatas.thetas), 2)}"
    )


def test_rechaza_candidata_con_dispersion_angular_alta():
    """30 rectas del mismo rho con direcciones de 0° a 43,5° forman un grupo con
    dispersión angular > `MAX_DESV_THETA`: se rechaza (falla cerrado) y no queda
    ninguna candidata. Una recta real, en cambio, sí sobrevive."""
    alto, ancho = 1200, 1200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    dispersas = np.vstack(
        [_recta_por_rho_theta(600.0, np.radians(1.5 * k), alto, ancho) for k in range(30)]
    )
    real = _recta_por_rho_theta(600.0, np.radians(1.15), alto, ancho)

    assert candidatas_lineas(dispersas, imagen).rhos.size == 0
    assert candidatas_lineas(real, imagen).rhos.size >= 1


def test_reducir_no_fusiona_direcciones_distintas():
    """Dos candidatas a 5 px en rho pero a 0,5 rad en theta no se fusionan."""
    candidatas = _candidatas(
        rhos=[100.0, 105.0],
        thetas=[0.0, 0.5],
        conteos=[3, 4],
        masas=[30, 40],
        desviaciones=[0.0, 0.0],
    )

    fusion = reducir_candidatas(candidatas, 60.0)

    assert fusion.rhos.size == 2


def test_reducir_toma_la_direccion_de_la_candidata_de_mayor_masa():
    """Al fusionar, theta sale de la candidata más votada, no de la media angular."""
    candidatas = _candidatas(
        rhos=[100.0, 105.0],
        thetas=[0.0, 0.01],
        conteos=[3, 4],
        masas=[30, 40],
        desviaciones=[0.0, 0.0],
    )

    fusion = reducir_candidatas(candidatas, 60.0)

    assert fusion.rhos.size == 1
    assert fusion.thetas[0] == pytest.approx(0.01)
    assert fusion.conteos[0] == 7
    assert fusion.masas[0] == 70


# ---------------------------------------------------------------------------
# Direcciones candidatas (probar varias direcciones, no solo la de mayor masa)
# ---------------------------------------------------------------------------

def test_direcciones_candidatas_devuelve_direcciones_separadas_por_masa():
    """Una escena con recta vertical y horizontal fuerte devuelve ambas direcciones."""
    alto, ancho = 400, 400
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    vertical = _recta_vertical(ancho, alto, 100)          # 391 puntos, theta 0
    horizontal = _recta_horizontal(ancho, alto, 200)       # 391 puntos, theta 90°
    puntos = np.vstack([vertical, horizontal])

    direcciones = direcciones_candidatas(puntos, imagen)

    assert len(direcciones) == 2
    assert {round(abs(np.degrees(d[1]))) for d in direcciones} == {0, 90}
    # Ordenadas por masa descendente.
    assert direcciones[0][3] >= direcciones[1][3]


def test_la_separacion_angular_escalar_devuelve_un_float_de_python():
    """`float()` sobre un array de tamaño uno no es portable entre versiones.

    En numpy anteriores a 1.25 esa conversión lanza `TypeError` (fue el fallo
    del CI), mientras que las nuevas sólo la deprecan. La comparación escalar
    del bucle no puede pasar por un array: este test fija que devuelve un
    `float` de Python.
    """
    cerca_de_pi = _delta_angular_escalar(0.05, np.pi - 0.05)
    opuestas = _delta_angular_escalar(0.0, np.pi / 2)

    assert isinstance(cerca_de_pi, float)
    assert not isinstance(cerca_de_pi, np.ndarray)
    assert cerca_de_pi == pytest.approx(0.1, abs=1e-9)
    assert opuestas == pytest.approx(np.pi / 2, abs=1e-9)


def test_direcciones_candidatas_no_repeta_direcciones_cercanas():
    """Dos candidatas a 0° y 5° son la misma dirección: solo cuenta la de mayor masa."""
    alto, ancho = 400, 400
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    fuerte = _recta_vertical(ancho, alto, 100)            # theta 0, 381 puntos
    y_corta = np.arange(0, 60, dtype=float)               # recta a 5° con pocos puntos
    debil = np.column_stack(
        [(300.0 - y_corta * np.sin(np.radians(5.0))) / np.cos(np.radians(5.0)), y_corta]
    )
    puntos = np.vstack([fuerte, debil])

    direcciones = direcciones_candidatas(puntos, imagen, separacion_min=np.radians(15.0))

    assert len(direcciones) == 1
    assert abs(direcciones[0][1]) < np.radians(1.0)


def test_direcciones_candidatas_vacia_sin_puntos():
    imagen = np.zeros((50, 50), dtype=np.uint8)
    puntos = np.empty((0, 2), dtype=float)

    assert direcciones_candidatas(puntos, imagen) == []


# ---------------------------------------------------------------------------
# Votos ponderados por magnitud (T3)
# ---------------------------------------------------------------------------

def test_acumulador_lineas_pondera_los_votos_con_pesos():
    """La suma del acumulador es la suma de pesos, no el número de puntos."""
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack([
        _recta_vertical(ancho, alto, 40, y0=10, y1=89),
        _recta_vertical(ancho, alto, 140, y0=10, y1=89),
    ])
    pesos = np.concatenate([np.full(80, 0.25), np.full(80, 1.0)])

    acumulador, _, _ = acumulador_lineas(puntos, imagen, pesos=pesos)

    assert acumulador.sum() == pytest.approx((80 * 0.25 + 80 * 1.0) * NUM_THETAS)


def test_hough_lineas_elige_la_recta_de_mayor_masa_ponderada():
    alto, ancho = 200, 200
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    puntos = np.vstack([
        _recta_vertical(ancho, alto, 40, y0=10, y1=89),
        _recta_vertical(ancho, alto, 140, y0=10, y1=89),
    ])
    pesos = np.concatenate([np.full(80, 0.25), np.full(80, 1.0)])

    rho, theta, _, masa, _ = hough_lineas(puntos, imagen, pesos=pesos)

    assert rho == pytest.approx(140.0, abs=0.6)
    assert theta == pytest.approx(0.0, abs=0.02)
    assert masa == pytest.approx(80.0)


def test_direcciones_candidatas_pondera_por_masa_con_pesos():
    alto, ancho = 300, 300
    imagen = np.zeros((alto, ancho), dtype=np.uint8)
    horizontal_fuerte = _recta_horizontal(ancho, alto, 150, x0=20, x1=219)
    vertical_debil = _recta_vertical(ancho, alto, 50, y0=20, y1=219)
    puntos = np.vstack([horizontal_fuerte, vertical_debil])
    pesos = np.concatenate([
        np.full(horizontal_fuerte.shape[0], 1.0),
        np.full(vertical_debil.shape[0], 0.75),
    ])

    direcciones = direcciones_candidatas(puntos, imagen, pesos=pesos)

    assert len(direcciones) == 2
    assert abs(np.degrees(direcciones[0][1])) == pytest.approx(90.0, abs=1.0)


def test_hough_rechaza_pesos_de_longitud_distinta():
    imagen = np.zeros((100, 100), dtype=np.uint8)
    puntos = _recta_vertical(100, 100, 50)

    with pytest.raises(ValueError):
        hough_lineas(puntos, imagen, pesos=np.ones(3))
