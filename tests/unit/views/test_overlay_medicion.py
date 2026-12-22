"""Funciones puras del overlay de geometría medida (issue #215, S1, S4, S7-S9).

Ningún test de este archivo construye un widget: la transformación imagen→widget
(CONTAIN), el recorte del tramo medido, los extremos de la cota y el formato del
texto son funciones de módulo de `odin.views.overlay_medicion` y se prueban con
numpy y cairo puros, sin display GDK.
"""

import cairo
import numpy as np
import pytest

from odin.Ajustes import MedicionCirculo, MedicionTrazo
from odin.views import overlay_medicion as overlay
from odin.views.overlay_medicion import (
    extremos_cota,
    geometria_circulo,
    texto_cota,
    texto_procedencia,
    tramo_medido,
    transformar_contain,
)

# Imagen de prueba: 200×100 px (ancho × alto).
IMAGEN = (200, 100)


def _trazo_horizontal() -> MedicionTrazo:
    """Trazo horizontal de 40 px de ancho medido entre x=50 y x=150."""
    return MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=40.0,
        centro=np.array([0.0, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="perfil",
    )


def _circulo_prueba() -> MedicionCirculo:
    """Círculo de radio 30 px centrado en (100, 50)."""
    return MedicionCirculo(
        centro=np.array([100.0, 50.0]),
        radio_ajustado=30.0,
        radio_hough=30.0,
        pv=0.1,
        cobertura=0.9,
        hueco_deg=10.0,
        puntos=np.array([[130.0, 50.0], [100.0, 80.0], [70.0, 50.0]]),
    )


def _superficie(ancho: int, alto: int):
    """Superficie ARGB32 transparente más su contexto cairo."""
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, ancho, alto)
    return superficie, cairo.Context(superficie)


def _pintada(superficie: cairo.ImageSurface, x: float, y: float, radio: int = 2) -> bool:
    """¿Hay algún píxel con alfa ≠ 0 en la vecindad de (x, y)?"""
    superficie.flush()
    datos = superficie.get_data()
    paso = superficie.get_stride()
    x0, y0 = int(round(x)), int(round(y))
    for dy in range(-radio, radio + 1):
        for dx in range(-radio, radio + 1):
            px, py = x0 + dx, y0 + dy
            if not (0 <= px < superficie.get_width()):
                continue
            if not (0 <= py < superficie.get_height()):
                continue
            if datos[py * paso + px * 4 + 3] != 0:  # ARGB32: alfa en byte 3
                return True
    return False


def _transparente(superficie: cairo.ImageSurface) -> bool:
    """¿No se pintó un solo píxel de la superficie?"""
    superficie.flush()
    datos = superficie.get_data()
    return all(datos[i] == 0 for i in range(3, len(datos), 4))


# --- S5/S9: transformación imagen → widget (ContentFit.CONTAIN) --------------


def test_transformar_contain_centra_con_letterbox_vertical() -> None:
    """Imagen 100×50 en widget 100×100: escala 1 y 25 px de banda arriba."""
    assert transformar_contain((10.0, 10.0), (100, 50), (100, 100)) == pytest.approx(
        (10.0, 35.0)
    )
    assert transformar_contain((100.0, 50.0), (100, 50), (100, 100)) == pytest.approx(
        (100.0, 75.0)
    )


def test_transformar_contain_centra_con_letterbox_lateral() -> None:
    """Imagen 100×100 en widget 300×100: escala 1 y 100 px a cada lado."""
    assert transformar_contain((0.0, 0.0), (100, 100), (300, 100)) == pytest.approx(
        (100.0, 0.0)
    )
    assert transformar_contain((50.0, 50.0), (100, 100), (300, 100)) == pytest.approx(
        (150.0, 50.0)
    )


def test_transformar_contain_un_punto_conocido_en_dos_tamanos_distintos() -> None:
    """S9: el mismo punto de imagen cae donde corresponde en cada tamaño.

    Imagen 100×50: en un widget 100×50 la escala es 1 (sin banda); en un
    widget 200×200 la escala es 2 y queda una banda vertical de 50 px.
    """
    assert transformar_contain((10.0, 10.0), (100, 50), (100, 50)) == pytest.approx(
        (10.0, 10.0)
    )
    assert transformar_contain((10.0, 10.0), (100, 50), (200, 200)) == pytest.approx(
        (20.0, 70.0)
    )


