"""Capa de geometría medida sobre la pestaña «bordes» (issue #215).

Pinta sobre el ráster de la pestaña «bordes» lo que la medición ya calcula:
orillas y centro del trazo, cota de ancho y círculos, en un `Gtk.DrawingArea`
separado (S2): el ráster es la evidencia y se regenera en cada corrida, así
que la geometría jamás se pinta dentro de él.

División del módulo:

  - Funciones puras (`transformar_contain`, `tramo_medido`, `extremos_cota`,
    `geometria_circulo`, `texto_cota`, `texto_procedencia`, `dibujar_medicion`):
    geometría y formato sin GTK, probables sin display. Sólo `dibujar_medicion`
    necesita un contexto cairo, que también existe sin display.
  - `CapaMedicion`: el widget de la ventana. Su función de dibujo delega en
    `dibujar_medicion`, de modo que la capa pinta exactamente lo que las
    funciones puras calculan (S7, S8, S9).

Coordenadas: píxeles de imagen completa, y hacia abajo. La ventana publica la
imagen (`definir_imagen`) y la medición (`actualizar`); con recorte de imagen
la medición viaja en el marco completo y `desplazamiento` la baja al marco del
ráster mostrado. La transformación imagen→widget es la de `ContentFit.CONTAIN`
de la pestaña: escala uniforme `min(w/img_w, h/img_h)` centrada, sin zoom ni
pan (S5).

Tokens de diseño transcritos de `design/system.md` (no hay token en runtime).
Identificadores, comentarios y textos en español.
"""

from __future__ import annotations

from typing import Any, NamedTuple, Sequence

import gi

gi.require_version('Gtk', '4.0')

import numpy as np
from gi.repository import Gtk

from odin.Ajustes import MedicionCirculo, MedicionTrazo
from odin.utils.transformacion_visor import transformar_contain

# design/system.md → color.accent #3584E4: orillas, circunferencia y valor.
COLOR_ACENTE = (0.207843, 0.517647, 0.894118)
# design/system.md → color.text-secondary #9A9A9A: línea de centro, marca del
# centro del círculo y texto de procedencia.
COLOR_SECUNDARIO = (0.603922, 0.603922, 0.603922)
# design/system.md → color.warning #F59E0B: segmento y ticks de la cota.
COLOR_COTA = (0.960784, 0.619608, 0.043137)
# design/system.md → border.thick = 2px: orillas y circunferencia.
GROSOR_GRUESO = 2.0
# design/system.md → border.thin = 1px: línea de centro y ticks.
GROSOR_FINA = 1.0
# design/system.md → type.small 12px: valor de la cota y del radio.
TAMANO_VALOR = 12.0
# design/system.md → type.caption 11px: texto de procedencia.
TAMANO_PROCEDENCIA = 11.0
# Longitud de los ticks de la cota, en px de imagen (board 08: 17 px).
LARGO_TICK = 17.0
# Holgura en px de imagen a cada lado del tramo medido al recortar las orillas.
MARGEN_TRAMO = 4.0
# Desplazamiento de los textos de la cota respecto de su extremo, en px widget.
DESVIACION_TEXTO = 6.0
SEPARACION_VALOR = 20.0
SEPARACION_PROCEDENCIA = 18.0

Punto = tuple[float, float]

# Procedencia del ancho (#214): la declara la propia medición.
_PROCEDENCIAS = {"perfil": "por perfil", "rectas": "por rectas"}


class TramoTrazo(NamedTuple):
    """Trazo medido recortado: tres segmentos, uno por recta de la medición.

    Attributes:
        orilla_a (tuple): Extremos del segmento sobre `linea_a`.
        orilla_b (tuple): Extremos del segmento sobre `linea_b`.
        centro (tuple): Extremos del segmento sobre `centro`.
    """
    orilla_a: tuple[Punto, Punto]
    orilla_b: tuple[Punto, Punto]
    centro: tuple[Punto, Punto]


# --- Funciones puras ---------------------------------------------------------
# `transformar_contain` (y su inversa `destransformar_contain`) vive en
# `utils/transformacion_visor`, módulo puro sin GTK; aquí se reexporta para no
# romper los imports existentes (S4).


