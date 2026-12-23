"""Capa de modelos del dominio Ajustes.

Lógica matemática pura en NumPy/SciPy. Sin imports de gi, Gtk, Gdk, Adw ni cairo.
"""

from .find_circle import (
    find_circle,
    segmento_mas_largo,
    cobertura_angular,
    validar_anillo,
    tolerancia_anillo,
    TOLERANCIA_MAX_PX,
    FRACCION_TOLERANCIA_RADIO,
    UMBRAL_COBERTURA,
    HUECO_MAX_DEG,
    MINIMO_PUNTOS,
)
from .linea_robusta import (
    dist_p_recta,
    euc_space,
    linea_mc,
    linea_robusta,
    linea1,
)
from .trazo_linea import (
    MedicionTrazo,
    medir_trazo,
    separar_orillas,
    refinar_bordes_subpixel,
)
from .circulo_simple import (
    Circulo_simple,
    UMBRAL_CONDICION_NORMALIZADA,
)
from .circulo_robusto import (
    circulo_mc,
    circulo_robusto,
)
from .ajuste_circulo import (
    METODO_LSC,
    METODO_ROBUSTO,
    METODOS_AJUSTE,
    ResultadoAjusteCirculo,
    ajustar_circulo,
    comparar_ajustes,
)
from .medicion_circulo import (
    MedicionCirculo,
)

__all__ = [
    "find_circle",
    "segmento_mas_largo",
    "cobertura_angular",
    "validar_anillo",
    "tolerancia_anillo",
    "TOLERANCIA_MAX_PX",
    "FRACCION_TOLERANCIA_RADIO",
    "UMBRAL_COBERTURA",
    "HUECO_MAX_DEG",
    "MINIMO_PUNTOS",
    "Circulo_simple",
    "UMBRAL_CONDICION_NORMALIZADA",
    "circulo_mc",
    "circulo_robusto",
    "METODO_LSC",
    "METODO_ROBUSTO",
    "METODOS_AJUSTE",
    "ResultadoAjusteCirculo",
    "ajustar_circulo",
    "comparar_ajustes",
    "MedicionCirculo",
    "dist_p_recta",
    "euc_space",
    "linea_mc",
    "linea_robusta",
    "linea1",
    "refinar_bordes_subpixel",
]