def test_transformar_contain_se_reexporta_desde_transformacion_visor() -> None:
    """S4: la transformación se define en `utils/transformacion_visor` (puro,
    sin GTK) y este módulo la reexporta para no romper los imports existentes."""
    from odin.utils import transformacion_visor

    assert overlay.transformar_contain is transformacion_visor.transformar_contain
    # La inversa también vive en el módulo puro, junto a su directa.
    assert callable(transformacion_visor.destransformar_contain)


# --- S1/S7: recorte del tramo medido y extremos de la cota -------------------


def test_tramo_medido_recorta_al_tramo_con_el_margen() -> None:
    """Las orillas cubren los puntos medidos + margen, no la foto completa."""
    tramo = tramo_medido(_trazo_horizontal())

    assert tramo is not None
    for segmento in (tramo.orilla_a, tramo.orilla_b, tramo.centro):
        (x0, _y0), (x1, _y1) = segmento
        assert x0 == pytest.approx(46.0)  # 50 − margen(4)
        assert x1 == pytest.approx(154.0)  # 150 + margen(4)


def test_tramo_medido_no_de_borde_a_borde_de_la_foto() -> None:
    """S1: el tramo dibujado nunca llega a los bordes de la imagen."""
    tramo = tramo_medido(_trazo_horizontal())

    assert tramo is not None
    (x0, _), (x1, _) = tramo.orilla_a
    assert x0 > 0 and x1 < IMAGEN[0] - 1, (
        f"la orilla A [{x0}, {x1}] toca el borde de la imagen {IMAGEN}"
    )
    (x0, _), (x1, _) = tramo.orilla_b
    assert x0 > 0 and x1 < IMAGEN[0] - 1


def test_tramo_medido_cae_sobre_cada_recta_ajustada() -> None:
    """Cada segmento vive exactamente sobre su `linea_a` / `linea_b`."""
    tramo = tramo_medido(_trazo_horizontal())

    assert tramo is not None
    assert {p[1] for p in tramo.orilla_a} == {20.0}
    assert {p[1] for p in tramo.orilla_b} == {60.0}
    assert {p[1] for p in tramo.centro} == {40.0}


def test_extremos_cota_mide_exactamente_el_ancho() -> None:
    """S7: la cota dibujada mide `medicion.ancho` (no la separación a ojo)."""
    trazo = _trazo_horizontal()
    e1, e2 = extremos_cota(trazo, tramo_medido(trazo))

    longitud = float(np.hypot(e2[0] - e1[0], e2[1] - e1[1]))
    assert longitud == pytest.approx(trazo.ancho, abs=1e-9)


def test_extremos_cota_es_perpendicular_a_las_orillas() -> None:
    trazo = _trazo_horizontal()
    e1, e2 = extremos_cota(trazo, tramo_medido(trazo))

    direccion_cota = np.array([e2[0] - e1[0], e2[1] - e1[1]])
    direccion_orilla = np.array([1.0, 0.0])  # trazo horizontal
    producto = float(direccion_cota @ direccion_orilla) / float(
        np.linalg.norm(direccion_cota)
    )
    assert abs(producto) == pytest.approx(0.0, abs=1e-9)


def test_extremos_cota_une_las_dos_orillas() -> None:
    """S7: cada extremo cae sobre su orilla (±0,5 px)."""
    trazo = _trazo_horizontal()
    e1, e2 = extremos_cota(trazo, tramo_medido(trazo))

    def distancia_a_recta(punto, recta) -> float:
        origen = recta[:2]
        direccion = recta[2:4] / np.linalg.norm(recta[2:4])
        relativo = np.array(punto) - origen
        # Distancia perpendicular 2D sin `np.cross` (deprecado en NumPy 2).
        return float(abs(relativo[0] * direccion[1] - relativo[1] * direccion[0]))

    assert distancia_a_recta(e1, trazo.linea_a) == pytest.approx(0.0, abs=0.5)
    assert distancia_a_recta(e2, trazo.linea_b) == pytest.approx(0.0, abs=0.5)


def test_extremos_cota_esta_en_el_tramo_medio() -> None:
    trazo = _trazo_horizontal()
    tramo = tramo_medido(trazo)
    e1, e2 = extremos_cota(trazo, tramo)

    medio_cota = (0.5 * (e1[0] + e2[0]), 0.5 * (e1[1] + e2[1]))
    medio_tramo = (
        0.5 * (tramo.centro[0][0] + tramo.centro[1][0]),
        0.5 * (tramo.centro[0][1] + tramo.centro[1][1]),
    )
    assert medio_cota == pytest.approx(medio_tramo)


# --- S1/S7: formato del valor y de la procedencia ----------------------------


