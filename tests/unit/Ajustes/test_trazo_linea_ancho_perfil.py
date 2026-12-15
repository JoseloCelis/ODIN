"""Etapa ⑫ — ancho del trazo medido sobre el perfil (issue #208).

Cubre S1-S5 de `odd/tasks/ancho-trazo-perfil.md`:
  - S1/S4: ancho a media altura del contraste local, sobre el perfil a lo
    largo de la normal, con cruces interpolados (subpíxel).
  - S2: cada punto se asigna a la orilla más cercana por rho, no por el signo
    del gradiente (en `Imag0000.bmp` el signo mezcla las dos orillas).
  - S3: el fondo se estima por lado (los fondos de una foto real no coinciden).
  - S5: sin `rhos`/`imagen`, `medir_trazo` conserva su contrato anterior.

Las imágenes son sintéticas: ningún test depende de una foto externa.
"""

import numpy as np
import pytest

from src.odin.Ajustes.models.trazo_linea import (
    MedicionTrazo,
    ancho_por_perfil,
    medir_trazo,
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _imagen_banda(
    alto=160,
    ancho=200,
    rho_bajo=60.0,
    rho_alto=100.0,
    interior=20,
    fondo_bajo=200,
    fondo_alto=200,
    theta=0.0,
):
    """Imagen con una banda de intensidad `interior` entre dos rhos.

    El fondo puede diferir a cada lado del trazo, y `theta` inclina la banda:
    la condición es `rho_bajo <= x*cos + y*sin < rho_alto`.
    """
    ys, xs = np.mgrid[0:alto, 0:ancho]
    proyeccion = xs * np.cos(theta) + ys * np.sin(theta)
    imagen = np.where(proyeccion < rho_bajo, fondo_bajo, fondo_alto)
    dentro = (proyeccion >= rho_bajo) & (proyeccion < rho_alto)
    imagen = np.where(dentro, interior, imagen)
    return imagen.astype(np.uint8)


def _puntos_en_rho(rho, theta=0.0, n=40, desde=0.0, hasta=120.0):
    """Puntos sobre la recta normal `rho` (x = rho*cos - t*sin, ...)."""
    normal = np.array([np.cos(theta), np.sin(theta)])
    direccion = np.array([-np.sin(theta), np.cos(theta)])
    t = np.linspace(desde, hasta, n)
    return rho * normal[None, :] + t[:, None] * direccion[None, :]


def _gradientes_de_banda(puntos, theta, signos):
    """Gradientes sintéticos sobre la normal, con el signo que se pida."""
    normal = np.array([np.cos(theta), np.sin(theta)])
    return signos * normal[0], signos * normal[1]


# ---------------------------------------------------------------------------
# ancho_por_perfil
# ---------------------------------------------------------------------------

def test_ancho_por_perfil_mide_una_banda_oscura_simetrica():
    """Una banda de 40 px entre fondos iguales mide 40 px."""
    imagen = _imagen_banda()

    bordes = ancho_por_perfil(imagen, 0.0, 60.0, 100.0)
    ancho, centro_rho = bordes.ancho, bordes.centro

    assert ancho == pytest.approx(40.0, abs=0.5)
    assert centro_rho == pytest.approx(80.0, abs=0.5)


def test_ancho_por_perfil_usa_el_fondo_local_de_cada_lado():
    """S3: con fondos distintos (60 y 220) el ancho sigue siendo 40 px."""
    imagen = _imagen_banda(fondo_bajo=60, fondo_alto=220)

    ancho = ancho_por_perfil(imagen, 0.0, 60.0, 100.0).ancho

    assert ancho == pytest.approx(40.0, abs=1.0)


def test_ancho_por_perfil_mide_a_lo_largo_de_la_normal_con_trazo_inclinado():
    """Con la banda inclinada 10°, el ancho se mide sobre la normal."""
    theta = np.deg2rad(10.0)
    imagen = _imagen_banda(alto=200, ancho=200, theta=theta)

    bordes = ancho_por_perfil(imagen, theta, 60.0, 100.0)
    ancho, centro_rho = bordes.ancho, bordes.centro

    assert ancho == pytest.approx(40.0, abs=1.0)
    assert centro_rho == pytest.approx(80.0, abs=1.0)


def test_ancho_por_perfil_rechaza_rhos_invertidos_o_iguales():
    """Los dos rhos deben describir una banda de ancho positivo."""
    imagen = _imagen_banda()

    with pytest.raises(ValueError, match="rhos"):
        ancho_por_perfil(imagen, 0.0, 100.0, 100.0)

    with pytest.raises(ValueError, match="rhos"):
        ancho_por_perfil(imagen, 0.0, 100.0, 60.0)


def test_ancho_por_perfil_rechaza_imagen_que_no_es_2d():
    """La imagen debe ser 2D."""
    with pytest.raises(ValueError, match="imagen"):
        ancho_por_perfil(np.zeros(10), 0.0, 60.0, 100.0)


# ---------------------------------------------------------------------------
# medir_trazo con orillas conocidas (S2)
# ---------------------------------------------------------------------------

def test_medir_trazo_asigna_cada_punto_a_su_orilla_por_rho():
    """S2: con signos de gradiente mezclados, la asignación por rho no se mezcla.

    Es el fallo de `Imag0000.bmp`: los dos grupos de `separar_orillas` abarcan
    las dos orillas (A: rho 1755-2075, media 1915,4; B: rho 1755-2075, media
    1779,9), así que el ajuste no mide el trazo.
    """
    theta = 0.0
    puntos_a = _puntos_en_rho(60.0, theta)
    puntos_b = _puntos_en_rho(100.0, theta)
    puntos = np.vstack([puntos_a, puntos_b])
    # Gradiente con signo alternado a propósito: el signo ya no decide.
    signos = np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    gx, gy = _gradientes_de_banda(puntos, theta, signos)

    medicion = medir_trazo(puntos, gx, gy, theta, rhos=(60.0, 100.0))

    assert isinstance(medicion, MedicionTrazo)
    rho_a = medicion.puntos_a @ np.array([1.0, 0.0])
    rho_b = medicion.puntos_b @ np.array([1.0, 0.0])
    assert np.all(np.abs(rho_a - 60.0) < 1.0)
    assert np.all(np.abs(rho_b - 100.0) < 1.0)


def test_medir_trazo_con_imagen_mide_el_ancho_del_perfil():
    """S1/S4: con imagen, el ancho sale del perfil a media altura."""
    theta = 0.0
    imagen = _imagen_banda()
    puntos = np.vstack([_puntos_en_rho(60.0, theta), _puntos_en_rho(100.0, theta)])
    gx, gy = _gradientes_de_banda(puntos, theta, np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0))

    medicion = medir_trazo(puntos, gx, gy, theta, rhos=(60.0, 100.0), imagen=imagen)

    assert medicion.ancho == pytest.approx(40.0, abs=0.5)
    assert medicion.centro[0] == pytest.approx(80.0, abs=0.5)


