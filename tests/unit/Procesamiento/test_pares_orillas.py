"""Tests de emparejamiento de orillas por picos de Hough (T2, S1-S2)."""

import numpy as np
import pytest

from src.odin.Procesamiento.models.pares_orillas import (
    SEPARACION_MINIMA,
    TOLERANCIA_THETA,
    asignar_puntos_a_orillas,
    distancias_perpendiculares,
    emparejar_orillas,
    intensidad_interior,
    picos_de_rho,
)


def _puntos_en(xs, ys):
    """Devuelve la matriz (N, 2) con el producto cartesiano de xs e ys."""
    return np.array([[x, y] for x in xs for y in ys], dtype=float)


def test_emparejar_detecta_par_paralelo_separado():
    """S2: dos candidatas paralelas y separadas en rho son un par."""
    pares = emparejar_orillas(np.array([0.0, 20.5]), np.array([0.0, 0.0]))
    assert pares == [(0, 1)]


def test_emparejar_no_empareja_theta_diferente():
    """S2: direcciones distintas no son orillas del mismo trazo."""
    thetas = np.array([0.0, TOLERANCIA_THETA * 4.0])
    assert emparejar_orillas(np.array([0.0, 20.5]), thetas) == []


def test_emparejar_no_empareja_rho_cercano():
    """S2: picos más cerca que SEPARACION_MINIMA son el mismo borde."""
    rhos = np.array([0.0, SEPARACION_MINIMA * 0.5])
    assert emparejar_orillas(rhos, np.array([0.0, 0.0])) == []


def test_emparejar_elige_la_orilla_vecina_y_no_cruza_trazos():
    """S2: con cuatro picos paralelos los pares son vecinos, nunca cruzados."""
    rhos = np.array([0.0, 20.0, 200.0, 220.0])
    pares = emparejar_orillas(rhos, np.zeros(4))
    assert set(pares) == {(0, 1), (2, 3)}
    assert (0, 3) not in pares and (1, 2) not in pares


def test_emparejar_ordena_por_evidencia():
    """S2: el par con más evidencia va primero."""
    rhos = np.array([0.0, 20.0, 200.0, 220.0])
    conteos = np.array([1.0, 1.0, 50.0, 50.0])
    pares = emparejar_orillas(rhos, np.zeros(4), conteos)
    assert pares[0] == (2, 3)


def test_distancias_perpendiculares_es_la_distancia_a_la_recta():
    """S1: la distancia perpendicular de una recta vertical es |x - rho|."""
    puntos = np.array([[10.0, 0.0], [12.0, 50.0], [30.0, 7.0]])
    distancias = distancias_perpendiculares(puntos, np.array([10.0, 20.0]), np.zeros(2))
    assert distancias.shape == (3, 2)
    np.testing.assert_allclose(distancias[:, 0], [0.0, 2.0, 20.0])
    np.testing.assert_allclose(distancias[:, 1], [10.0, 8.0, 10.0])


def test_picos_de_rho_no_parte_un_borde_en_dos_bins_contiguos():
    """S2: un borde que cae entre dos bins se reporta como un solo pico."""
    ys = np.arange(60, dtype=float)
    puntos = np.stack([np.full_like(ys, 10.4), ys], axis=1)
    rhos, conteos, _ = picos_de_rho(puntos, 0.0)
    assert rhos.size == 1
    assert abs(rhos[0] - 10.4) <= 0.5
    assert int(conteos[0]) == 60


def test_picos_de_rho_separa_las_dos_orillas_de_un_trazo():
    """S2: dos bordes a 20.5 px son dos picos distintos, no uno fusionado."""
    ys = np.arange(50, dtype=float)
    puntos = np.vstack([
        np.stack([np.full_like(ys, 0.0), ys], axis=1),
        np.stack([np.full_like(ys, 20.5), ys], axis=1),
    ])
    rhos, _, _ = picos_de_rho(puntos, 0.0)
    assert rhos.size == 2
    assert abs(rhos[1] - rhos[0] - 20.5) <= 0.5