@pytest.mark.parametrize(
    "ancho",
    [294.840, 58.3727, 40.0, 12.3456],
)
def test_texto_cota_repite_el_numero_medido_con_tres_decimales(ancho: float) -> None:
    """S7: |texto − medicion.ancho| < 0,01 px y tres decimales como el board."""
    texto = texto_cota(ancho)

    assert texto.endswith(" px")
    parte, _unidad = texto.split()
    decimales = parte.split(".")[1]
    assert len(decimales) == 3, f"el valor debe llevar tres decimales: {texto!r}"
    assert abs(float(parte) - ancho) < 0.01


def test_texto_procedencia_sale_de_la_definicion() -> None:
    """S1: la cota declara con qué definición se midió (#214)."""
    assert texto_procedencia("perfil") == "por perfil"
    assert texto_procedencia("rectas") == "por rectas"


# --- S8: círculo -------------------------------------------------------------


def test_geometria_circulo_devuelve_el_centro_y_el_radio_medidos() -> None:
    """S8: el círculo dibujado pasa por el centro y radio de la medición."""
    circulo = _circulo_prueba()

    centro, radio = geometria_circulo(circulo)

    assert centro == (100.0, 50.0)
    assert radio == circulo.radio_ajustado


# --- S2/S4: dibujo sobre cairo ------------------------------------------------


def test_dibujar_sin_medicion_no_pinta_nada() -> None:
    """S4: sin medición la capa no dibuja nada, ni siquiera un respaldo."""
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, None, IMAGEN, IMAGEN)

    assert _transparente(superficie)


def test_dibujar_sin_dimensiones_de_imagen_no_pinta_nada() -> None:
    """Sin la imagen publicada no hay transformación posible: no se pinta."""
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, _trazo_horizontal(), (0, 0), IMAGEN)

    assert _transparente(superficie)


def test_dibujar_trazo_pinta_orillas_centro_y_cota_en_su_lugar() -> None:
    """S7 con transformada identidad: cada elemento en su coordenada de imagen."""
    trazo = _trazo_horizontal()
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, trazo, IMAGEN, IMAGEN)

    assert _pintada(superficie, 100, 20), "falta la orilla A en y=20"
    assert _pintada(superficie, 100, 60), "falta la orilla B en y=60"
    assert _pintada(superficie, 60, 40), "falta la línea de centro en y=40"
    assert _pintada(superficie, 100, 40), "falta la cota entre las orillas"
    # Fuera de la geometría no debe haber nada.
    assert not _pintada(superficie, 180, 80, radio=1)


def test_dibujar_trazo_usa_las_funciones_puras_del_modulo(monkeypatch) -> None:
    """La capa dibuja con `tramo_medido`, `extremos_cota`, `transformar_contain`
    y `texto_cota`; el texto de la cota sale del número medido."""
    trazo = _trazo_horizontal()
    llamadas: dict[str, object] = {}

    original_transformar = overlay.transformar_contain
    original_tramo = overlay.tramo_medido
    original_cota = overlay.extremos_cota
    original_texto = overlay.texto_cota

    def transformar(*args, **kwargs):
        llamadas["transformar_contain"] = llamadas.get("transformar_contain", 0) + 1
        return original_transformar(*args, **kwargs)

    def tramo(*args, **kwargs):
        llamadas["tramo_medido"] = llamadas.get("tramo_medido", 0) + 1
        return original_tramo(*args, **kwargs)

    def cota(*args, **kwargs):
        llamadas["extremos_cota"] = llamadas.get("extremos_cota", 0) + 1
        return original_cota(*args, **kwargs)

    def texto(ancho: float) -> str:
        llamadas["ancho_medido"] = ancho
        resultado = original_texto(ancho)
        llamadas["texto_cota"] = resultado
        return resultado

    monkeypatch.setattr(overlay, "transformar_contain", transformar)
    monkeypatch.setattr(overlay, "tramo_medido", tramo)
    monkeypatch.setattr(overlay, "extremos_cota", cota)
    monkeypatch.setattr(overlay, "texto_cota", texto)

    _superf, cr = _superficie(*IMAGEN)
    overlay.dibujar_medicion(cr, trazo, IMAGEN, IMAGEN)

    assert llamadas.get("tramo_medido"), "la capa no usó `tramo_medido`"
    assert llamadas.get("extremos_cota"), "la capa no usó `extremos_cota`"
    assert llamadas.get("transformar_contain"), "la capa no usó `transformar_contain`"
    assert llamadas.get("ancho_medido") == trazo.ancho, (
        "el texto de la cota no salió de `medicion.ancho`"
    )
    texto_dibujado = str(llamadas.get("texto_cota"))
    assert abs(float(texto_dibujado.split()[0]) - trazo.ancho) < 0.01


