"""
Carga de imágenes y recorte: utilidades sin dependencias de GTK.
"""

from . import handleImage as handle
from .recorte import Recorte

__all__ = ['handle', 'Recorte']