def test_semianchura_descarta_la_textura_que_no_sostiene_el_pico():
    """S1: con la semianchura del pico, la textura interior queda fuera del par."""
    ys = np.arange(50, dtype=float)
    orilla_a = np.stack([np.full_like(ys, 0.0), ys], axis=1)
    orilla_b = np.stack([np.full_like(ys, 20.0), ys], axis=1)
    # Textura dispersa entre las dos orillas: reparte pocos votos por bin, así
    # que no sostiene ningún pico del perfil.
    xs_textura = np.tile(np.arange(1.0, 20.0), 2)
    textura = np.stack([xs_textura, np.arange(xs_textura.size, dtype=float)], axis=1)
    puntos = np.vstack([orilla_a, orilla_b, textura])
    inicio_textura = orilla_a.shape[0] + orilla_b.shape[0]

    rhos, _, semianchuras = picos_de_rho(puntos, 0.0)
    mascara_a, mascara_b = asignar_puntos_a_orillas(
        puntos, rhos, np.zeros(rhos.size), (0, 1), semianchuras
    )

    assert not np.any(mascara_a[inicio_textura:])
    assert not np.any(mascara_b[inicio_textura:])
    assert np.count_nonzero(mascara_a) == 50
    assert np.count_nonzero(mascara_b) == 50


def test_semianchura_crece_con_un_borde_desenfocado():
    """S1: la ventana se adapta; no es una constante en px."""
    ys = np.arange(200, dtype=float)
    nitido = np.stack([np.full_like(ys, 10.0), ys], axis=1)
    _, _, semianchura_nitida = picos_de_rho(nitido, 0.0)
    # Borde inclinado 2 px a lo largo de 200 filas: su pico se ensancha.
    inclinado = np.stack([10.0 + 2.0 * ys / 200.0, ys], axis=1)
    _, _, semianchura_inclinada = picos_de_rho(inclinado, 0.0)

    assert semianchura_inclinada[0] > semianchura_nitida[0]


def test_asignar_devuelve_mascaras_complementarias():
    """S1: cada punto del par cae en una sola de las dos máscaras."""
    puntos = _puntos_en([0.0, 20.0], range(10))
    mascara_a, mascara_b = asignar_puntos_a_orillas(
        puntos, np.array([0.0, 20.0]), np.zeros(2), (0, 1)
    )
    assert mascara_a.shape == (puntos.shape[0],)
    assert mascara_a.dtype == bool and mascara_b.dtype == bool
    assert not np.any(mascara_a & mascara_b)
    assert np.count_nonzero(mascara_a) == 10
    assert np.count_nonzero(mascara_b) == 10
    assert np.all(puntos[mascara_a][:, 0] == 0.0)
    assert np.all(puntos[mascara_b][:, 0] == 20.0)


def test_asignar_descarta_puntos_de_otro_trazo():
    """S1: un punto más cercano a otra candidata queda fuera de ambas máscaras."""
    puntos = np.concatenate([_puntos_en([0.0, 20.0], range(5)), _puntos_en([200.0], range(5))])
    rhos = np.array([0.0, 20.0, 200.0])
    mascara_a, mascara_b = asignar_puntos_a_orillas(puntos, rhos, np.zeros(3), (0, 1))
    assert not np.any(mascara_a[10:])
    assert not np.any(mascara_b[10:])
    assert np.count_nonzero(mascara_a | mascara_b) == 10


def test_asignar_no_usa_una_cota_de_distancia():
    """S1: un punto lejísimos de la orilla sigue perteneciendo si es el más cercano."""
    puntos = np.array([[5000.0, 0.0]], dtype=float)
    mascara_a, mascara_b = asignar_puntos_a_orillas(
        puntos, np.array([0.0, 20.0]), np.zeros(2), (0, 1)
    )
    assert bool(mascara_b[0]) is True
    assert bool(mascara_a[0]) is False


