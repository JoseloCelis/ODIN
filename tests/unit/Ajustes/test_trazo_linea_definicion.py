"""Procedencia de la definición del ancho del trazo (issue #214, S1).

`medir_trazo` tiene dos caminos y el número que devuelve no significa lo mismo
en ambos: a media altura del contraste local (`perfil`) o como distancia
perpendicular media entre las dos rectas ajustadas (`rectas`). S1: el campo
`definicion` de `MedicionTrazo` declara cuál produjo `ancho`; lo fija
`medir_trazo` según el camino tomado. Es capa pura: sin `gi` y sin I/O.

Las imágenes son sintéticas, como en `test_trazo_linea_ancho_perfil.py`.
"""

import numpy as np
import pytest

from src.odin.Ajustes.models.trazo_linea import MedicionTrazo, medir_trazo


# ---------------------------------------------------------------------------
# Utilidades (banda sintética con theta = 0)
# ---------------------------------------------------------------------------


def _imagen_banda() -> np.ndarray:
    """Banda oscura de 40 px entre x=60 y x=100, fondo claro a los lados."""
    imagen = np.full((160, 200), 200)
    imagen[:, 60:100] = 20
    return imagen.astype(np.uint8)


def _puntos_en_rho(rho: float, n: int = 40) -> np.ndarray:
    """Puntos sobre la recta vertical x = rho (normal horizontal)."""
    t = np.linspace(0.0, 120.0, n)
    return np.column_stack([np.full(n, rho), t])


def _gradientes(puntos: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Gradientes con signo alternado: el signo no decide la orilla."""
    signos = np.where(np.arange(puntos.shape[0]) % 2 == 0, 1.0, -1.0)
    return signos.copy(), np.zeros(puntos.shape[0])


def _dos_orillas() -> np.ndarray:
    return np.vstack([_puntos_en_rho(60.0), _puntos_en_rho(100.0)])


# ---------------------------------------------------------------------------
# S1: la definición que fija medir_trazo en cada camino
# ---------------------------------------------------------------------------


def test_sin_rhos_la_definicion_es_rectas() -> None:
    """Camino rectas: sin `rhos` el ancho es la distancia entre rectas."""
    puntos = _dos_orillas()
    gx, gy = _gradientes(puntos)

    medicion = medir_trazo(puntos, gx, gy, 0.0)

    assert medicion is not None
    assert medicion.definicion == "rectas"


def test_con_rhos_sin_imagen_la_definicion_es_rectas() -> None:
    """Los rhos separan orillas; sin imagen el ancho sigue siendo de rectas."""
    puntos = _dos_orillas()
    gx, gy = _gradientes(puntos)

    medicion = medir_trazo(puntos, gx, gy, 0.0, rhos=(60.0, 100.0))

    assert medicion is not None
    assert medicion.definicion == "rectas"


def test_con_imagen_la_definicion_es_perfil() -> None:
    """Camino perfil: con `rhos` e `imagen` el ancho sale del perfil."""
    puntos = _dos_orillas()
    gx, gy = _gradientes(puntos)

    medicion = medir_trazo(
        puntos, gx, gy, 0.0, rhos=(60.0, 100.0), imagen=_imagen_banda()
    )

    assert medicion is not None
    assert medicion.definicion == "perfil"


def test_no_se_construye_una_medicion_sin_definicion() -> None:
    """S1: la procedencia es obligatoria; no se inventa un valor por omisión."""
    with pytest.raises(TypeError):
        MedicionTrazo(
            linea_a=np.array([0.0, 0.0, 1.0, 0.0]),
            linea_b=np.array([0.0, 10.0, 1.0, 0.0]),
            ancho=10.0,
            centro=np.array([0.0, 5.0, 1.0, 0.0]),
            puntos_a=np.array([[1.0, 1.0]]),
            puntos_b=np.array([[1.0, 9.0]]),
        )
