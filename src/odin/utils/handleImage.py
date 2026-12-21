import cv2 as cv
import numpy as np

import logging
from typing import Any

from .recorte import Recorte
from .transformacion_visor import destransformar_contain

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

        # Dimensiones del widget en pantalla. Con el visor dentro de una
        # pestaña oculta del ViewStack la asignación en vivo es 0, así que el
        # visor expone `dimensiones_widget()`: el último tamaño conocido, el
        # mismo con el que tradujo el ROI a coordenadas de widget.
        if hasattr(self.image_container, "dimensiones_widget"):
            ancho_widget, alto_widget = self.image_container.dimensiones_widget()
        else:
            ancho_widget = self.image_container.get_width()
            alto_widget = self.image_container.get_height()

        if ancho_widget == 0 or alto_widget == 0:
            return _imagen_completa(self)

        # 2. Traducimos las coordenadas del widget a píxeles de la matriz con
        # la inversa pura de `transformar_contain` (S4): la fórmula vive una
        # sola vez, en `utils/transformacion_visor.py`, y esta acota el
        # resultado a los límites de la imagen.
        esquina_1 = destransformar_contain(
            (self.image_container.x1, self.image_container.y1),
            (ancho_imagen, alto_imagen),
            (ancho_widget, alto_widget),
        )
        esquina_2 = destransformar_contain(
            (self.image_container.x2, self.image_container.y2),
            (ancho_imagen, alto_imagen),
            (ancho_widget, alto_widget),
        )
        x1 = int(esquina_1[0])
        y1 = int(esquina_1[1])
        x2 = int(esquina_2[0])
        y2 = int(esquina_2[1])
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
