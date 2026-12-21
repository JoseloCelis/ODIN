"""ROI de recorte persistente y editable en el visor interactivo (S1, S3; T3).

El rectángulo de recorte se dibuja en el `Gtk.DrawingArea` del overlay con
`color.warning #F59E0B` a 2 px (`border.thick`) y cuatro asas de esquina: al
soltar el ratón permanece visible, se mueve arrastrando desde adentro y se
redimensiona desde un asa; un arrastre desde afuera crea uno nuevo. Todo se
guarda en coordenadas de imagen, así que el ROI apunta a la misma región de
píxeles aunque el widget cambie de tamaño, y `x1..y2` lo exponen en coordenadas
de widget del tamaño actual (S4), que es lo que `handleImage.recortar_imagen`
lee.

Requiere un display GDK para construir el visor; sin él los tests se omiten
(mismo patrón que `tests/unit/views/test_capa_medicion.py`).
"""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
gi.require_version('GdkPixbuf', '2.0')

import cairo
import pytest
from gi.repository import Gdk, GdkPixbuf

from odin.views.interactive_viewer import VisualizadorInteractivo

pytestmark = pytest.mark.skipif(
    Gdk.Display.get_default() is None,
    reason="requiere un display GDK para construir el visor",
)

# Imagen de prueba 200×100 y visor 400×200: escala 2 exacta, sin banda.
IMAGEN = (200, 100)
VISOR = (400, 200)


# --- Dobles y utilidades -----------------------------------------------------


def _pixbuf(ancho: int, alto: int) -> GdkPixbuf.Pixbuf:
    return GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, ancho, alto)


def _superficie(ancho: int, alto: int):
    """Superficie ARGB32 transparente más su contexto cairo."""
    superficie = cairo.ImageSurface(cairo.FORMAT_ARGB32, ancho, alto)
    return superficie, cairo.Context(superficie)


def _repintar(visor: VisualizadorInteractivo, ancho: int, alto: int):
    """Pinta la capa y fija su tamaño (las pruebas no asignan el widget)."""
    superficie, cr = _superficie(ancho, alto)
    visor.draw_callback(visor.capa_dibujo, cr, ancho, alto)
    return superficie


def _visor(ancho_img: int = 200, alto_img: int = 100) -> VisualizadorInteractivo:
    """Visor con imagen cargada y tamaño de widget fijado por un primer repintado."""
    visor = VisualizadorInteractivo()
    visor.cargar_imagen(_pixbuf(ancho_img, alto_img))
    _repintar(visor, *VISOR)
    return visor


def _arrastre(visor: VisualizadorInteractivo, x0, y0, x1, y1) -> None:
    """Simula un arrastre completo de ratón sobre la capa de dibujo."""
    visor.on_drag_begin(None, x0, y0)
    visor.on_drag_update(None, x1 - x0, y1 - y0)
    visor.on_drag_end(None, x1 - x0, y1 - y0)


def _pixel(superficie, x: int, y: int) -> tuple[int, int, int, int]:
    """(R, G, B, A) del píxel (x, y) de una superficie ARGB32 premultiplicada."""
    superficie.flush()
    datos = superficie.get_data()
    paso = superficie.get_stride()
    i = y * paso + x * 4
    return (datos[i + 2], datos[i + 1], datos[i], datos[i + 3])


def _es_ambar(pixeles: tuple[int, int, int, int], min_alfa: int = 200) -> bool:
    """¿Es el píxel `color.warning #F59E0B` opaco (borde o asa)?"""
    r, g, b, a = pixeles
    return a >= min_alfa and 200 <= r <= 255 and 120 <= g <= 200 and b <= 60


def _transparente(superficie) -> bool:
    """¿No se pintó un solo píxel de la superficie?"""
    superficie.flush()
    datos = superficie.get_data()
    paso = superficie.get_stride()
    ancho = superficie.get_width()
    alto = superficie.get_height()
    return all(
        datos[y * paso + x * 4 + 3] == 0
        for y in range(alto)
        for x in range(ancho)
    )


# --- S1: el rectángulo permanece visible después de soltar -------------------


def test_el_rectangulo_persiste_al_soltar_el_raton() -> None:
    """S1: al soltar el ratón el ROI sigue visible y legible por `recortar_imagen`."""
    visor = _visor()

    _arrastre(visor, 40, 30, 240, 130)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (40, 30, 240, 130)
    )
    superficie = _repintar(visor, *VISOR)
    assert _es_ambar(_pixel(superficie, 140, 30)), (
        "el borde superior del ROI no quedó ámbar tras soltar el ratón"
    )


