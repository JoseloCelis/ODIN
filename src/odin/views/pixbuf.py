"""Conversión de matrices NumPy a `GdkPixbuf`: presentación de ODIN.

Vive en `views/` porque lo que devuelve es un buffer de presentación (GDK),
no un dato del pipeline: `utils/handleImage.py` no depende de GTK (S1, T1).
"""

import logging

import cv2 as cv
import gi
import numpy as np

gi.require_version('GdkPixbuf', '2.0')
from gi.repository import GdkPixbuf

registro = logging.getLogger(__name__)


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
