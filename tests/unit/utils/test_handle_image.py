"""Registro, recorte y capa de `handleImage` (T1, T2; S1-S2).

Cubre:
  R1. Las funciones del puente registran por `logging`, no por `print`.
  R2. El registro del recorte informa las dimensiones realmente procesadas.
  R3. `recortar_imagen` sin arrastre previo devuelve la imagen completa.
  R4. `on_drag_end` deriva la coordenada Y del eje Y, no del eje X.
  R5. `matriz_a_pixbuf` vive en `views/pixbuf.py` y su contrato no cambia (T2).
  R6. `handleImage` ya no importa GTK ni expone la conversión (S1).
  R7. La fórmula widget→imagen es la inversa pura de `transformar_contain`,
      definida una sola vez en `utils/transformacion_visor` (S4).
"""

import ast
import logging
from pathlib import Path
from types import SimpleNamespace

import cv2 as cv
import numpy as np
import pytest

from src.odin.utils import handleImage, transformacion_visor
from src.odin.views import pixbuf as modulo_pixbuf
from src.odin.views.interactive_viewer import VisualizadorInteractivo


# --- Dobles sin GTK -------------------------------------------------------


class _CapaDibujo:
    """Doble del `Gtk.DrawingArea`: solo importa que el redibujado no falle."""

    def __init__(self) -> None:
        self.redibujos = 0

    def queue_draw(self) -> None:
        self.redibujos += 1


class _Contenedor:
    """Doble del visualizador: expone tamaño del widget y rectángulo arrastrado."""

    def __init__(self, ancho: int, alto: int, **rectangulo: float) -> None:
        self._ancho = ancho
        self._alto = alto
        for nombre, valor in rectangulo.items():
            setattr(self, nombre, valor)

    def get_width(self) -> int:
        return self._ancho

    def get_height(self) -> int:
        return self._alto


def _ventana(
    imagen: np.ndarray,
    modo: int,
    contenedor: _Contenedor,
) -> SimpleNamespace:
    """Arma el objeto que `recortar_imagen` espera: ventana + contenedor."""
    return SimpleNamespace(
        image_loaded=imagen,
        modo_recorte=modo,
        image_container=contenedor,
    )


@pytest.fixture
def imagen_gris() -> np.ndarray:
    """Imagen 200x400 en gris, con valores distintos para detectar el recorte."""
    return np.arange(200 * 400, dtype=np.uint8).reshape(200, 400)


# --- R1: registro por logging, no por print -------------------------------


def test_load_gray_image_registra_sin_escribir_en_stdout(
    tmp_path, capsys, caplog
) -> None:
    ruta = tmp_path / "prueba.png"
    assert cv.imwrite(str(ruta), np.full((40, 60), 128, dtype=np.uint8))

    with caplog.at_level(logging.INFO):
        error, mensaje, matriz = handleImage.load_GrayImage(None, str(ruta))

    salida = capsys.readouterr()
    assert salida.out == "", f"load_GrayImage escribió en stdout: {salida.out!r}"
    assert salida.err == "", f"load_GrayImage escribió en stderr: {salida.err!r}"

    assert error is False
    assert matriz is not None and matriz.shape == (40, 60)
    assert "cargó" in caplog.text.lower()


def test_matriz_a_pixbuf_registra_sin_escribir_en_stdout(capsys) -> None:
    matriz = np.zeros((10, 10), dtype=np.uint8)

    pixbuf = modulo_pixbuf.matriz_a_pixbuf(matriz)

    salida = capsys.readouterr()
    assert salida.out == "", f"matriz_a_pixbuf escribió en stdout: {salida.out!r}"
    assert pixbuf is not None
    assert (pixbuf.get_width(), pixbuf.get_height()) == (10, 10)


# --- T2: contrato de la conversión en su capa nueva (S1, S2) -------------


def _contenido(pixbuf) -> np.ndarray:
    """Píxeles del pixbuf como matriz (alto, ancho, 3), sin bytes de relleno."""
    ancho, alto = pixbuf.get_width(), pixbuf.get_height()
    rowstride = pixbuf.get_rowstride()
    crudo = np.frombuffer(pixbuf.get_pixels(), dtype=np.uint8)
    # El último relleno puede no estar presente: se recorta al último píxel.
    util = crudo[: rowstride * (alto - 1) + ancho * 3]
    return util.reshape(alto, rowstride)[:, : ancho * 3].reshape(alto, ancho, 3)