def test_asignar_sin_puntos_devuelve_mascaras_vacias():
    """S1: sin puntos no hay nada que asignar y no se levanta excepción."""
    vacios = np.empty((0, 2), dtype=float)
    mascara_a, mascara_b = asignar_puntos_a_orillas(
        vacios, np.array([0.0, 20.0]), np.zeros(2), (0, 1)
    )
    assert mascara_a.size == 0 and mascara_b.size == 0


def test_asignar_rechaza_par_fuera_de_rango():
    """S1: un par que no referencia candidatas existentes es un error."""
    with pytest.raises(ValueError):
        asignar_puntos_a_orillas(
            _puntos_en([0.0], [0.0]), np.array([0.0, 20.0]), np.zeros(2), (0, 5)
        )


# ---------------------------------------------------------------------------
# Regresión: sin OOM (S2a) — distancias_perpendiculares no debe llamarse desde
# las rutas de selección/asignación.
# ---------------------------------------------------------------------------

def _escena_franja_oscura():
    """Imagen 60x200 con fondo 200 y una franja oscura (50) en x de 50 a 70."""
    imagen = np.full((60, 200), 200.0)
    imagen[:, 50:71] = 50.0
    ys = np.arange(5, 55, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 50.0), ys]),
        np.column_stack([np.full(ys.size, 70.0), ys]),
    ])
    rhos = np.array([50.0, 70.0])
    thetas = np.zeros(2)
    return imagen, puntos, rhos, thetas


def test_seleccionar_trazo_no_llama_distancias_perpendiculares(monkeypatch):
    """S2a: `distancias_perpendiculares` NO se llama desde `seleccionar_trazo_por_intensidad`.

    La matriz (733393, 2370) ocupa 13.9 GB en Imag0000.bmp (issue #248); el fix
    evita materializarla. El contrato: las funciones reciben calculan mas_cercana
    y proyeccion bajo demanda, sin formar la matriz completa.
    """
    import src.odin.Procesamiento.models.pares_orillas as modulo
    from src.odin.Procesamiento.models.pares_orillas import (
        seleccionar_trazo_por_intensidad,
        seleccionar_trazos_por_intensidad,
        intensidad_interior,
        mejor_direccion_trazo,
        mejor_direccion_trazos,
    )

    # 100 filas: con 60, max_separacion (0,3·60 = 18 px) excluye el par a 20 px
    # y mejor_direccion_trazo devolvería None aunque el fix sea correcto.
    imagen = np.full((100, 200), 200.0)
    imagen[:, 50:71] = 50.0  # franja oscura
    ys = np.arange(5, 95, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 50.0), ys]),
        np.column_stack([np.full(ys.size, 70.0), ys]),
    ])
    rhos = np.array([50.0, 70.0, 90.0, 110.0])
    thetas = np.zeros(4)
    pares = [(0, 1), (1, 2), (2, 3)]

    # Monkeypatch: si se llama a distancias_perpendiculares, falla con AssertionError.
    def falla_si_se_llama(p, r, t):
        raise AssertionError("distancias_perpendiculares no debe llamarse")

    monkeypatch.setattr(modulo, "distancias_perpendiculares", falla_si_se_llama)

    # Todas las funciones deben funcionar sin llamarla
    resultado = seleccionar_trazo_por_intensidad(
        imagen, puntos, rhos, thetas, pares
    )
    assert resultado == (0, 1)

    # También para selección múltiple
    elegidos = seleccionar_trazos_por_intensidad(
        imagen, puntos, rhos, thetas, pares
    )
    assert elegidos == [(0, 1)]

    # intensidad_interior con distancias=None
    inter = intensidad_interior(
        imagen, puntos, rhos, thetas, (0, 1)
    )
    assert np.isfinite(inter)

    # mejor_direccion_trazo
    direcciones = [(100.0, 0.0, 60, 60, 0.0)]
    mejor = mejor_direccion_trazo(imagen, puntos, direcciones)
    assert mejor is not None

    # mejor_direccion_trazos
    mejores = mejor_direccion_trazos(imagen, puntos, direcciones)
    assert mejores is not None


