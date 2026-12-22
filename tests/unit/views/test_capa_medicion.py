"""Capa de dibujo de la pestaña «bordes» (issue #215, S2, S4, S9).

Construye `CapaMedicion` y dispara su función de dibujo directamente sobre una
superficie cairo, sin entrar en el bucle de GTK: se verifica que sea un
`Gtk.DrawingArea` aparte del ráster, que pinte con las funciones puras del
módulo, que sin medición no pinte nada y que transforme para dos tamaños de
widget distintos.

Requiere un display GDK para instanciar el widget; sin él los tests se omiten
(mismo patrón que `tests/integration/test_visor_real_instalado.py`).
"""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')

import cairo
import numpy as np
import pytest
from gi.repository import Gdk, Gtk

from odin.Ajustes import MedicionTrazo
from odin.views import overlay_medicion as overlay
from odin.views.overlay_medicion import CapaMedicion

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir la capa",
)


def _trazo(imagen: tuple[int, int]) -> MedicionTrazo:
    """Trazo horizontal cuyo tramo medido cabe dentro de `imagen`.

    Orillas en y=10 e y=30 (ancho 20), puntos entre x=20 y x=80.
    """
    return MedicionTrazo(
        linea_a=np.array([0.0, 10.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 30.0, 1.0, 0.0]),
        ancho=20.0,
        centro=np.array([0.0, 20.0, 1.0, 0.0]),
        puntos_a=np.array([[20.0, 10.0], [80.0, 10.0]]),
        puntos_b=np.array([[20.0, 30.0], [80.0, 30.0]]),
        definicion="rectas",
    )


def _superficie(ancho: int, alto: int):
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, ancho, alto)
    return superficie, cairo.Context(superficie)


def _pintada(superficie: cairo.ImageSurface, x: float, y: float, radio: int = 2) -> bool:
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
            if datos[py * paso + px * 4 + 3] != 0:
                return True
    return False


def _transparente(superficie: cairo.ImageSurface) -> bool:
    superficie.flush()
    datos = superficie.get_data()
    return all(datos[i] == 0 for i in range(3, len(datos), 4))


def _dibujar(capa: CapaMedicion, ancho: int, alto: int):
    """Dispara la función de dibujo de la capa sobre una superficie nueva."""
    superficie, cr = _superficie(ancho, alto)
    capa.al_dibujar(capa, cr, ancho, alto)
    return superficie


def test_la_capa_es_un_drawing_area_aparte_del_raster() -> None:
    """S2: la geometría va en su propia capa, nunca pintada en el ráster."""
    capa = CapaMedicion()

    assert isinstance(capa, Gtk.DrawingArea)
    assert capa.get_parent() is None, "la capa nace suelta; la ventana la monta"


def test_sin_medicion_la_capa_no_pinta_nada() -> None:
    """S4: sin medición no se dibuja nada (ni respaldos presentados como tal)."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)

    superficie = _dibujar(capa, 200, 100)

    assert _transparente(superficie)


def test_con_medicion_la_capa_pinta_en_su_lugar() -> None:
    """Con la imagen 1:1 el widget recibe las coordenadas de imagen tal cual."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    capa.actualizar(_trazo((200, 100)))

    superficie = _dibujar(capa, 200, 100)

    # El tramo medido va de x=16 a x=84: todo queda lejos de los bordes.
    assert _pintada(superficie, 50, 10), "falta la orilla A en y=10"
    assert _pintada(superficie, 50, 30), "falta la orilla B en y=30"
    assert _pintada(superficie, 50, 14), "falta la cota entre las orillas"
    assert _pintada(superficie, 30, 20), "falta la línea de centro"