def test_matriz_a_pixbuf_en_color_cumple_el_contrato() -> None:
    """T2: la ubicación nueva fija dimensiones, canales y contenido (S2).

    La ubicación vieja ya no existe (T1), así que el contrato se fija aquí
    sobre una matriz conocida en lugar de comparar contra ella.
    """
    matriz = np.array(
        [
            [[10, 20, 30], [40, 50, 60], [70, 80, 90]],
            [[100, 110, 120], [130, 140, 150], [160, 170, 180]],
        ],
        dtype=np.uint8,
    )

    pixbuf = modulo_pixbuf.matriz_a_pixbuf(matriz)

    assert pixbuf is not None
    assert (pixbuf.get_width(), pixbuf.get_height()) == (3, 2)
    assert pixbuf.get_n_channels() == 3
    assert pixbuf.get_has_alpha() is False
    assert pixbuf.get_bits_per_sample() == 8
    esperado = cv.cvtColor(matriz, cv.COLOR_BGR2RGB)
    np.testing.assert_array_equal(_contenido(pixbuf), esperado)


def test_matriz_a_pixbuf_en_gris_convierte_a_rgb() -> None:
    """S2: una matriz de 2 dimensiones produce el mismo pixbuf RGB."""
    matriz = np.arange(6, dtype=np.uint8).reshape(2, 3)

    pixbuf = modulo_pixbuf.matriz_a_pixbuf(matriz)

    assert pixbuf is not None
    assert (pixbuf.get_width(), pixbuf.get_height()) == (3, 2)
    assert pixbuf.get_n_channels() == 3
    esperado = cv.cvtColor(matriz, cv.COLOR_GRAY2RGB)
    np.testing.assert_array_equal(_contenido(pixbuf), esperado)


def test_matriz_a_pixbuf_normaliza_una_matriz_flotante() -> None:
    """El camino no-uint8 sigue normalizando a 0-255 antes de convertir."""
    matriz = np.array([[0.0, 1.0], [0.0, 1.0]], dtype=np.float64)

    pixbuf = modulo_pixbuf.matriz_a_pixbuf(matriz)

    assert pixbuf is not None
    esperado = np.array(
        [[[0, 0, 0], [255, 255, 255]], [[0, 0, 0], [255, 255, 255]]],
        dtype=np.uint8,
    )
    np.testing.assert_array_equal(_contenido(pixbuf), esperado)


def test_matriz_a_pixbuf_matriz_no_contigua_no_corrompe() -> None:
    """S2: una matriz no contigua (vista con stride propio) no corrompe el pixbuf.

    El cálculo del rowstride usa `matriz_rgb.strides[0]`, que es correcto para
    cualquier disposición de memoria. Como `matriz_a_pixbuf` copia la entrada,
    el contenido resultante coincide con `cv.cvtColor` de la matriz vista.
    """
    base = np.arange(30, dtype=np.uint8).reshape(2, 5, 3)
    # Vista no contigua: solo las 3 primeras columnas de cada fila.
    # strides[0] de la vista = 15, mientras que shape[1]*shape[2] = 9.
    vista = base[:, :3, :]
    assert vista.strides[0] != vista.shape[1] * vista.shape[2]

    pixbuf = modulo_pixbuf.matriz_a_pixbuf(vista)

    assert pixbuf is not None
    assert (pixbuf.get_width(), pixbuf.get_height()) == (3, 2)
    assert pixbuf.get_n_channels() == 3
    assert pixbuf.get_has_alpha() is False
    assert pixbuf.get_bits_per_sample() == 8
    esperado = cv.cvtColor(vista, cv.COLOR_BGR2RGB)
    np.testing.assert_array_equal(_contenido(pixbuf), esperado)


