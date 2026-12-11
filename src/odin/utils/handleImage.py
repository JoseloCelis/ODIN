import cv2 as cv
import numpy as np
from gi.repository import GdkPixbuf

import logging
from typing import Any

from .recorte import Recorte

registro = logging.getLogger(__name__)


def load_GrayImage(self: Any, path: str) -> tuple[bool, str, np.ndarray | None]:
    # --- Carga para Procesamiento ---
    current_image = cv.imread(path)
    if current_image is None or len(current_image) < 2:
        return True, "No se pudo cargar la imagen", None
    else:
        registro.info("La imagen se cargó correctamente")
    
    # obtener full shape 
    full_shape = current_image.shape
    registro.debug("Full shape imagen original: %s", full_shape)
            
    try:
        if len(current_image.shape) == 3:
            grayImage = cv.cvtColor(current_image, cv.COLOR_BGR2GRAY)   
        else:
            grayImage = current_image
        
        # Obtenemos dimensiones
        full_shape = grayImage.shape
        registro.debug("Full shape imagen gris: %s", full_shape)

        return False, "Imagen seleccionada cargada correctamente.", grayImage
    
    except Exception as e:
        return True, f"<small>Detalle técnico: {str(e)}</small>", None
       


def matriz_a_pixbuf(matriz_numpy: np.ndarray) -> GdkPixbuf.Pixbuf | None:
    """Convierte una matriz de OpenCV/NumPy (BGR o grises) en un `GdkPixbuf`.

    Corre en el hilo de fondo del pipeline, así que solo produce un objeto de
    datos. Un `GdkPixbuf` es un buffer de CPU refcontado y crearlo fuera del
    hilo principal es seguro; `Gdk.Texture` y `set_paintable` no lo son y se
    aplican después, en la vista, dentro de `GLib.idle_add` (AGENTS.md §6.3).
    """

    img = matriz_numpy.copy()
    
    registro.debug("Tipo: %s | Dimensiones: %s", img.dtype, img.shape)

    if img.dtype != np.uint8:
        normalized = np.zeros((img.shape[0], img.shape[1]), dtype=np.uint8)
        cv.normalize(img, normalized, 0, 255, cv.NORM_MINMAX, cv.CV_8UC1, None)
        img=normalized

    if len(img.shape) == 2:
        matriz_rgb = cv.cvtColor(img, cv.COLOR_GRAY2RGB)
    else:
        matriz_rgb = cv.cvtColor(img, cv.COLOR_BGR2RGB)
        
    datosBytes = matriz_rgb.tobytes()
    
    # Creamos el Pixbuf a partir de los bytes puros de memoria
    pixbuff = GdkPixbuf.Pixbuf.new_from_data(
        data=datosBytes,
        colorspace=GdkPixbuf.Colorspace.RGB,
        has_alpha=False,
        bits_per_sample=8,
        width=matriz_rgb.shape[1],  # type: ignore[union-attr],
        height=matriz_rgb.shape[0],  # type: ignore[union-attr],
        rowstride= matriz_rgb.shape[1]* matriz_rgb.shape[2]
    )
    return pixbuff

def _imagen_completa(self: Any) -> Recorte:
    """Devuelve la imagen completa con el marco en el origen.

    Es la única definición del marco del recorte: si se devuelve la imagen
    entera, el `origen` es `(0, 0)` y no hay estado que se olvide de resetear,
    porque el controlador descuenta el origen de la medición y el archivo
    exportado mentiría si sobreviviera un recorte anterior (#127, T7; #137).
    """
    return Recorte(matriz=self.image_loaded.copy(), origen=(0, 0))


def recortar_imagen(self: Any) -> Recorte | None:
        """Devuelve la submatriz a procesar junto con su marco.

        El marco viaja en el valor devuelto y **no** se escribe en la ventana:
        es un dato del pipeline (S14), no estado del widget (#137).
        """
        #Calcula el área de recorte real sobre la matriz NumPy original."""
        if self.image_loaded is None:
            return None

        # Contrato de índice 0/1 (S3): 0 es «Imagen Completa» y no se recorta.
        # El valor 1 («Rectángulo») entra al camino de arrastre, pero sin arrastre
        # registrado también devuelve la imagen completa (ver más abajo): es el
        # mismo fallback de siempre, no un recorte vacío.
        if self.modo_recorte == 0:
            return _imagen_completa(self)

        # Las coordenadas del arrastre las crea `on_drag_end`. Sin un arrastre
        # previo no existen y leerlas reventaba con `AttributeError`.
        if not all(
            hasattr(self.image_container, nombre)
            for nombre in ("x1", "y1", "x2", "y2")
        ):
            registro.debug(
                "Recorte: sin arrastre registrado; se procesa la imagen completa"
            )
            return _imagen_completa(self)

        # Dimensiones de la matriz original
        alto_imagen, ancho_imagen = self.image_loaded.shape[:2]

        # Dimensiones del widget en pantalla
        ancho_widget = self.image_container.get_width()
        alto_widget = self.image_container.get_height()

        if ancho_widget == 0 or alto_widget == 0:
            return _imagen_completa(self)

        # Al usar Gtk.ContentFit.CONTAIN, la imagen se escala manteniendo el aspecto.
        # Calculamos el factor de escala que aplicó GTK:
        escala = min(ancho_widget / ancho_imagen, alto_widget / alto_imagen)

        # Calculamos el tamaño real de la imagen pintada en pantalla
        ancho_pintado = ancho_imagen * escala
        alto_pintado = alto_imagen * escala

        # Esquinas donde inicia la imagen dentro del widget (centrado)
        offset_x = (ancho_widget - ancho_pintado) / 2
        offset_y = (alto_widget - alto_pintado) / 2

        # 2. Traducimos las coordenadas del mouse a píxeles de la matriz
        x1 = int((self.image_container.x1 - offset_x) / escala)
        y1 = int((self.image_container.y1 - offset_y) / escala)
        x2 = int((self.image_container.x2 - offset_x) / escala)
        y2 = int((self.image_container.y2 - offset_y) / escala)
        

        # Aseguramos límites para no salirnos de la matriz (Clamping)
        x1 = max(0, min(x1, ancho_imagen))
        y1 = max(0, min(y1, alto_imagen))
        x2 = max(0, min(x2, ancho_imagen))
        y2 = max(0, min(y2, alto_imagen))

        # Si el recuadro es ridículamente pequeño (un clic fantasma), procesa completa
        if abs(x2 - x1) < 5 or abs(y2 - y1) < 5:
            return _imagen_completa(self)

        # ¡Slicing puro de NumPy! Extraemos la submatriz
        submatriz = self.image_loaded[y1:y2, x1:x2]
        alto_recorte, ancho_recorte = submatriz.shape[:2]
        registro.info(
            "Recorte aplicado: %dx%d px en (X:%d, Y:%d)",
            ancho_recorte,
            alto_recorte,
            x1,
            y1,
        )
        return Recorte(matriz=submatriz, origen=(x1, y1))