def test_dibujar_circulo_pinta_el_circulo_en_el_centro_y_radio_medidos() -> None:
    """S8: la circunferencia pasa por (cx ± r, cy) y el centro queda marcado."""
    circulo = _circulo_prueba()
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, circulo, IMAGEN, IMAGEN)

    assert _pintada(superficie, 130, 50), "falta la circunferencia en cx + r"
    assert _pintada(superficie, 70, 50), "falta la circunferencia en cx − r"
    assert _pintada(superficie, 100, 80), "falta la circunferencia en cy + r"
    assert _pintada(superficie, 100, 50), "falta la marca del centro"
    # Fuera del círculo, cerca del centro: nada.
    assert not _pintada(superficie, 110, 50, radio=1)


def test_dibujar_circulo_usa_geometria_circulo_del_modulo(monkeypatch) -> None:
    """El radio dibujado sale de `geometria_circulo`, no de un número aparte."""
    circulo = _circulo_prueba()
    llamadas: dict[str, object] = {}
    original = overlay.geometria_circulo

    def geometria(medicion):
        llamadas["geometria_circulo"] = medicion
        return original(medicion)

    monkeypatch.setattr(overlay, "geometria_circulo", geometria)
    _superf, cr = _superficie(*IMAGEN)
    overlay.dibujar_medicion(cr, circulo, IMAGEN, IMAGEN)

    assert llamadas.get("geometria_circulo") is circulo


# --- S3: dibujo de lista de mediciones (multi-trazo) ------------------------

def _trazo_desplazado_y() -> MedicionTrazo:
    """Segundo trazo horizontal en y=70..90, desplazado verticalmente."""
    return MedicionTrazo(
        linea_a=np.array([0.0, 70.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 90.0, 1.0, 0.0]),
        ancho=40.0,
        centro=np.array([0.0, 80.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 70.0], [150.0, 70.0]]),
        puntos_b=np.array([[50.0, 90.0], [150.0, 90.0]]),
        definicion="perfil",
    )


def test_dibujar_medicion_con_lista_de_dos_trazos_pinta_ambos() -> None:
    """S3: con lista de dos trazos, pinta orillas, centro y cota de AMBOS."""
    trazo1 = _trazo_horizontal()
    trazo2 = _trazo_desplazado_y()
    lista_trazos = [trazo1, trazo2]
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, lista_trazos, IMAGEN, IMAGEN)

    # Primer trazo (y=20..60, centro y=40)
    assert _pintada(superficie, 100, 20), "falta orilla A del primer trazo en y=20"
    assert _pintada(superficie, 100, 60), "falta orilla B del primer trazo en y=60"
    assert _pintada(superficie, 60, 40), "falta centro del primer trazo en y=40"
    assert _pintada(superficie, 100, 40), "falta cota del primer trazo"
    # Segundo trazo (y=70..90, centro y=80)
    assert _pintada(superficie, 100, 70), "falta orilla A del segundo trazo en y=70"
    assert _pintada(superficie, 100, 90), "falta orilla B del segundo trazo en y=90"
    assert _pintada(superficie, 60, 80), "falta centro del segundo trazo en y=80"
    assert _pintada(superficie, 100, 80), "falta cota del segundo trazo"
    # Fuera de la geometría de ambos trazos: nada.
    assert not _pintada(superficie, 180, 80, radio=1), "pintó donde no debería"
    # Ambas cotas deben estar visibles
    assert _pintada(superficie, 100, 40), "cota del primer trazo no pintada"
    assert _pintada(superficie, 100, 80), "cota del segundo trazo no pintada"


def test_dibujar_medicion_con_lista_vacia_no_pinta_nada() -> None:
    """S3: lista vacía no dibuja nada."""
    superficie, cr = _superficie(*IMAGEN)

    overlay.dibujar_medicion(cr, [], IMAGEN, IMAGEN)

    assert _transparente(superficie)


def test_dibujar_medicion_con_circulo_en_lista_solo_pinta_este() -> None:
    """S3: si la lista contiene un círculo, se pinta el círculo."""
    circulo = _circulo_prueba()
    superficie, cr = _superficie(200, 100)

    overlay.dibujar_medicion(cr, [circulo], IMAGEN, (200, 100))

    assert _pintada(superficie, 130, 50), "falta circunferencia en cx + r"
    assert _pintada(superficie, 70, 50), "falta circunferencia en cx - r"
    assert _pintada(superficie, 100, 50), "falta marca del centro"