def tramo_medido(
    medicion: MedicionTrazo,
    margen: float = MARGEN_TRAMO,
) -> TramoTrazo | None:
    """Recorta las orillas y el centro al tramo realmente medido (S1).

    Proyecta `puntos_a` y `puntos_b` sobre la dirección de la recta `centro`,
    toma el mínimo y el máximo con `margen` de holgura y devuelve los tres
    segmentos sobre sus respectivas rectas (`linea_a`, `linea_b`, `centro`).
    Nunca llega de borde a borde de la foto: sólo donde hubo puntos medidos.

    Returns:
        TramoTrazo | None: los tres segmentos, o `None` si la medición no
            tiene puntos o direcciones utilizables.
    """
    puntos = np.vstack(
        [np.asarray(medicion.puntos_a, dtype=float),
         np.asarray(medicion.puntos_b, dtype=float)]
    )
    if puntos.size == 0:
        return None

    origen = np.asarray(medicion.centro[:2], dtype=float)
    direccion = np.asarray(medicion.centro[2:4], dtype=float)
    norma = float(np.hypot(direccion[0], direccion[1]))
    if norma == 0.0 or not np.isfinite(norma):
        return None
    direccion = direccion / norma

    proyeccion = (puntos - origen) @ direccion
    t0 = float(proyeccion.min()) - margen
    t1 = float(proyeccion.max()) + margen
    medio = origen + 0.5 * (t0 + t1) * direccion
    semi = 0.5 * (t1 - t0)

    def _sobre_recta(recta: np.ndarray) -> Punto | None:
        """Segmento de media longitud `semi` centrado en el pie de `medio`."""
        base = np.asarray(recta[:2], dtype=float)
        eje = np.asarray(recta[2:4], dtype=float)
        norma_eje = float(np.hypot(eje[0], eje[1]))
        if norma_eje == 0.0 or not np.isfinite(norma_eje):
            return None
        eje = eje / norma_eje
        pie = base + float((medio - base) @ eje) * eje
        p0 = pie - semi * eje
        p1 = pie + semi * eje
        return ((float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1])))

    segmento_a = _sobre_recta(medicion.linea_a)
    segmento_b = _sobre_recta(medicion.linea_b)
    if segmento_a is None or segmento_b is None:
        return None

    p0 = medio - semi * direccion
    p1 = medio + semi * direccion
    return TramoTrazo(
        orilla_a=segmento_a,
        orilla_b=segmento_b,
        centro=((float(p0[0]), float(p0[1])), (float(p1[0]), float(p1[1]))),
    )


def extremos_cota(
    medicion: MedicionTrazo,
    tramo: TramoTrazo,
) -> tuple[Punto, Punto]:
    """Segmento perpendicular a las orillas, de longitud `ancho`, entre ellas.

    La cota nace en el tramo medio del trazo (S1): su punto medio es el
    centro del segmento `tramo.centro` y su dirección es la normal de ese
    segmento, perpendicular a las orillas. La longitud es exactamente
    `medicion.ancho`, no la separación medida a ojo (S7).
    """
    p0, p1 = tramo.centro
    medio = (0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]))
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    norma = float(np.hypot(dx, dy))
    if norma == 0.0 or not np.isfinite(norma):
        dx, dy, norma = 1.0, 0.0, 1.0  # tramo degenerado: normal por omisión
    ux, uy = dx / norma, dy / norma
    nx, ny = -uy, ux
    media = float(medicion.ancho) / 2.0
    e1 = (medio[0] - media * nx, medio[1] - media * ny)
    e2 = (medio[0] + media * nx, medio[1] + media * ny)
    return (e1, e2)


def geometria_circulo(medicion: MedicionCirculo) -> tuple[Punto, float]:
    """Centro y radio que el círculo dibujado debe pasar (S8).

    El valor dibujado es el medido: `radio_ajustado`, sin redondeos ni
    radios vecinos.
    """
    centro = (float(medicion.centro[0]), float(medicion.centro[1]))
    return centro, float(medicion.radio_ajustado)


def texto_cota(ancho: float) -> str:
    """Valor de la cota: el número medido con tres decimales (S7).

    `|texto − medicion.ancho| < 0,01 px` por construcción: sale del mismo
    float, sólo se formatea (board 08: «294.840 px»).
    """
    return f"{float(ancho):.3f} px"


def texto_procedencia(definicion: str) -> str:
    """Procedencia del ancho desde `medicion.definicion` (#214, S1)."""
    return _PROCEDENCIAS.get(str(definicion), str(definicion))


def texto_circulo(centro: Punto, radio: float) -> str:
    """Etiqueta del círculo: centro y radio medidos (S2, board 06).

    Mismo formato que el board: «320.418 , 240.105 | r 150.223 px», con los
    valores medidos sin redondeos previos.
    """
    return (
        f"{float(centro[0]):.3f} , {float(centro[1]):.3f} | "
        f"r {float(radio):.3f} px"
    )