def test_handle_image_no_depende_de_gtk() -> None:
    """S1: la utilidad no importa GTK ni reexporta la conversión (T1)."""
    fuente = Path(handleImage.__file__).read_text(encoding="utf-8")
    raices: set[str] = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.Import):
            raices.update(alias.name.split(".")[0] for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            raices.add(nodo.module.split(".")[0])

    assert "gi" not in raices, "handleImage importa GTK"
    assert "GdkPixbuf" not in fuente, "handleImage menciona GdkPixbuf"
    assert "GTK" not in fuente, "handleImage menciona GTK en código"
    assert not hasattr(handleImage, "matriz_a_pixbuf"), (
        "la conversión vive en views/pixbuf.py: no debe reexportarse desde utils"
    )


# --- R2: el registro informa lo procesado, no lo pedido -------------------


def test_recorte_registra_las_dimensiones_aplicadas(imagen_gris, caplog) -> None:
    # Widget 400x200 con imagen 200x400: escala 1.0 y offsets 0, así que el
    # rectángulo del widget coincide con píxeles de la matriz.
    contenedor = _Contenedor(400, 200, x1=10.0, y1=20.0, x2=110.0, y2=120.0)

    with caplog.at_level(logging.INFO):
        recorte = handleImage.recortar_imagen(_ventana(imagen_gris, 1, contenedor))

    assert recorte is not None
    assert recorte.matriz.shape == (100, 100), "el recorte no coincidió con el rectángulo"
    assert "100x100" in caplog.text, (
        f"el registro no informa las dimensiones procesadas: {caplog.text!r}"
    )


# --- R3: sin arrastre previo no hay AttributeError ------------------------


def test_recorte_sin_arrastre_devuelve_imagen_completa(imagen_gris) -> None:
    # El contenedor no tiene x1/y1/x2/y2: nunca hubo `on_drag_end`.
    contenedor = _Contenedor(400, 200)

    recorte = handleImage.recortar_imagen(_ventana(imagen_gris, 1, contenedor))

    assert recorte is not None
    assert recorte.matriz.shape == imagen_gris.shape
    assert recorte.origen == (0, 0), "sin arrastre el marco no es el origen"
    assert np.array_equal(recorte.matriz, imagen_gris)


# --- R5: la imagen completa siempre deja el marco en cero -----------------


def test_volver_a_imagen_completa_anula_el_marco_del_recorte(imagen_gris) -> None:
    """Un recorte previo no puede sobrevivir al volver a «Imagen Completa».

    `recortar_imagen` asignaba `xRecorte`/`yRecorte` sólo en el camino de
    recorte: los retornos de imagen completa los dejaban con el valor del
    recorte anterior, y `_desplazamiento_recorte` descontaba entonces un offset
    que ya no existía, guardando la medición desplazada (#127, T7).

    Desde #137 el marco viaja en el valor devuelto: no hay estado que olvidar.
    """
    contenedor = _Contenedor(400, 200, x1=10.0, y1=20.0, x2=110.0, y2=120.0)
    ventana = _ventana(imagen_gris, 1, contenedor)

    recorte = handleImage.recortar_imagen(ventana)
    assert recorte.matriz.shape == (100, 100), "el recorte no tomó el rectángulo"
    assert recorte.origen == (10, 20)

    # El operador vuelve a «Imagen Completa» sobre la misma ventana.
    ventana.modo_recorte = 0
    completa = handleImage.recortar_imagen(ventana)

    assert completa.matriz.shape == imagen_gris.shape
    assert completa.origen == (0, 0), (
        "el marco del recorte sobrevive al volver a la imagen completa"
    )


def test_recortar_imagen_no_escribe_el_marco_en_la_ventana(imagen_gris) -> None:
    """El marco es un dato del pipeline, no estado del widget (#137).

    `handleImage` es el puente de carga y recorte de la imagen: si escribe
    `xRecorte` en la ventana, la vista se vuelve depósito del dato y el
    controlador lo relee con `getattr`, donde «marco ausente» y «marco cero»
    son indistinguibles.
    """
    contenedor = _Contenedor(400, 200, x1=10.0, y1=20.0, x2=110.0, y2=120.0)
    ventana = _ventana(imagen_gris, 1, contenedor)

    handleImage.recortar_imagen(ventana)

    assert not hasattr(ventana, "xRecorte"), (
        "recortar_imagen escribió el marco en la ventana"
    )
    assert not hasattr(ventana, "yRecorte"), (
        "recortar_imagen escribió el marco en la ventana"
    )


def test_un_recuadro_descartado_tambien_anula_el_marco(imagen_gris) -> None:
    """El recuadro descartado por diminuto devuelve la completa: marco cero.

    Ese camino ya había escrito `xRecorte`/`yRecorte` antes de descartar el
    rectángulo, así que devolvía la imagen entera con el marco del recuadro.
    """
    contenedor = _Contenedor(400, 200, x1=10.0, y1=20.0, x2=12.0, y2=22.0)
    ventana = _ventana(imagen_gris, 1, contenedor)

    recorte = handleImage.recortar_imagen(ventana)

    assert recorte.matriz.shape == imagen_gris.shape
    assert recorte.origen == (0, 0), (
        "un recuadro descartado deja el marco del recuadro en la imagen completa"
    )


# --- R4: la coordenada Y sale del eje Y ----------------------------------


def test_on_drag_end_deriva_y_del_eje_y() -> None:
    # El método real solo toca atributos, así que un doble plano basta: no se
    # puede instanciar el widget sin pantalla ni con `object.__new__` (GObject).
    visualizador = SimpleNamespace(
        inicio_x=30.0,
        inicio_y=100.0,
        actual_x=40.0,  # menor que inicio_y: delata el cruce de ejes
        actual_y=120.0,
        arrastrando=True,
        capa_dibujo=_CapaDibujo(),
    )

    # R4 se ejerce sobre la copia que sobrevive (S2): `views/interactive_viewer`.
    VisualizadorInteractivo.on_drag_end(visualizador, None, 0.0, 0.0)

    assert (visualizador.x1, visualizador.y1) == (30.0, 100.0)
    assert (visualizador.x2, visualizador.y2) == (40.0, 120.0)


# --- R7/S4: la conversión widget→imagen vive en un solo lugar ---------------


def test_destransformar_contain_invierte_transformar_contain() -> None:
    """S4: round-trip imagen→widget→imagen exacto en varios tamaños."""
    for tam_imagen, tam_widget in (
        ((200, 100), (400, 200)),  # escala 2, sin banda
        ((200, 100), (400, 400)),  # banda vertical
        ((200, 100), (600, 100)),  # banda lateral
        ((333, 171), (517, 331)),  # escala no exacta
    ):
        for punto in ((0.0, 0.0), (200.0, 100.0), (17.0, 42.0)):
            widget = transformacion_visor.transformar_contain(
                punto, tam_imagen, tam_widget
            )
            assert transformacion_visor.destransformar_contain(
                widget, tam_imagen, tam_widget
            ) == pytest.approx(punto, abs=1e-6), (
                f"el round-trip falló para {punto} en {tam_imagen}/{tam_widget}"
            )


def test_destransformar_contain_respeta_el_letterbox() -> None:
    """S4: la banda del letterbox se descuenta antes de escalar."""
    # Imagen 100×50 en widget 100×100: escala 1 y 25 px de banda arriba.
    assert transformacion_visor.destransformar_contain(
        (10.0, 35.0), (100, 50), (100, 100)
    ) == pytest.approx((10.0, 10.0))
    assert transformacion_visor.destransformar_contain(
        (100.0, 75.0), (100, 50), (100, 100)
    ) == pytest.approx((100.0, 50.0))
    # Imagen 100×100 en widget 300×100: escala 1 y 100 px de banda lateral.
    assert transformacion_visor.destransformar_contain(
        (150.0, 50.0), (100, 100), (300, 100)
    ) == pytest.approx((50.0, 50.0))


def test_destransformar_contain_acota_fuera_de_la_imagen() -> None:
    """S4: un puntero fuera de la imagen no produce píxeles fuera de ella."""
    # Imagen 100×50 en widget 300×100: escala 2, banda lateral de 50 px.
    assert transformacion_visor.destransformar_contain(
        (-50.0, -50.0), (100, 50), (300, 100)
    ) == pytest.approx((0.0, 0.0))
    assert transformacion_visor.destransformar_contain(
        (999.0, 999.0), (100, 50), (300, 100)
    ) == pytest.approx((100.0, 50.0))
    # Dentro de la banda lateral: se acota al borde de la imagen pintada.
    assert transformacion_visor.destransformar_contain(
        (50.0, 50.0), (100, 50), (300, 100)
    ) == pytest.approx((0.0, 25.0))


def test_recortar_imagen_usa_la_inversa_de_transformacion_visor(
    monkeypatch, imagen_gris
) -> None:
    """S4: la fórmula widget→imagen sale de `utils/transformacion_visor`.

    `recortar_imagen` no debe mantener una copia de la inversa: la traducción
    es una sola función pura con tests propios, y este puente sólo la usa.
    """
    llamadas: list[tuple[tuple[float, float], tuple[int, int], tuple[int, int]]] = []
    original = handleImage.destransformar_contain

    def espia(
        punto: tuple[float, float],
        tam_imagen: tuple[int, int],
        tam_widget: tuple[int, int],
    ) -> tuple[float, float]:
        llamadas.append((punto, tam_imagen, tam_widget))
        return original(punto, tam_imagen, tam_widget)

    monkeypatch.setattr(handleImage, "destransformar_contain", espia)
    contenedor = _Contenedor(400, 200, x1=10.0, y1=20.0, x2=110.0, y2=120.0)

    recorte = handleImage.recortar_imagen(_ventana(imagen_gris, 1, contenedor))

    assert recorte is not None
    assert recorte.origen == (10, 20), "el recorte cambió de comportamiento"
    assert llamadas == [
        ((10.0, 20.0), (400, 200), (400, 200)),
        ((110.0, 120.0), (400, 200), (400, 200)),
    ], "recortar_imagen no delegó la traducción en la función pura"


# --- Recorte con la pestaña oculta: el visor recuerda su tamaño ------------


def test_recorte_usa_el_tamaño_recordado_del_visor(imagen_gris) -> None:
    """Con el visor dentro de una pestaña oculta, `get_width` es 0; el tamaño
    lo da `dimensiones_widget()` del visor (el último conocido), no el vivo."""
    contenedor = _Contenedor(0, 0, x1=10.0, y1=20.0, x2=110.0, y2=120.0)
    contenedor.dimensiones_widget = lambda: (400, 200)

    recorte = handleImage.recortar_imagen(_ventana(imagen_gris, 1, contenedor))

    assert recorte is not None, "el recorte no debe caer en imagen completa"
    assert recorte.matriz.shape == (100, 100)
    assert recorte.origen == (10, 20)
