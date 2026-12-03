"""
Módulo de carga de imágenes (puente OpenCV ↔ GTK).
"""

from . import handleImage as handle
from .recorte import Recorte

__all__ = ['handle', 'Recorte']