def test_medir_trazo_sin_rhos_conserva_el_contrato_anterior():
    """S5: sin `rhos` sigue separando por signo del gradiente."""
    theta = np.pi / 2  # Banda horizontal.
    x = np.linspace(-50.0, 50.0, 60)
    superior = np.column_stack([x, np.full(x.size, 20.0)])
    inferior = np.column_stack([x, np.full(x.size, -20.0)])
    puntos = np.vstack([superior, inferior])
    gx = np.zeros(puntos.shape[0])
    gy = np.where(puntos[:, 1] > 0, 1.0, -1.0)

    medicion = medir_trazo(puntos, gx, gy, theta)

    assert medicion.ancho == pytest.approx(40.0, abs=1.0)


def test_medir_trazo_rechaza_rhos_mal_formados():
    """`rhos` debe ser un par de valores distintos."""
    theta = 0.0
    puntos = _puntos_en_rho(60.0)
    gx, gy = _gradientes_de_banda(puntos, theta, np.ones(puntos.shape[0]))

    with pytest.raises(ValueError, match="rhos"):
        medir_trazo(puntos, gx, gy, theta, rhos=(60.0, 60.0))


def test_medir_trazo_sin_rhos_rechaza_la_imagen():
    """La imagen sólo tiene sentido con orillas conocidas: no se ignora en silencio."""
    theta = 0.0
    puntos = _puntos_en_rho(60.0)
    gx, gy = _gradientes_de_banda(puntos, theta, np.ones(puntos.shape[0]))

    with pytest.raises(ValueError, match="imagen"):
        medir_trazo(puntos, gx, gy, theta, imagen=_imagen_banda())


def test_sin_perfil_medible_no_sustituye_el_ancho_en_silencio():
    """R2-001: si el perfil no cruza, no se devuelve el ancho por rectas.

    El ancho por rectas y el ancho por perfil son definiciones distintas: con
    `rhos` e `imagen` el llamador pidió la del perfil, así que una medición
    imposible es `None` (sin medición), nunca el número de la otra definición
    presentado como si fuera el pedido.
    """
    theta = 0.0
    imagen = np.full((120, 200), 128, dtype=np.uint8)  # plano: sin cruces
    puntos = np.vstack([_puntos_en_rho(60.0, theta), _puntos_en_rho(100.0, theta)])
    gx, gy = _gradientes_de_banda(
        puntos, theta, np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    )

    assert medir_trazo(puntos, gx, gy, theta, rhos=(60.0, 100.0), imagen=imagen) is None
    # Sin pedir el perfil, el camino de rectas sigue disponible y mide.
    assert medir_trazo(puntos, gx, gy, theta) is not None


def test_las_orillas_reportadas_son_los_cruces_del_perfil():
    """Las rectas reportadas caen sobre los cruces, no sobre las crestas.

    El ancho, el centro y las dos rectas tienen que describir la misma
    medición: si las rectas quedaran en las crestas del gradiente (que caen
    fuera del borde visible) la línea dibujada contradiría el ancho informado.
    """
    theta = 0.0
    rho_a, rho_b = 60.0, 100.0
    imagen = _imagen_banda(theta=theta, rho_bajo=rho_a, rho_alto=rho_b)
    puntos = np.vstack(
        [
            _puntos_en_rho(rho_a, theta),
            _puntos_en_rho(rho_b, theta),
            # Crestas corridas hacia afuera: el ajuste no debe mandar el rho.
            _puntos_en_rho(rho_a - 6.0, theta),
            _puntos_en_rho(rho_b + 6.0, theta),
        ]
    )
    signos = np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    gx, gy = _gradientes_de_banda(puntos, theta, signos)

    medicion = medir_trazo(puntos, gx, gy, theta, rhos=(rho_a, rho_b), imagen=imagen)
    assert medicion is not None
    normal = np.array([np.cos(theta), np.sin(theta)])

    rho_linea_a = float(medicion.linea_a[:2] @ normal)
    rho_linea_b = float(medicion.linea_b[:2] @ normal)
    rho_centro = float(medicion.centro[:2] @ normal)

    assert rho_linea_b > rho_linea_a
    assert abs((rho_linea_b - rho_linea_a) - medicion.ancho) < 0.05
    assert abs(rho_centro - 0.5 * (rho_linea_a + rho_linea_b)) < 0.05
    assert abs(rho_linea_a - rho_a) < 1.0
    assert abs(rho_linea_b - rho_b) < 1.0
