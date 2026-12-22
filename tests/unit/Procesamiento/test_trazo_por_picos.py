"""Test de aceptación: el trazo se mide entre las orillas de su par (T4, S4)."""

import numpy as np

from src.odin.Ajustes.models.trazo_linea import medir_trazo
from src.odin.Procesamiento.models.pares_orillas import (
    asignar_puntos_a_orillas,
    emparejar_orillas,
    picos_de_rho,
    seleccionar_trazo_por_intensidad,
)

ANCHO_TRAZO = 20.5
TOLERANCIA_PX = 0.2


def _trazo_vertical(x_inicial: float, alto: int = 100) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Orillas izquierda y derecha de un trazo vertical, con su gradiente.

    El gradiente apunta hacia +x: `-1` en la orilla izquierda y `+1` en la
    derecha, que es el signo del que se vale `separar_orillas`.
    """
    ys = np.arange(alto, dtype=float)
    orilla_izq = np.stack([np.full_like(ys, x_inicial), ys], axis=1)
    orilla_der = np.stack([np.full_like(ys, x_inicial + ANCHO_TRAZO), ys], axis=1)
    puntos = np.vstack([orilla_izq, orilla_der])
    gx = np.concatenate([np.full(alto, -1.0), np.full(alto, 1.0)])
    gy = np.zeros(puntos.shape[0], dtype=float)
    return puntos, gx, gy


def _escena_dos_trazos() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Un trazo en x=0 y otro a 200 px, ambos del mismo ancho."""
    primero = _trazo_vertical(0.0)
    segundo = _trazo_vertical(200.0)
    puntos = np.vstack([primero[0], segundo[0]])
    gx = np.concatenate([primero[1], segundo[1]])
    gy = np.concatenate([primero[2], segundo[2]])
    return puntos, gx, gy


def test_el_ancho_medido_es_el_del_trazo_y_no_el_de_la_escena():
    """S4: con dos trazos en la imagen, se mide el ancho de uno, no la distancia."""
    puntos, gx, gy = _escena_dos_trazos()
    theta = 0.0
    rhos_picos, conteos_picos, semianchuras = picos_de_rho(puntos, theta)
    thetas_picos = np.full(rhos_picos.shape, theta)
    pares = emparejar_orillas(rhos_picos, thetas_picos, conteos_picos)
    assert pares, "el sintético debe producir al menos un par de orillas"

    # El trazo principal es el par de mayor evidencia.
    par = pares[0]
    mascara_a, mascara_b = asignar_puntos_a_orillas(puntos, rhos_picos, thetas_picos, par, semianchuras)
    mascara_par = mascara_a | mascara_b
    assert np.count_nonzero(mascara_par) >= 2

    medicion = medir_trazo(puntos[mascara_par], gx[mascara_par], gy[mascara_par], theta)

    assert medicion is not None
    assert abs(medicion.ancho - ANCHO_TRAZO) <= TOLERANCIA_PX


def _rho_medio(medicion) -> float:
    """rho medio entre las dos líneas ajustadas.

    Para `theta = 0` el rho de cada recta es la primera componente de su
    parámetro, que es justo la coordenada x de la orilla ajustada.
    """
    return float((medicion.linea_a[0] + medicion.linea_b[0]) / 2.0)


def test_el_centro_medido_cae_en_el_trazo_del_par():
    """S4: el centro medido está entre las dos orillas del trazo, no en la escena."""
    puntos, gx, gy = _escena_dos_trazos()
    theta = 0.0
    rhos_picos, conteos_picos, semianchuras = picos_de_rho(puntos, theta)
    thetas_picos = np.full(rhos_picos.shape, theta)
    pares = emparejar_orillas(rhos_picos, thetas_picos, conteos_picos)
    principal = int(np.argmin(np.abs(rhos_picos - 0.0)))
    par = next(p for p in pares if principal in p)
    mascara = np.zeros(puntos.shape[0], dtype=bool)
    for mascara_orilla in asignar_puntos_a_orillas(puntos, rhos_picos, thetas_picos, par, semianchuras):
        mascara |= mascara_orilla

    medicion = medir_trazo(puntos[mascara], gx[mascara], gy[mascara], theta)

    assert medicion is not None
    assert abs(_rho_medio(medicion) - ANCHO_TRAZO / 2.0) <= TOLERANCIA_PX


def test_sin_los_picos_el_centro_cae_entre_los_trazos():
    """S4: caracteriza el defecto que justifica la feature.

    Con la nube completa, `separar_orillas` promedia las orillas de los dos
    trazos y sitúa el centro a mitad de camino entre ambos.
    """
    puntos, gx, gy = _escena_dos_trazos()
    medicion = medir_trazo(puntos, gx, gy, 0.0)

    assert medicion is not None
    # Centro esperado del par: 10.25 px. Sin acotar cae cerca de 110 px.
    assert _rho_medio(medicion) > 100.0


# ---------------------------------------------------------------------------
# S9: la franja es trazo por su intensidad, no por la evidencia de Hough
# ---------------------------------------------------------------------------