def test_durante_el_arrastre_se_ve_el_rectangulo_en_creacion() -> None:
    """S1: mientras se arrastra, el rectángulo en curso se pinta (como antes)."""
    visor = _visor()

    visor.on_drag_begin(None, 40, 30)
    visor.on_drag_update(None, 100, 50)
    superficie = _repintar(visor, *VISOR)

    assert _es_ambar(_pixel(superficie, 90, 30)), (
        "el rectángulo en curso no se dibujó durante el arrastre"
    )

    visor.on_drag_end(None, 100, 50)
    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (40, 30, 140, 80)
    )


# --- S1: estilo del board 06 -------------------------------------------------


def test_el_rectangulo_es_ambar_de_2_px_con_cuatro_asas() -> None:
    """S1: `color.warning #F59E0B` a 2 px (`border.thick`) con asas de esquina."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)
    superficie = _repintar(visor, *VISOR)

    # Borde de 2 px sobre el borde superior (x=140, lejos de las esquinas):
    # las filas 29 y 30 son opacas y ámbar; dos filas afuera, nada.
    assert _pixel(superficie, 140, 27)[3] == 0
    assert _pixel(superficie, 140, 28)[3] <= 8, "el borde mide más de 2 px"
    assert _es_ambar(_pixel(superficie, 140, 29))
    assert _es_ambar(_pixel(superficie, 140, 30))

    # Relleno translúcido del interior (alpha≈ 0.15).
    alfa_centro = _pixel(superficie, 140, 80)[3]
    assert 20 <= alfa_centro <= 60, f"relleno inesperado: alfa={alfa_centro}"

    # Asas: cuadrados de ~8 px en las cuatro esquinas, fuera del borde.
    for cx, cy in ((42, 27), (238, 27), (42, 133), (238, 133)):
        assert _es_ambar(_pixel(superficie, cx, cy)), f"falta la asa cerca de ({cx}, {cy})"

    # Fuera del rectángulo no se pinta nada.
    assert _pixel(superficie, 300, 170)[3] == 0


# --- S1: mover y redimensionar con el mouse ----------------------------------


def test_arrastre_desde_adentro_mueve_el_rectangulo() -> None:
    """S1: arrastrar desde dentro desplaza el ROI conservando su tamaño."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)

    _arrastre(visor, 100, 60, 140, 80)  # delta de widget (40, 20) = imagen (20, 10)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (80, 50, 280, 150)
    )


def test_arrastre_desde_un_asa_redimensiona_el_rectangulo() -> None:
    """S1: arrastrar una asa de esquina mueve esa esquina y fija la opuesta."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)

    _arrastre(visor, 240, 130, 300, 160)  # asa inferior derecha

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (40, 30, 300, 160)
    ), "la esquina opuesta (ancla) se movió al redimensionar"


def test_arrastre_fuera_del_rectangulo_crea_otro_nuevo() -> None:
    """S1: un arrastre desde afuera reemplaza al ROI por uno nuevo."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)

    _arrastre(visor, 20, 150, 100, 190)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (20, 150, 100, 190)
    )


# --- S1/S4: acotado a la imagen y mínimo de 5 px ------------------------------


def test_el_rectangulo_se_acota_a_la_imagen() -> None:
    """S1: ni crear ni mover pueden sacar el ROI de los píxeles de la imagen."""
    visor = _visor()

    _arrastre(visor, -50, -50, 600, 400)

    # Creado fuera de todo límite: queda exactamente la imagen completa.
    imagen_completa = (0, 0, *VISOR)
    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        imagen_completa
    )

    # Mover la imagen completa no la desplaza: ya ocupa todos los píxeles.
    _arrastre(visor, 200, 100, 260, 140)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        imagen_completa
    )


def test_un_arrastre_menor_a_5_px_no_altera_el_rectangulo() -> None:
    """S1/S4: rige el mismo mínimo de 5 px que `handleImage.recortar_imagen`."""
    visor = _visor()

    # Un arrastre diminuto sin ROI previo no crea un recorte fantasma.
    _arrastre(visor, 100, 100, 102, 101)
    assert (visor.x1, visor.y1, visor.x2, visor.y2) == (0, 0, 0, 0)

    _arrastre(visor, 40, 30, 240, 130)
    # Un recorte previo sobrevive a un arrastre diminuto desde afuera.
    _arrastre(visor, 300, 50, 303, 52)
    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (40, 30, 240, 130)
    )