def test_intensidad_interior_acepta_distancias_precalculadas():
    """Pasar la matriz ya calculada da el mismo resultado que calcularla dentro."""
    imagen, puntos, rhos, thetas = _escena_franja_oscura()
    par = (0, 1)

    dentro = intensidad_interior(imagen, puntos, rhos, thetas, par)
    distancias = distancias_perpendiculares(puntos, rhos, thetas)
    afuera = intensidad_interior(
        imagen, puntos, rhos, thetas, par, distancias=distancias
    )

    assert afuera == pytest.approx(dentro)
    assert dentro == pytest.approx(50.0)  # la mediana cae dentro de la franja oscura


def test_intensidad_interior_rechaza_distancias_de_forma_mala():
    imagen, puntos, rhos, thetas = _escena_franja_oscura()
    with pytest.raises(ValueError):
        intensidad_interior(
            imagen, puntos, rhos, thetas, (0, 1),
            distancias=np.zeros((3, 3)),
        )


def _escena_dos_franjas(imagen, x_oscura, ancho_oscura, x_clara, ancho_clara,
                       valor_oscura=50.0, valor_clara=255.0, fondo=100.0):
    imagen[:] = fondo
    imagen[:, x_oscura:x_oscura + ancho_oscura] = valor_oscura
    imagen[:, x_clara:x_clara + ancho_clara] = valor_clara
    ys = np.arange(5, imagen.shape[0] - 5, dtype=float)
    xs = [x_oscura, x_oscura + ancho_oscura, x_clara, x_clara + ancho_clara]
    puntos = np.vstack([np.column_stack([np.full(ys.size, float(x)), ys]) for x in xs])
    rhos = np.array([float(x) for x in xs])
    thetas = np.zeros(4)
    return puntos, rhos, thetas


def test_seleccion_elige_la_franja_que_mas_se_aparta_del_fondo():
    """S9: la polaridad la pone la imagen. Con fondo 100, la clara (255,
    contraste +155) se aparta más que la oscura (50, contraste -50): gana la
    clara."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    imagen = np.zeros((60, 300), dtype=float)
    puntos, rhos, thetas = _escena_dos_franjas(
        imagen, x_oscura=50, ancho_oscura=20, x_clara=200, ancho_clara=20
    )
    pares = [(0, 1), (2, 3)]

    elegido = modulo.seleccionar_trazo_por_intensidad(imagen, puntos, rhos, thetas, pares)

    assert elegido == (2, 3)


def test_seleccion_descarta_pares_que_tocan_el_borde_de_la_imagen():
    """Un par pegado al borde (marco del sensor) no es trazo aunque sea oscuro."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    imagen = np.full((60, 200), 200.0)
    imagen[:, 50:71] = 50.0        # franja oscura real en el medio
    imagen[:, 185:200] = 20.0      # marco oscuro pegado al borde derecho
    ys = np.arange(5, 55, dtype=float)
    xs = [50.0, 70.0, 185.0, 199.0]
    puntos = np.vstack([np.column_stack([np.full(ys.size, x), ys]) for x in xs])
    rhos = np.array(xs)
    thetas = np.zeros(4)
    pares = [(0, 1), (2, 3)]

    elegido = modulo.seleccionar_trazo_por_intensidad(imagen, puntos, rhos, thetas, pares)

    assert elegido == (0, 1)