def test_limpiar_deja_la_capa_vacia() -> None:
    """S6/S4: la medición sale de la capa y el repintado no deja geometry vieja."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    capa.actualizar(_trazo((200, 100)))

    capa.limpiar()

    assert capa.medicion is None
    superficie = _dibujar(capa, 200, 100)
    assert _transparente(superficie)


def test_la_capa_transforma_para_dos_tamanos_de_widget_distintos() -> None:
    """S9: el mismo punto de imagen cae donde corresponde en cada tamaño.

    Imagen 100×50: en un widget 100×50 la escala es 1; en un widget 200×150
    la escala es 2 con banda vertical (letterbox de CONTAIN) de 25 px.
    """
    capa = CapaMedicion()
    capa.definir_imagen(100, 50)
    capa.actualizar(_trazo((100, 50)))

    escala_1 = _dibujar(capa, 100, 50)
    assert _pintada(escala_1, 50, 10), "escala 1: la orilla A debe ir en (50, 10)"

    escala_2 = _dibujar(capa, 200, 150)
    # y=10 → 10·2 + 25 = 45; x=50 → 100.
    assert _pintada(escala_2, 100, 45), "escala 2 con letterbox: falta la orilla A"
    assert not _pintada(escala_2, 100, 10, radio=1), (
        "la geometría no se transformó: quedó en la posición de escala 1"
    )


def test_la_capa_usa_las_funciones_puras_del_modulo(monkeypatch) -> None:
    """El repintado pasa por `transformar_contain` y `tramo_medido`."""
    llamadas: dict[str, object] = {}
    original_transformar = overlay.transformar_contain
    original_tramo = overlay.tramo_medido

    def transformar(*args, **kwargs):
        llamadas["transformar_contain"] = llamadas.get("transformar_contain", 0) + 1
        return original_transformar(*args, **kwargs)

    def tramo(*args, **kwargs):
        llamadas["tramo_medido"] = llamadas.get("tramo_medido", 0) + 1
        return original_tramo(*args, **kwargs)

    monkeypatch.setattr(overlay, "transformar_contain", transformar)
    monkeypatch.setattr(overlay, "tramo_medido", tramo)

    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    capa.actualizar(_trazo((200, 100)))
    _dibujar(capa, 200, 100)

    assert llamadas.get("tramo_medido"), "la capa no usó `tramo_medido`"
    assert llamadas.get("transformar_contain"), "la capa no usó `transformar_contain`"


# --- S3: CapaMedicion con lista de mediciones ---------------------------

def test_capa_acepta_lista_de_trazos_en_actualizar() -> None:
    """S3: `actualizar()` acepta una lista de trazos y la guarda normalizada."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    trazo1 = _trazo((200, 100))
    trazo2 = MedicionTrazo(
        linea_a=np.array([0.0, 70.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 90.0, 1.0, 0.0]),
        ancho=25.0,
        centro=np.array([0.0, 80.0, 1.0, 0.0]),
        puntos_a=np.array([[30.0, 70.0], [90.0, 70.0]]),
        puntos_b=np.array([[30.0, 90.0], [90.0, 90.0]]),
        definicion="perfil",
    )
    lista = [trazo1, trazo2]

    capa.actualizar(lista)

    assert capa.medicion == lista, "la capa debe guardar la lista completa"


def test_capa_limpiar_pone_medicion_none() -> None:
    """S3: `limpiar()` pone `None` incluso si tenía una lista."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    trazo = _trazo((200, 100))
    lista = [trazo]

    capa.actualizar(lista)
    capa.limpiar()

    assert capa.medicion is None


def test_capa_pinta_cada_trazo_de_una_lista() -> None:
    """S3: con lista de dos trazos, la capa pinta la geometría de ambos."""
    capa = CapaMedicion()
    capa.definir_imagen(200, 100)
    trazo1 = _trazo((200, 100))
    trazo2 = MedicionTrazo(
        linea_a=np.array([0.0, 70.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 90.0, 1.0, 0.0]),
        ancho=25.0,
        centro=np.array([0.0, 80.0, 1.0, 0.0]),
        puntos_a=np.array([[30.0, 70.0], [90.0, 70.0]]),
        puntos_b=np.array([[30.0, 90.0], [90.0, 90.0]]),
        definicion="perfil",
    )
    lista = [trazo1, trazo2]

    # Actualizar la capa con la lista de trazos
    capa.actualizar(lista)
    superficie, cr = _superficie(200, 100)
    capa.al_dibujar(capa, cr, 200, 100)

    # Primer trazo (y=10, 30, centro y=20)
    assert _pintada(superficie, 50, 10), "falta orilla A del primer trazo"
    assert _pintada(superficie, 50, 30), "falta orilla B del primer trazo"
    # Segundo trazo (y=70, 90, centro y=80)
    assert _pintada(superficie, 50, 70), "falta orilla A del segundo trazo"
    assert _pintada(superficie, 50, 90), "falta orilla B del segundo trazo"
