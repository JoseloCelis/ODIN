"""Valor del recorte: la matriz que se procesa y su origen en la imagen completa.

El marco del recorte es un dato del *pipeline* (dónde empieza la submatriz
dentro de la imagen cargada, requisito S14), no un atributo del widget. Vive acá
como valor inmutable para que nadie pueda dejar el marco viejo: si se devuelve
la imagen completa, el `origen` es `(0, 0)` y no hay estado que se olvide de
resetear (#137).
"""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, slots=True)
class Recorte:
    """Submatriz procesada y el `(x, y)` de su esquina en la imagen cargada.

    `origen=(0, 0)` significa imagen completa. `matriz` no se copia: se
    transporta la que entregó el puente de imágenes.
    """

    matriz: np.ndarray
    origen: tuple[int, int]

    @property
    def desplazamiento(self) -> np.ndarray:
        """Origen como vector float, listo para sumarse a coordenadas medidas."""
        return np.array(
            [float(self.origen[0]), float(self.origen[1])], dtype=float
        )