def test_redimensionar_respeta_el_minimo_de_5_px() -> None:
    """S1: la asa no puede cruzar la esquina opuesta ni romper el mínimo."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)

    # La asa se arrastra encima de la esquina opuesta (20, 15) en imagen:
    # el borde se detiene a 5 px del ancla, que es (25, 20) → widget (50, 40).
    _arrastre(visor, 240, 130, 50, 40)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (40, 30, 50, 40)
    )


# --- S1/S4: el ROI vive en coordenadas de imagen ------------------------------


def test_el_rectangulo_apunta_a_la_misma_region_al_redimensionar_el_widget() -> None:
    """S1/S4: el ROI sobrevive al cambio de tamaño del widget sin moverse de la imagen."""
    visor = _visor()  # escala 2
    _arrastre(visor, 40, 30, 240, 130)  # imagen (20, 15, 120, 65)

    # El widget cambia: 600×400 → escala 3 con banda vertical de 50 px.
    superficie = _repintar(visor, 600, 400)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (60, 95, 360, 245)
    )
    # Y el rectángulo pintado sigue coincidiendo con esos getters.
    assert _es_ambar(_pixel(superficie, 200, 95))


def test_los_setters_del_rectangulo_siguen_funcionando() -> None:
    """Compatibilidad (S4): `x1..y2` se pueden escribir y se leen igual."""
    visor = _visor()  # escala 2

    visor.x1, visor.y1, visor.x2, visor.y2 = 50.0, 40.0, 150.0, 90.0

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == pytest.approx(
        (50, 40, 150, 90)
    )


# --- S3: una imagen nueva no hereda el ROI -----------------------------------


def test_cargar_imagen_nueva_limpia_el_rectangulo() -> None:
    """S3: un recorte viejo no puede sobrevivir a una imagen nueva."""
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)

    visor.cargar_imagen(_pixbuf(80, 60))
    superficie = _repintar(visor, *VISOR)

    assert (visor.x1, visor.y1, visor.x2, visor.y2) == (0, 0, 0, 0), (
        "el ROI de la imagen anterior sobrevivió a `cargar_imagen`"
    )
    assert _transparente(superficie), "el ROI viejo sigue pintado"


# --- S6: ROI según modo ------------------------------------------------------


def test_set_recorte_activo_false_devuelve_none_y_conserva_la_region() -> None:
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)
    assert visor._rectangulo_visible() is not None

    visor.set_recorte_activo(False)

    assert visor._recorte_activo is False
    assert visor._rectangulo_visible() is None
    # La región del ROI se conserva (no se borra).
    assert visor._roi_imagen is not None

    visor.set_recorte_activo(True)
    visible = visor._rectangulo_visible()
    assert visible is not None
    rect, con_asas = visible
    assert (rect[0], rect[1], rect[2], rect[3]) == pytest.approx(
        (40, 30, 240, 130)
    )
    assert con_asas is True


def test_set_recorte_activo_false_no_pinta_el_rectangulo() -> None:
    visor = _visor()
    _arrastre(visor, 40, 30, 240, 130)
    visor.set_recorte_activo(False)
    superficie = _repintar(visor, *VISOR)
    assert _transparente(superficie), (
        "el ROI se pintó aunque el modo de recorte está desactivado"
    )


def test_al_crear_roi_se_invoca_al_crear_un_roi_por_arrastre() -> None:
    visor = _visor()
    invocado = []
    visor.al_crear_roi = lambda: invocado.append(True)
    _arrastre(visor, 10, 10, 100, 60)
    assert invocado, "al_crear_roi no se invocó al crear un ROI por arrastre"


def test_al_crear_roi_no_se_invoca_al_mover_redimensionar() -> None:
    visor = _visor()
    invocado = []
    visor.al_crear_roi = lambda: invocado.append(True)
    _arrastre(visor, 40, 30, 240, 130)  # crea un ROI por arrastre
    assert invocado, "la creación de un ROI debe invocar al_crear_roi"
    n = len(invocado)
    _arrastre(visor, 240, 130, 300, 160)  # redimensionar desde una asa
    assert len(invocado) == n
    _arrastre(visor, 100, 60, 140, 80)  # mover desde adentro
    assert len(invocado) == n


def test_al_crear_roi_no_se_invoca_si_el_rectangulo_es_invalido() -> None:
    visor = _visor()
    invocado = []
    visor.al_crear_roi = lambda: invocado.append(True)
    _arrastre(visor, 40, 30, 240, 130)  # crea un ROI por arrastre
    assert invocado
    n = len(invocado)
    _arrastre(visor, 10, 180, 12, 181)  # arrastre < 5 px desde afuera
    assert len(invocado) == n