def test_seleccion_dentro_de_la_familia_elige_el_par_mas_angosto():
    """Dos pares oscuros con contraste similar (uno ancho que encierra la franja
    y el par real, angosto): gana el angosto."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    imagen = np.full((60, 300), 200.0)
    imagen[:, 100:140] = 50.0     # franja oscura de 40 px en x 100-140
    ys = np.arange(5, 55, dtype=float)
    xs = [80.0, 100.0, 140.0, 160.0]
    puntos = np.vstack([np.column_stack([np.full(ys.size, x), ys]) for x in xs])
    rhos = np.array(xs)
    thetas = np.zeros(4)
    # (1,2) es el par real (100-140, ancho 40); (0,3) ancho 80 encierra la franja
    # y su línea media (120) también cae oscura.
    pares = [(0, 3), (1, 2)]

    elegido = modulo.seleccionar_trazo_por_intensidad(imagen, puntos, rhos, thetas, pares)

    assert elegido == (1, 2)


def test_emparejar_todas_incluye_pares_no_consecutivos():
    """Con `todas=True` los pares no necesitan ser vecinos: picos intermedios
    débiles no bloquean el par de las orillas reales (caso Imag0000.bmp)."""
    rhos = np.array([0.0, 28.0, 311.0, 400.0])
    thetas = np.zeros(4)
    pares = emparejar_orillas(rhos, thetas, todas=True)

    assert (0, 2) in pares  # orillas reales a 311 px, con un pico intermedio en 28
    assert (0, 1) in pares and (2, 3) in pares


def test_emparejar_todas_respeta_max_separacion():
    rhos = np.array([0.0, 20.0, 200.0, 220.0])
    pares = emparejar_orillas(rhos, np.zeros(4), todas=True, max_separacion=50.0)

    assert pares == [(0, 1), (2, 3)]  # (0, 2) y (0, 3) quedan fuera por ancho


def test_emparejar_max_separacion_chica_lanza_error():
    with pytest.raises(ValueError):
        emparejar_orillas(np.array([0.0, 20.0]), np.zeros(2), max_separacion=1.0)


# ---------------------------------------------------------------------------
# Magnitud/NMS en picos de rho (T3)
# ---------------------------------------------------------------------------

def test_picos_de_rho_pondera_conteos_con_pesos_de_magnitud():
    """Los pesos cambian la evidencia de cada pico, no su geometría."""
    ys = np.arange(10, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 40.0), ys]),
        np.column_stack([np.full(ys.size, 90.0), ys]),
    ])
    pesos = np.concatenate([np.full(10, 0.1), np.full(10, 0.9)])

    rhos_base, conteos_base, _ = picos_de_rho(puntos, 0.0)
    rhos, conteos, _ = picos_de_rho(puntos, 0.0, pesos=pesos)

    assert np.allclose(rhos, rhos_base)
    assert np.allclose(conteos_base, [10.0, 10.0])
    assert np.allclose(conteos, [1.0, 9.0])


def test_picos_de_rho_fusiona_subpicos_de_una_misma_orilla():
    """Una orilla con rampa dentada es un solo pico cuando se fusiona por histéresis."""
    # Rampa continua de 153 a 159 px con tres máximos locales separados por
    # valles que no caen por debajo del umbral bajo (percent²).
    xs = np.arange(153.0, 160.0, 0.5)
    alturas = np.array([20, 14, 12, 11, 13, 20, 30, 26, 18, 13, 16, 22, 18, 14])
    puntos = []
    for x, n in zip(xs, alturas):
        ys = np.arange(int(n), dtype=float)
        puntos.append(np.column_stack([np.full(ys.size, x), ys]))
    lejana = np.column_stack([np.full(25, 400.0), np.arange(25, dtype=float)])
    puntos = np.vstack([*puntos, lejana])

    rhos_sin, _, _ = picos_de_rho(puntos, 0.0)
    rhos_con, _, _ = picos_de_rho(puntos, 0.0, fusionar=True)

    assert rhos_sin.size > 2, "el sintético debe reproducir los subpicos de la rampa"
    assert rhos_con.size == 2
    assert abs(rhos_con[1] - 400.0) <= 0.5
    assert 153.0 <= rhos_con[0] <= 159.0


def test_picos_de_rho_fusionar_conserva_orillas_separadas():
    """Dos bordes reales separados no se fusionan: el valle cae por debajo del umbral bajo."""
    ys = np.arange(40, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 0.0), ys]),
        np.column_stack([np.full(ys.size, 58.5), ys]),
    ])

    rhos, conteos, _ = picos_de_rho(puntos, 0.0, fusionar=True)

    assert rhos.size == 2
    assert abs((rhos[1] - rhos[0]) - 58.5) <= 0.5
    assert np.allclose(conteos, 40.0)


def test_picos_de_rho_rechaza_pesos_de_longitud_distinta():
    puntos = np.array([[10.0, 0.0], [20.0, 0.0]])

    with pytest.raises(ValueError):
        picos_de_rho(puntos, 0.0, pesos=np.array([1.0]))


def test_mejor_direccion_trazos_propaga_pesos_y_fusion():
    """La dirección ganadora usa los mismos picos ponderados/fusionados."""
    from src.odin.Procesamiento import mejor_direccion_trazos

    imagen = np.full((80, 320), 240.0)
    imagen[:, 100:150] = 40.0
    ys = np.arange(5, 75, dtype=float)
    xs_rampa = np.arange(98.0, 102.0, 0.5)
    rampa = [
        np.column_stack([np.full(20, x), np.arange(20, dtype=float)])
        for x in xs_rampa
    ]
    puntos = np.vstack([
        *rampa,
        np.column_stack([np.full(ys.size, 100.0), ys]),
        np.column_stack([np.full(ys.size, 150.0), ys]),
    ])
    pesos = np.linspace(0.2, 1.0, puntos.shape[0])
    direcciones = [(100.0, 0.0, 60, 60, 0.0)]

    resultado = mejor_direccion_trazos(
        imagen, puntos, direcciones, pesos=pesos, fusionar=True,
        max_separacion=200.0,
    )

    assert resultado is not None
    rhos = resultado[1]
    pares = resultado[5]
    assert len(rhos) == 2
    assert pares == [(0, 1)]
    assert abs(abs(rhos[1] - rhos[0]) - 50.0) <= 1.0


# ---------------------------------------------------------------------------
# Igualdad exacta (S2b): _asignar_mas_cercana == np.argmin(distancias, axis=1)
# ---------------------------------------------------------------------------

def test_asignar_mas_cercana_theta_unico_ordenado():
    """S2b: theta único con rhos ordenados → igualdad exacta con np.argmin."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    # Rhos ordenados ascendente
    rhos = np.array([10.0, 20.0, 30.0, 40.0])
    thetas = np.zeros(4)
    # Puntos distribuidos uniformemente
    puntos = np.array([[15.0, 0.0], [25.0, 0.0], [35.0, 0.0], [45.0, 0.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)


def test_asignar_mas_cercana_theta_unico_desordenado():
    """S2b: theta único con rhos desordenados → igualdad exacta con np.argmin."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    # Rhos desordenados
    rhos = np.array([40.0, 10.0, 30.0, 20.0])
    thetas = np.zeros(4)
    puntos = np.array([[15.0, 0.0], [25.0, 0.0], [35.0, 0.0], [45.0, 0.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)


def test_asignar_mas_cercana_empate_equidistante():
    """S2b: empate exacto (rhos [10,20] y punto en x=15) → menor índice original."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    # Punto equidistante a x=10 y x=20 (a 5 de cada uno)
    rhos = np.array([10.0, 20.0])
    thetas = np.zeros(2)
    puntos = np.array([[15.0, 0.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)
    # El empate debe resolverse favoreciendo el índice menor
    assert mas_cercana[0] == 0  # no 1


def test_asignar_mas_cercana_rhos_repetidos():
    """S2b: rhos repetidos → índice original mínimo de la corrida."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    # Rhos con valores repetidos
    rhos = np.array([10.0, 10.0, 20.0, 20.0])
    thetas = np.zeros(4)
    puntos = np.array([[5.0, 0.0], [15.0, 0.0], [25.0, 0.0], [35.0, 0.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)


def test_asignar_mas_cercana_k_igual_1():
    """S2b: K=1 → siempre 0."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    rhos = np.array([15.0])
    thetas = np.zeros(1)
    puntos = np.array([[5.0, 0.0], [25.0, 0.0], [35.0, 0.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)
    assert np.all(mas_cercana == 0)


def test_asignar_mas_cercana_n_igual_0():
    """S2b: N=0 → arreglo vacío sin excepción."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    rhos = np.array([10.0, 20.0])
    thetas = np.zeros(2)
    puntos = np.empty((0, 2), dtype=float)

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    assert np.array_equal(mas_cercana, argmin)
    assert mas_cercana.size == 0


# ---------------------------------------------------------------------------
# Thetas mezclados (S2b): igualdad exacta con bloques
# ---------------------------------------------------------------------------

def test_asignar_mas_cercana_thetas_mezclados():
    """S2b: thetas mezclados → igualdad exacta (argmin por bloques)."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    # Thetas distintos: [0, pi/4, 0, pi/4]
    thetas = np.array([0.0, np.pi/4, 0.0, np.pi/4])
    rhos = np.array([10.0, 10.0, 20.0, 20.0])
    puntos = np.array([[5.0, 0.0], [5.0, 5.0], [15.0, 0.0], [15.0, 5.0]])

    mas_cercana, _ = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    argmin = np.argmin(distancias, axis=1)

    # Por bloques el argmin es exacto: cada fila coincide con la matriz completa.
    assert np.array_equal(mas_cercana, argmin)


def test_asignar_mas_cercana_k_0():
    """S2b: K=0 → resultados vacíos sin excepción."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    rhos = np.array([])
    thetas = np.array([])
    puntos = np.array([[5.0, 0.0], [15.0, 0.0]])

    mas_cercana, proyeccion = modulo._asignar_mas_cercana(puntos, rhos, thetas)
    assert mas_cercana.size == 0
    assert proyeccion is None


# ---------------------------------------------------------------------------
# Igualdad con y sin matriz (S2c): asignar_puntos_a_orillas e intensidad_interior
# ---------------------------------------------------------------------------

def test_asignar_puntos_con_y_sin_matriz():
    """S2c: `asignar_puntos_a_orillas` con distancias dada vs sin distancias → mismas máscaras."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    imagen = np.full((60, 200), 200.0)
    imagen[:, 50:71] = 50.0
    ys = np.arange(5, 55, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 50.0), ys]),
        np.column_stack([np.full(ys.size, 70.0), ys]),
    ])
    rhos = np.array([50.0, 70.0])
    thetas = np.zeros(2)
    par = (0, 1)

    # Sin distancias precalculadas
    masc_a_sin, masc_b_sin = asignar_puntos_a_orillas(
        puntos, rhos, thetas, par, distancias=None
    )

    # Con distancias precalculadas
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    masc_a_con, masc_b_con = asignar_puntos_a_orillas(
        puntos, rhos, thetas, par, distancias=distancias
    )

    assert np.array_equal(masc_a_sin, masc_a_con)
    assert np.array_equal(masc_b_sin, masc_b_con)


def test_intensidad_interior_con_y_sin_matriz():
    """S2c: `intensidad_interior` con distancias dada vs sin distancias → mismo resultado."""
    import src.odin.Procesamiento.models.pares_orillas as modulo

    imagen = np.full((60, 200), 200.0)
    imagen[:, 50:71] = 50.0
    ys = np.arange(5, 55, dtype=float)
    puntos = np.vstack([
        np.column_stack([np.full(ys.size, 50.0), ys]),
        np.column_stack([np.full(ys.size, 70.0), ys]),
    ])
    rhos = np.array([50.0, 70.0])
    thetas = np.zeros(2)
    par = (0, 1)

    # Sin distancias precalculadas
    interior_sin = intensidad_interior(imagen, puntos, rhos, thetas, par, distancias=None)

    # Con distancias precalculadas
    distancias = modulo.distancias_perpendiculares(puntos, rhos, thetas)
    interior_con = intensidad_interior(
        imagen, puntos, rhos, thetas, par, distancias=distancias
    )

    assert interior_sin == pytest.approx(interior_con)
    assert interior_sin == pytest.approx(50.0)