def dibujar_medicion(
    cr: Any,
    medicion: MedicionCirculo | MedicionTrazo | Sequence[MedicionCirculo | MedicionTrazo] | None,
    tam_imagen: tuple[int, int],
    tam_widget: tuple[int, int],
    desplazamiento: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Dibuja una o varias mediciones sobre el contexto cairo de la capa (S1, S2, S3, S4).

    - `None` o lista vacía: no dibuja nada.
    - Un solo elemento (no lista): comportamiento identico al anterior.
    - Una secuencia de mediciones: pinta cada una (S3).
    `desplazamiento` baja la medición, medida en el marco de la imagen completa,
    al marco del ráster mostrado (recorte de imagen); con imagen completa es cero.
    Las dimensiones inválidas omiten el dibujo: sin la imagen publicada no hay
    transformación posible.
    """
    # Normalizar: convertir una medición única o None a una lista (o vacía)
    if medicion is None:
        return
    if isinstance(medicion, list):
        if len(medicion) == 0:
            return
        mediciones: Sequence[MedicionCirculo | MedicionTrazo] = medicion
    else:
        mediciones = [medicion]

    ancho_img, alto_img = tam_imagen
    ancho_widget, alto_widget = tam_widget
    if ancho_img <= 0 or alto_img <= 0:
        return
    if ancho_widget <= 0 or alto_widget <= 0:
        return

    dx, dy = float(desplazamiento[0]), float(desplazamiento[1])

    def a_widget(punto: Any) -> Punto:
        return transformar_contain(
            (float(punto[0]) - dx, float(punto[1]) - dy),
            tam_imagen,
            tam_widget,
        )

    for medicion_item in mediciones:
        if isinstance(medicion_item, MedicionTrazo):
            _dibujar_trazo(cr, medicion_item, a_widget)
        elif isinstance(medicion_item, MedicionCirculo):
            _dibujar_circulo(cr, medicion_item, a_widget)


# --- Dibujo ------------------------------------------------------------------


def _dibujar_trazo(cr: Any, medicion: MedicionTrazo, a_widget) -> None:
    """Orillas, línea de centro y cota del trazo medido (S1, S7)."""
    tramo = tramo_medido(medicion)
    if tramo is None:
        return

    # Orillas recortadas al tramo medido (accent, border.thick).
    cr.set_source_rgba(*COLOR_ACENTE)
    cr.set_line_width(GROSOR_GRUESO)
    for segmento in (tramo.orilla_a, tramo.orilla_b):
        p0, p1 = (a_widget(punto) for punto in segmento)
        cr.move_to(*p0)
        cr.line_to(*p1)
        cr.stroke()

    # Línea de centro (text-secondary, border.thin).
    cr.set_source_rgba(*COLOR_SECUNDARIO)
    cr.set_line_width(GROSOR_FINA)
    p0, p1 = (a_widget(punto) for punto in tramo.centro)
    cr.move_to(*p0)
    cr.line_to(*p1)
    cr.stroke()

    # Cota: perpendicular a las orillas, de longitud `ancho`, en el tramo
    # medio (warning, 1 px), con un tick a cada extremo.
    e1, e2 = extremos_cota(medicion, tramo)
    w1, w2 = a_widget(e1), a_widget(e2)
    cr.set_source_rgba(*COLOR_COTA)
    cr.set_line_width(GROSOR_FINA)
    cr.move_to(*w1)
    cr.line_to(*w2)
    cr.stroke()

    base_c, fin_c = tramo.centro
    dx, dy = fin_c[0] - base_c[0], fin_c[1] - base_c[1]
    norma = float(np.hypot(dx, dy))
    if norma > 0.0:
        semi_tick = LARGO_TICK / 2.0
        ux, uy = dx / norma, dy / norma
        for extremo in (e1, e2):
            t0 = (
                extremo[0] - semi_tick * ux,
                extremo[1] - semi_tick * uy,
            )
            t1 = (
                extremo[0] + semi_tick * ux,
                extremo[1] + semi_tick * uy,
            )
            wt0, wt1 = a_widget(t0), a_widget(t1)
            cr.move_to(*wt0)
            cr.line_to(*wt1)
            cr.stroke()

    # Etiquetas junto al extremo e1 de la cota: valor (type.small, accent) y
    # procedencia (type.caption, text-secondary). Los desplazamientos van
    # hacia el interior de la franja (normal de la cota) y a lo largo del
    # trazo, para no caer encima del segmento de la cota.
    n_w = _direccion_widget(w1, w2)
    d_w = _direccion_widget(p0, p1)
    base_etiqueta = (
        w1[0] + DESVIACION_TEXTO * n_w[0],
        w1[1] + DESVIACION_TEXTO * n_w[1],
    )

    cr.set_font_size(TAMANO_VALOR)
    cr.set_source_rgba(*COLOR_ACENTE)
    cr.move_to(
        base_etiqueta[0] - SEPARACION_VALOR * d_w[0],
        base_etiqueta[1] - SEPARACION_VALOR * d_w[1],
    )
    cr.show_text(texto_cota(medicion.ancho))

    cr.set_font_size(TAMANO_PROCEDENCIA)
    cr.set_source_rgba(*COLOR_SECUNDARIO)
    cr.move_to(
        base_etiqueta[0] + SEPARACION_PROCEDENCIA * d_w[0],
        base_etiqueta[1] + SEPARACION_PROCEDENCIA * d_w[1],
    )
    cr.show_text(texto_procedencia(medicion.definicion))


def _direccion_widget(p0: Punto, p1: Punto) -> Punto:
    """Vector unitario de un segmento en coordenadas de widget (0 si es nulo)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    norma = float(np.hypot(dx, dy))
    if norma == 0.0:
        return (0.0, 0.0)
    return (dx / norma, dy / norma)


def _dibujar_circulo(cr: Any, medicion: MedicionCirculo, a_widget) -> None:
    """Centro, circunferencia y valor del círculo medido (S1, S8)."""
    centro, radio = geometria_circulo(medicion)
    c_w = a_widget(centro)
    borde_w = a_widget((centro[0] + radio, centro[1]))
    radio_w = float(np.hypot(borde_w[0] - c_w[0], borde_w[1] - c_w[1]))
    if radio_w <= 0.0:
        return

    cr.set_source_rgba(*COLOR_ACENTE)
    cr.set_line_width(GROSOR_GRUESO)
    cr.arc(c_w[0], c_w[1], radio_w, 0.0, 2.0 * np.pi)
    cr.stroke()

    # Marca del centro (text-secondary, border.thin).
    cr.set_source_rgba(*COLOR_SECUNDARIO)
    cr.set_line_width(GROSOR_FINA)
    cr.move_to(c_w[0] - 5.0, c_w[1])
    cr.line_to(c_w[0] + 5.0, c_w[1])
    cr.stroke()
    cr.move_to(c_w[0], c_w[1] - 5.0)
    cr.line_to(c_w[0], c_w[1] + 5.0)
    cr.stroke()

    # Etiqueta medida (centro y radio) sobre la circunferencia (type.small,
    # accent).
    texto = texto_circulo(centro, radio)
    cr.set_font_size(TAMANO_VALOR)
    cr.set_source_rgba(*COLOR_ACENTE)
    metricas = cr.text_extents(texto)
    cr.move_to(
        c_w[0] - (metricas.width / 2.0 + metricas.x_bearing),
        c_w[1] - radio_w - 6.0,
    )
    cr.show_text(texto)


# --- Widget ------------------------------------------------------------------


class CapaMedicion(Gtk.DrawingArea):
    """Capa de dibujo de la pestaña «bordes» (S2, S3, S4, S6).

    Se monta como overlay del `Gtk.Picture` de la pestaña y nunca pinta dentro
    del ráster. La ventana publica la imagen (`definir_imagen`) y la medición
    (`actualizar`) siempre en el hilo principal; sin medición la capa no pinta
    nada (S4).
    """

    def __init__(self) -> None:
        super().__init__()
        self.set_hexpand(True)
        self.set_vexpand(True)
        self._medicion: MedicionCirculo | MedicionTrazo | Sequence[MedicionCirculo | MedicionTrazo] | None = None
        self._tam_imagen: tuple[int, int] = (0, 0)
        self._desplazamiento: tuple[float, float] = (0.0, 0.0)
        self.set_draw_func(self.al_dibujar)

    @property
    def medicion(self) -> MedicionCirculo | MedicionTrazo | Sequence[MedicionCirculo | MedicionTrazo] | None:
        """Medición publicada en la capa; `None` si no hay nada que dibujar."""
        return self._medicion

    @property
    def tam_imagen(self) -> tuple[int, int]:
        """Dimensiones de la imagen publicada, en px de imagen."""
        return self._tam_imagen

    def definir_imagen(self, ancho: int, alto: int) -> None:
        """Fija las dimensiones del ráster que la capa cubre (S5/S6)."""
        self._tam_imagen = (int(ancho), int(alto))
        self.queue_draw()

    def actualizar(
        self,
        medicion: MedicionCirculo | MedicionTrazo | Sequence[MedicionCirculo | MedicionTrazo] | None,
        desplazamiento: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Publica (o retira con `None`) la medición y repinta (S3, S4)."""
        self._medicion = medicion
        self._desplazamiento = (
            float(desplazamiento[0]),
            float(desplazamiento[1]),
        )
        self.queue_draw()

    def limpiar(self) -> None:
        """Retira la geometría publicada (S4, S6)."""
        self.actualizar(None)

    def al_dibujar(
        self,
        area: Gtk.DrawingArea,
        cr: Any,
        ancho: int,
        alto: int,
        user_data: Any = None,
    ) -> None:
        """Función de dibujo de la capa: delega en `dibujar_medicion`."""
        dibujar_medicion(
            cr,
            self._medicion,
            self._tam_imagen,
            (int(ancho), int(alto)),
            self._desplazamiento,
        )