FONDO_CLARO = 240.0
FONDO_OSCURO = 40.0
ALTO_ESCENA = 60
ANCHO_ESCENA = 140


def _imagen_con_franjas(
    fondo: float, franjas: list[tuple[int, int, float]]
) -> np.ndarray:
    """Imagen sintética con franjas verticales: `(x_inicio, x_fin, intensidad)`."""
    imagen = np.full((ALTO_ESCENA, ANCHO_ESCENA), fondo, dtype=float)
    for inicio, fin, valor in franjas:
        imagen[:, inicio:fin] = valor
    return imagen


def _puntos_de_franja(x_inicio: int, x_fin: int, votos: int) -> np.ndarray:
    """Puntos de borde de las dos orillas de una franja vertical."""
    ys = np.arange(votos, dtype=float)
    izquierda = np.stack([np.full_like(ys, float(x_inicio)), ys], axis=1)
    derecha = np.stack([np.full_like(ys, float(x_fin)), ys], axis=1)
    return np.vstack([izquierda, derecha])


def _candidatas_verticales(
    puntos: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[tuple[int, int]], np.ndarray]:
    """Picos, semianchuras y pares para franjas verticales (theta = 0 ⇒ rho = x)."""
    rhos, conteos, semianchuras = picos_de_rho(puntos, 0.0)
    thetas = np.zeros(rhos.shape, dtype=float)
    pares = emparejar_orillas(rhos, thetas, conteos)
    return rhos, thetas, conteos, pares, semianchuras


def _rhos_del_par(rhos: np.ndarray, par: tuple[int, int]) -> tuple[float, float]:
    """Las dos posiciones del par, redondeadas a la resolución subpíxel."""
    return tuple(sorted((round(float(rhos[par[0]]), 1), round(float(rhos[par[1]]), 1))))


def test_s9_prefiere_la_franja_oscura_sobre_la_de_mas_evidencia() -> None:
    """El trazo es la franja oscura aunque la franja clara tenga más votos."""
    imagen = _imagen_con_franjas(
        FONDO_CLARO, [(40, 60, FONDO_OSCURO), (90, 110, 250.0)]
    )
    # La franja clara aporta más puntos de borde: por evidencia sola ganaría ella.
    puntos = np.vstack(
        [_puntos_de_franja(40, 60, 30), _puntos_de_franja(90, 110, 40)]
    )
    rhos, thetas, conteos, pares, semianchuras = _candidatas_verticales(puntos)
    assert _rhos_del_par(rhos, pares[0]) == (90.0, 110.0), (
        "la evidencia sola debería elegir la franja clara, que es el defecto que S9 corrige"
    )

    par = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert par is not None
    assert _rhos_del_par(rhos, par) == (40.0, 60.0)


def test_s9_deriva_la_polaridad_de_la_imagen() -> None:
    """Con la escena invertida el trazo es la franja clara, sin intervención."""
    imagen = _imagen_con_franjas(
        FONDO_OSCURO, [(40, 60, FONDO_CLARO), (90, 110, 30.0)]
    )
    puntos = np.vstack(
        [_puntos_de_franja(40, 60, 30), _puntos_de_franja(90, 110, 40)]
    )
    rhos, thetas, conteos, pares, semianchuras = _candidatas_verticales(puntos)
    assert _rhos_del_par(rhos, pares[0]) == (90.0, 110.0), (
        "la franja oscura es la de más votos: con polaridad supuesta ganaría el lado equivocado"
    )

    par = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert par is not None
    assert _rhos_del_par(rhos, par) == (40.0, 60.0)


def test_s9_se_abstiene_si_ninguna_franja_se_aparta_del_fondo() -> None:
    """Sin contraste contra el fondo el criterio no adivina: la escena es uniforme."""
    imagen = _imagen_con_franjas(
        FONDO_CLARO,
        [(40, 60, FONDO_CLARO), (90, 110, FONDO_CLARO)],
    )
    puntos = np.vstack(
        [_puntos_de_franja(40, 60, 30), _puntos_de_franja(90, 110, 40)]
    )
    rhos, thetas, conteos, pares, semianchuras = _candidatas_verticales(puntos)

    par = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert par is None


def test_s9_sin_pares_no_hay_trazo() -> None:
    """Sin pares de orillas no hay franja que juzgar."""
    imagen = _imagen_con_franjas(FONDO_CLARO, [(40, 60, FONDO_OSCURO)])
    puntos = _puntos_de_franja(40, 60, 30)
    rhos, thetas, conteos, _pares, semianchuras = _candidatas_verticales(puntos)

    par = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, [], conteos, semianchuras
    )

    assert par is None


# ---------------------------------------------------------------------------
# Multi-trazo (#237): medir todos los trazos de la imagen completa
# ---------------------------------------------------------------------------


def _escena_dos_franjas_oscuras() -> tuple[np.ndarray, np.ndarray]:
    """Dos franjas oscuras verticales de anchos distintos sobre fondo claro.

    La escena es grande (200×300) para que ninguna orilla caiga en el margen de
    borde del sensor (`MARGEN_BORDE_PX` = 30) y `max_separacion` admita ambos
    anchos.
    """
    imagen = np.full((200, 300), FONDO_CLARO, dtype=float)
    imagen[:, 40:60] = FONDO_OSCURO
    imagen[:, 90:125] = FONDO_OSCURO
    puntos = np.vstack(
        [_puntos_de_franja(40, 60, 30), _puntos_de_franja(90, 125, 30)]
    )
    return imagen, puntos


def test_multi_trazo_mide_ambos_trazos_de_la_escena() -> None:
    """S1/S5: con dos trazos, se miden los dos anchos y los dos centros."""
    from src.odin.Procesamiento import seleccionar_trazos_por_intensidad

    imagen, puntos = _escena_dos_franjas_oscuras()
    rhos, conteos, semianchuras = picos_de_rho(puntos, 0.0)
    thetas = np.zeros(rhos.shape, dtype=float)
    pares = emparejar_orillas(rhos, thetas, conteos, todas=True, max_separacion=100.0)

    elegidos = seleccionar_trazos_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert [_rhos_del_par(rhos, p) for p in elegidos] == [(40.0, 60.0), (90.0, 125.0)]
    anchos = []
    centros = []
    # Gradiente +x: -1 en la orilla izquierda y +1 en la derecha.
    gx = np.concatenate([
        np.full(30, -1.0), np.full(30, 1.0),
        np.full(30, -1.0), np.full(30, 1.0),
    ])
    gy = np.zeros(puntos.shape[0], dtype=float)
    for par in elegidos:
        mascara = np.zeros(puntos.shape[0], dtype=bool)
        for m in asignar_puntos_a_orillas(puntos, rhos, thetas, par, semianchuras):
            mascara |= m
        medicion = medir_trazo(puntos[mascara], gx[mascara], gy[mascara], 0.0)
        assert medicion is not None
        anchos.append(medicion.ancho)
        centros.append(_rho_medio(medicion))
    assert abs(anchos[0] - 20.0) <= TOLERANCIA_PX
    assert abs(anchos[1] - 35.0) <= TOLERANCIA_PX
    assert abs(centros[0] - 50.0) <= TOLERANCIA_PX
    assert abs(centros[1] - 107.5) <= TOLERANCIA_PX


def test_multi_trazo_no_duplica_trazos_solapados() -> None:
    """S7: los pares que comparten orilla o se solapan no duplican el trazo."""
    from src.odin.Procesamiento import seleccionar_trazos_por_intensidad

    imagen, puntos = _escena_dos_franjas_oscuras()
    rhos, conteos, semianchuras = picos_de_rho(puntos, 0.0)
    thetas = np.zeros(rhos.shape, dtype=float)
    pares = emparejar_orillas(rhos, thetas, conteos, todas=True, max_separacion=100.0)
    assert len(pares) > 2, "el sintético debe ofrecer pares solapados además de los verdaderos"

    elegidos = seleccionar_trazos_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert len(elegidos) == 2
    intervalos = sorted(
        (float(min(rhos[a], rhos[b])), float(max(rhos[a], rhos[b])))
        for a, b in elegidos
    )
    assert intervalos[0][1] < intervalos[1][0], "los trazos elegidos no deben solaparse"
    assert len({p for par in elegidos for p in par}) == 4


def test_multi_trazo_con_un_solo_trazo_conserva_la_medicion_unica() -> None:
    """S2/S5: con un solo trazo, la lista coincide con la selección de siempre."""
    from src.odin.Procesamiento import seleccionar_trazo_por_intensidad, seleccionar_trazos_por_intensidad

    imagen = _imagen_con_franjas(FONDO_CLARO, [(40, 60, FONDO_OSCURO)])
    puntos = _puntos_de_franja(40, 60, 30)
    rhos, conteos, semianchuras = picos_de_rho(puntos, 0.0)
    thetas = np.zeros(rhos.shape, dtype=float)
    pares = emparejar_orillas(rhos, thetas, conteos, todas=True)

    unico = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )
    elegidos = seleccionar_trazos_por_intensidad(
        imagen, puntos, rhos, thetas, pares, conteos, semianchuras
    )

    assert unico is not None
    assert elegidos == [unico]


def test_multi_trazo_mejor_direccion_devuelve_todos_los_trazos() -> None:
    """S1: la dirección ganadora devuelve la lista de trazos, no uno solo."""
    from src.odin.Procesamiento import mejor_direccion_trazos

    imagen, puntos = _escena_dos_franjas_oscuras()
    direcciones = [(0.0, 0.0, 60, 60, 0.0)]

    resultado = mejor_direccion_trazos(imagen, puntos, direcciones)

    assert resultado is not None
    pares = resultado[5]
    assert len(pares) == 2
    assert [_rhos_del_par(resultado[1], p) for p in pares] == [
        (40.0, 60.0),
        (90.0, 125.0),
    ]
    assert abs(resultado[-1] - abs(float(FONDO_OSCURO) - FONDO_CLARO)) <= 20.0
