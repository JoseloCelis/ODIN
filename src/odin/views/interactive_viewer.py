"""Visualizador interactivo de ODIN.

Imagen en `Gtk.Picture` con `ContentFit.CONTAIN` y, encima, el ROI de recorte
pintado en un `Gtk.DrawingArea` (S1): el rectángulo `color.warning #F59E0B` a
2 px (`border.thick`) permanece visible después de soltar el ratón y se edita
con el mouse — arrastrar desde adentro lo mueve, desde una asa de esquina lo
redimensiona y desde afuera crea uno nuevo.

El ROI se guarda en coordenadas de imagen, no de widget: así apunta a la misma
región de píxeles aunque el visor cambie de tamaño. Las propiedades `x1..y2`
lo exponen en coordenadas de widget del tamaño actual, que es lo que
`handleImage.recortar_imagen` lee (S4); al cargar otra imagen se limpia (S3).
Todo corre en el hilo principal, que es donde GTK entrega los gestos.

Identificadores, comentarios y textos en español.
"""

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Gdk', '4.0')
from gi.repository import Gtk, Gdk, GdkPixbuf, cairo

import logging
import time
from typing import Any, Callable

from odin.utils.transformacion_visor import (
    destransformar_contain,
    transformar_contain,
)

registro = logging.getLogger(__name__)

# design/system.md → color.warning #F59E0B: el ROI de recorte (board 06).
COLOR_ROI = (0.960784, 0.619608, 0.043137)
# Relleno translúcido del interior, para ver la imagen que se recorta.
ALFA_RELLENO = 0.15
# design/system.md → border.thick = 2px: el grosor del rectángulo.
GROSOR_ROI = 2.0
# Lado de las asas de esquina, en px de widget.
TAMANO_ASA = 8.0
# Tolerancia de captura del asa al empezar el arrastre, en px de widget.
MARGEN_ASA = 6.0
# Mismo mínimo de `handleImage.recortar_imagen`: recuadros menores se descartan.
MINIMO_RECORTE = 5.0

# Modos de arrastre, según dónde se apoya el ratón al comenzar (S1).
CREAR = "crear"
MOVER = "mover"
REDIMENSIONAR = "redimensionar"

# Rectángulo (x1, y1, x2, y2); el orden de los índices es también el de las
# propiedades públicas `x1..y2`.
Rectangulo = tuple[float, float, float, float]


class VisualizadorInteractivo(Gtk.Overlay):
    """Área de dibujo con recorte Cairo editable (S1)."""

    def __init__(self) -> None:
        super().__init__()

        # Variables de control para el recorte (coordenadas de widget).
        self.inicio_x = 0.0
        self.inicio_y = 0.0
        self.actual_x = 0.0
        self.actual_y = 0.0
        self.arrastrando = False

        # ROI guardado en coordenadas de imagen: es la única copia que
        # persiste y por eso sobrevive a un cambio de tamaño del widget.
        self._tam_imagen: tuple[int, int] = (0, 0)
        self._tam_widget: tuple[int, int] = (0, 0)
        self._roi_imagen: Rectangulo | None = None
        # Candidato mientras se arrastra; `None` = sin arrastre en curso.
        self._roi_arrastre: Rectangulo | None = None
        self._modo_arrastre: str | None = None
        self._base_arrastre: Rectangulo | None = None
        self._esquina_asa: int | None = None

        # S6: modo de recorte. El ROI se pinta y se edita sólo cuando
        # el selector elige «Rectángulo»; la región guardada se conserva.
        self._recorte_activo: bool = True
        # Callback que la ventana asigna para el auto-switch (S6): crear
        # un ROI nuevo por arrastre hace activo el radio «Rectángulo».
        self.al_crear_roi: Callable[[], None] | None = None

        # El widget de la imagen de fondo
        self.picture = Gtk.Picture.new()
        self.picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        self.set_child(self.picture)

        # Capa transparente para dibujar el rectángulo
        self.capa_dibujo = Gtk.DrawingArea()
        self.capa_dibujo.set_draw_func(self.draw_callback)
        self.add_overlay(self.capa_dibujo)

        # Capturar gestos del ratón (clic y arrastre)
        self.controlador_arrastre = Gtk.GestureDrag.new()
        self.controlador_arrastre.set_button(1)
        self.controlador_arrastre.connect("drag-begin", self.on_drag_begin)
        self.controlador_arrastre.connect("drag-update", self.on_drag_update)
        self.controlador_arrastre.connect("drag-end", self.on_drag_end)
        self.capa_dibujo.add_controller(self.controlador_arrastre)

        # Etiqueta de coordenadas del ratón (S7): overlay del Gtk.Overlay,
        # oculta por defecto.
        self.etiqueta_coordenadas = Gtk.Label()
        # Posición y estilo del board 06 (`design/odin-desktop-dashboard/
        # 06-interactive-viewer.html`): texto plano #9A9A9A de 11 px, sin caja,
        # centrado arriba del visor a 84 px del borde superior (84/640 del
        # lienzo de diseño).
        self.etiqueta_coordenadas.set_halign(Gtk.Align.CENTER)
        self.etiqueta_coordenadas.set_valign(Gtk.Align.START)
        self.etiqueta_coordenadas.set_margin_top(84)
        self.etiqueta_coordenadas.set_visible(False)
        proveedor_css = Gtk.CssProvider()
        proveedor_css.load_from_data(b'''
            label {
                color: #9A9A9A;
                font-size: 11px;
            }
        ''')
        self.etiqueta_coordenadas.get_style_context().add_provider(
            proveedor_css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.add_overlay(self.etiqueta_coordenadas)

        # Coordenadas del ratón (S7): el controlador de motion corre sobre
        # el propio overlay (el visualizador).
        self._ultimo_log_coordenadas = 0.0
        self.controlador_movimiento = Gtk.EventControllerMotion()
        self.controlador_movimiento.connect("motion", self._al_mover_raton)
        self.controlador_movimiento.connect("leave", self._al_salir_raton)
        self.add_controller(self.controlador_movimiento)

    # --- Coordenadas del ratón (S7) -------------------------------------------

    def _al_mover_raton(
        self, controlador: Gtk.EventControllerMotion | None, x: float, y: float
    ) -> None:
        """Mueve la etiqueta con las coordenadas de píxel de imagen.

        Las señales de motion ya corren en el hilo principal. Sin escala
        (sin imagen cargada) la etiqueta se oculta.
        """
        if not self._hay_escala():
            self.etiqueta_coordenadas.set_visible(False)
            return
        px, py = self._a_imagen((x, y))
        # Diagnóstico (throttle 0,5 s): probar que el motion llega al controlador
        # y con qué escala se traduce; a nivel debug no ensucia el log normal.
        ahora = time.monotonic()
        if ahora - self._ultimo_log_coordenadas > 0.5:
            self._ultimo_log_coordenadas = ahora
            registro.debug(
                "Coordenadas: imagen (%.0f, %.0f) — widget (%.0f, %.0f)",
                px, py, x, y,
            )
        self.etiqueta_coordenadas.set_text(f"X {px:.0f}  Y {py:.0f}")
        self.etiqueta_coordenadas.set_visible(True)

    def _al_salir_raton(
        self, controlador: Gtk.EventControllerMotion | None
    ) -> None:
        """Oculta la etiqueta al salir del overlay (S7)."""
        self.etiqueta_coordenadas.set_visible(False)

    # --- Rectángulo en coordenadas de widget (contrato de `recortar_imagen`) ---

    @property
    def x1(self) -> float:
        """Borde superior izquierdo en X, en coordenadas de widget (S4)."""
        return self._borde_widget(0)

    @x1.setter
    def x1(self, valor: float) -> None:
        self._asignar_borde(0, valor)

    @property
    def y1(self) -> float:
        """Borde superior izquierdo en Y, en coordenadas de widget (S4)."""
        return self._borde_widget(1)

    @y1.setter
    def y1(self, valor: float) -> None:
        self._asignar_borde(1, valor)

    @property
    def x2(self) -> float:
        """Borde inferior derecho en X, en coordenadas de widget (S4)."""
        return self._borde_widget(2)

    @x2.setter
    def x2(self, valor: float) -> None:
        self._asignar_borde(2, valor)

    @property
    def y2(self) -> float:
        """Borde inferior derecho en Y, en coordenadas de widget (S4)."""
        return self._borde_widget(3)

    @y2.setter
    def y2(self, valor: float) -> None:
        self._asignar_borde(3, valor)

    def _borde_widget(self, indice: int) -> float:
        """Borde `indice` del ROI en coordenadas de widget del tamaño actual.

        Sin ROI no hay nada que recortar: los cuatro bordes valen cero y
        `recortar_imagen` descarta ese recuadro diminuto, devolviendo la
        imagen completa. Sin escala (widget o imagen sin tamaño) el valor se
        lee tal cual se guardó.
        """
        if self._roi_imagen is None:
            return 0.0
        rect = self._roi_imagen
        if not self._hay_escala():
            return rect[indice]
        if indice in (0, 1):  # esquina superior izquierda
            punto = transformar_contain(
                (rect[0], rect[1]), self._tam_imagen, self._dimensiones_widget()
            )
            return punto[0] if indice == 0 else punto[1]
        punto = transformar_contain(
            (rect[2], rect[3]), self._tam_imagen, self._dimensiones_widget()
        )
        return punto[0] if indice == 2 else punto[1]

    def _asignar_borde(self, indice: int, valor: float) -> None:
        """Escribe un borde en coordenadas de widget (compatibilidad, S4).

        El valor se traduce a imagen con la inversa de `transformar_contain`
        y se guarda en el ROI; sin escala se guarda tal cual, que es también
        lo que se lee. El acotado y el mínimo de 5 px los fija el arrastre.
        """
        borde = [self._borde_widget(i) for i in range(4)]
        borde[indice] = float(valor)
        if self._hay_escala():
            tam_imagen, tam_widget = self._tam_imagen, self._dimensiones_widget()
            esquina_1 = destransformar_contain(
                (borde[0], borde[1]), tam_imagen, tam_widget
            )
            esquina_2 = destransformar_contain(
                (borde[2], borde[3]), tam_imagen, tam_widget
            )
            self._roi_imagen = (
                esquina_1[0],
                esquina_1[1],
                esquina_2[0],
                esquina_2[1],
            )
        else:
            self._roi_imagen = (borde[0], borde[1], borde[2], borde[3])
        self.capa_dibujo.queue_draw()

    # --- Dimensiones y traducción ---------------------------------------------

    def _dimensiones_widget(self) -> tuple[int, int]:
        """Tamaño del widget: el asignado en vivo, o el último repintado.

        En la app el overlay está asignado y `get_width` devuelve el mismo
        tamaño que lee `handleImage.recortar_imagen`; sin asignar (pruebas
        que invocan la función de dibujo a mano) manda el último repintado.
        """
        ancho = self.get_width()
        alto = self.get_height()
        if ancho > 0 and alto > 0:
            return (ancho, alto)
        return self._tam_widget

    def dimensiones_widget(self) -> tuple[int, int]:
        """Tamaño del widget para consumidores externos (`handleImage`).

        Con el visor dentro de una pestaña oculta del ViewStack la asignación
        en vivo es 0; este método expone el último tamaño conocido, el mismo
        con el que el visor tradujo el ROI a coordenadas de widget.
        """
        return self._dimensiones_widget()

    def _hay_escala(self) -> bool:
        """¿Hay imagen cargada y widget con tamaño para traducir coordenadas?"""
        ancho, alto = self._dimensiones_widget()
        return (
            ancho > 0
            and alto > 0
            and self._tam_imagen[0] > 0
            and self._tam_imagen[1] > 0
        )

    def _a_widget(self, rect: Rectangulo) -> Rectangulo:
        """Rectángulo de imagen → coordenadas de widget (directa, S4)."""
        if not self._hay_escala():
            return rect
        tam_imagen, tam_widget = self._tam_imagen, self._dimensiones_widget()
        esquina_1 = transformar_contain(
            (rect[0], rect[1]), tam_imagen, tam_widget
        )
        esquina_2 = transformar_contain(
            (rect[2], rect[3]), tam_imagen, tam_widget
        )
        return (esquina_1[0], esquina_1[1], esquina_2[0], esquina_2[1])

    def _a_imagen(self, punto: tuple[float, float]) -> tuple[float, float]:
        """Punto de widget → píxeles de imagen, acotado a la imagen (S4)."""
        if not self._hay_escala():
            return (float(punto[0]), float(punto[1]))
        return destransformar_contain(
            punto, self._tam_imagen, self._dimensiones_widget()
        )

    # --- Carga de imagen -------------------------------------------------------

    def cargar_imagen(self, pixbuf: GdkPixbuf.Pixbuf) -> None:
        """Asigna un nuevo Pixbuf al visualizador de forma nativa.

        Una imagen nueva no hereda el ROI de la anterior (S3): el recorte
        viejo apuntaba a píxeles que ya no están en pantalla.
        """
        textura = Gdk.Texture.new_for_pixbuf(pixbuf)
        self.picture.set_paintable(textura)
        self._tam_imagen = (pixbuf.get_width(), pixbuf.get_height())
        self.limpiar_roi()

    def limpiar_roi(self) -> None:
        """Retira el ROI dibujado y repinta (S3)."""
        self._roi_imagen = None
        self._roi_arrastre = None
        self._modo_arrastre = None
        self._base_arrastre = None
        self._esquina_asa = None
        self.capa_dibujo.queue_draw()

    # --- Arrastre (hilo principal) ---------------------------------------------

    def on_drag_begin(self, gesto: Gtk.GestureDrag, x: float, y: float) -> None:
        """Se activa justo en el momento del primer clic.

        Elige el modo según dónde se apoyó el ratón: asa de esquina →
        redimensionar; dentro del rectángulo → mover; afuera (o sin ROI) →
        crear uno nuevo (S1).
        """
        self.inicio_x = x
        self.inicio_y = y
        self.actual_x = x
        self.actual_y = y
        self.arrastrando = True
        self._iniciar_modo_arrastre(x, y)

    def _iniciar_modo_arrastre(self, x: float, y: float) -> None:
        """Resuelve el modo y la base del arrastre; sin escala, camino viejo."""
        self._modo_arrastre = None
        self._roi_arrastre = None
        self._base_arrastre = None
        self._esquina_asa = None
        if not hasattr(self, "_roi_imagen") or not self._hay_escala():
            return
        rect = self._roi_imagen
        if rect is None:
            self._modo_arrastre = CREAR
            return
        base = self._normalizar(rect)
        widget = self._a_widget(base)
        esquina = self._esquina_cercana(widget, x, y)
        if esquina is not None:
            self._modo_arrastre = REDIMENSIONAR
            self._esquina_asa = esquina
        elif widget[0] <= x <= widget[2] and widget[1] <= y <= widget[3]:
            self._modo_arrastre = MOVER
        else:
            self._modo_arrastre = CREAR
        self._base_arrastre = base

    @staticmethod
    def _esquina_cercana(widget: Rectangulo, x: float, y: float) -> int | None:
        """Índice de la esquina del rectángulo dentro del alcance de una asa.

        Esquinas en orden: 0 superior izquierda, 1 superior derecha,
        2 inferior izquierda, 3 inferior derecha.
        """
        esquinas = (
            (widget[0], widget[1]),
            (widget[2], widget[1]),
            (widget[0], widget[3]),
            (widget[2], widget[3]),
        )
        for indice, (cx, cy) in enumerate(esquinas):
            if abs(x - cx) <= MARGEN_ASA and abs(y - cy) <= MARGEN_ASA:
                return indice
        return None

    def on_drag_update(
        self, gesto: Gtk.GestureDrag, offset_x: float, offset_y: float
    ) -> None:
        """Se ejecuta continuamente mientras el usuario arrastra el ratón."""
        self.actual_x = self.inicio_x + offset_x
        self.actual_y = self.inicio_y + offset_y
        self._actualizar_arrastre()
        self.capa_dibujo.queue_draw()

    def _actualizar_arrastre(self) -> None:
        """Recalcula el candidato de ROI según el modo, siempre en imagen.

        Trabajar en píxeles de imagen (con la escala uniforme del CONTAIN)
        hace que mover y redimensionar no dependan del tamaño del widget y
        que el acotado a la imagen sea el mismo en cualquier momento.
        """
        modo = getattr(self, "_modo_arrastre", None)
        if modo is None or not self._hay_escala():
            return
        puntero = self._a_imagen((self.actual_x, self.actual_y))

        if modo == CREAR:
            origen = self._a_imagen((self.inicio_x, self.inicio_y))
            self._roi_arrastre = (
                min(origen[0], puntero[0]),
                min(origen[1], puntero[1]),
                max(origen[0], puntero[0]),
                max(origen[1], puntero[1]),
            )
            return

        base = self._base_arrastre
        if base is None:
            return

        if modo == MOVER:
            # El delta del puntero, acotado para que el rectángulo (que ya
            # cumple el mínimo) no salga de los píxeles de la imagen.
            inicio = self._a_imagen((self.inicio_x, self.inicio_y))
            dx = puntero[0] - inicio[0]
            dy = puntero[1] - inicio[1]
            ancho = base[2] - base[0]
            alto = base[3] - base[1]
            x1 = min(max(base[0] + dx, 0.0), self._tam_imagen[0] - ancho)
            y1 = min(max(base[1] + dy, 0.0), self._tam_imagen[1] - alto)
            self._roi_arrastre = (x1, y1, x1 + ancho, y1 + alto)
            return

        # REDIMENSIONAR: la esquina arrastrada sigue al puntero (acotado a la
        # imagen) y la opuesta queda clavada sin bajar del mínimo de 5 px.
        indice = self._esquina_asa if self._esquina_asa is not None else 3
        arrastra_izquierda = indice in (0, 2)
        arrastra_arriba = indice in (0, 1)
        if arrastra_izquierda:
            ancla_x = base[2]
            x1 = min(max(puntero[0], 0.0), ancla_x - MINIMO_RECORTE)
            x2 = base[2]
        else:
            ancla_x = base[0]
            x2 = max(
                min(puntero[0], float(self._tam_imagen[0])),
                ancla_x + MINIMO_RECORTE,
            )
            x1 = base[0]
        if arrastra_arriba:
            ancla_y = base[3]
            y1 = min(max(puntero[1], 0.0), ancla_y - MINIMO_RECORTE)
            y2 = base[3]
        else:
            ancla_y = base[1]
            y2 = max(
                min(puntero[1], float(self._tam_imagen[1])),
                ancla_y + MINIMO_RECORTE,
            )
            y1 = base[1]
        self._roi_arrastre = (x1, y1, x2, y2)

    def on_drag_end(
        self, gesto: Gtk.GestureDrag, offset_x: float, offset_y: float
    ) -> None:
        """Se activa cuando el usuario suelta el botón del ratón.

        El ROI candidato queda guardado en coordenadas de imagen (S1): al
        soltar, el rectángulo sigue visible y editable. Un recorte diminuto
        no reemplaza al anterior, con la misma regla de 5 px de
        `handleImage.recortar_imagen`.
        """
        self.arrastrando = False

        x1 = min(self.inicio_x, self.actual_x)
        y1 = min(self.inicio_y, self.actual_y)
        x2 = max(self.inicio_x, self.actual_x)
        y2 = max(self.inicio_y, self.actual_y)
        ancho = abs(self.actual_x - self.inicio_x)
        alto = abs(self.actual_y - self.inicio_y)

        registro.debug(
            "Recorte solicitado en coordenadas: X:%s, Y:%s, Ancho:%s, Alto:%s",
            x1,
            y1,
            ancho,
            alto,
        )

        if hasattr(self, "_roi_imagen"):
            self._comprometer_arrastre(x1, y1, x2, y2)
        else:
            # Dobles y objetos planos: el contrato viejo de `on_drag_end`.
            self.x1 = x1
            self.y1 = y1
            self.x2 = x2
            self.y2 = y2

        self.inicio_x = self.inicio_y = self.actual_x = self.actual_y = 0.0
        self.capa_dibujo.queue_draw()

    def _comprometer_arrastre(
        self, x1: float, y1: float, x2: float, y2: float
    ) -> None:
        """Fija el ROI al soltar, acotado a la imagen y con mínimo de 5 px."""
        modo = self._modo_arrastre
        candidato = self._roi_arrastre
        self._modo_arrastre = None
        self._roi_arrastre = None
        self._base_arrastre = None
        self._esquina_asa = None

        if modo is None:
            # Sin escala no hay imagen que traducir: camino viejo de widget.
            self.x1 = x1
            self.y1 = y1
            self.x2 = x2
            self.y2 = y2
            return
        if candidato is None:
            # Un clic sin arrastre no crea ni destruye el recorte.
            return
        rect = self._acotar(self._normalizar(candidato))
        if not self._roi_valido(rect):
            # Recorte diminuto: se conserva el anterior (regla de los 5 px).
            return
        self._roi_imagen = rect
        if modo == CREAR and self.al_crear_roi is not None:
            # S6 auto-switch: un ROI nuevo por arrastre (modo crear) hace
            # activar el radio «Rectángulo» desde la ventana.
            self.al_crear_roi()

    @staticmethod
    def _normalizar(rect: Rectangulo) -> Rectangulo:
        """Ordena las esquinas para que x1 <= x2 e y1 <= y2."""
        return (
            min(rect[0], rect[2]),
            min(rect[1], rect[3]),
            max(rect[0], rect[2]),
            max(rect[1], rect[3]),
        )

    def _acotar(self, rect: Rectangulo) -> Rectangulo:
        """Acota el rectángulo a los píxeles de la imagen."""
        ancho, alto = float(self._tam_imagen[0]), float(self._tam_imagen[1])
        return (
            min(max(rect[0], 0.0), ancho),
            min(max(rect[1], 0.0), alto),
            min(max(rect[2], 0.0), ancho),
            min(max(rect[3], 0.0), alto),
        )

    @staticmethod
    def _roi_valido(rect: Rectangulo) -> bool:
        """¿Cumple el mínimo de 5 px en ambos ejes (misma regla del recorte)?"""
        return (
            rect[2] - rect[0] >= MINIMO_RECORTE
            and rect[3] - rect[1] >= MINIMO_RECORTE
        )

    # --- Modo de recorte (S6) --------------------------------------------------

    def set_recorte_activo(self, activo: bool) -> None:
        """Activa o desactiva el ROI de recorte (S6).

        Al desactivar, la región guardada (`_roi_imagen`) se conserva: el
        ROI no se pinta ni se edita, pero no se borra.
        """
        self._recorte_activo = activo
        self.capa_dibujo.queue_draw()

    @property
    def recorte_activo(self) -> bool:
        """Estado público del modo de recorte (S6)."""
        return self._recorte_activo

    # --- Dibujo -----------------------------------------------------------------

    def _rectangulo_visible(self) -> tuple[Rectangulo, bool] | None:
        """Rectángulo en coordenadas de widget y si lleva asas, o `None`.

        Durante un arrastre manda el candidato en curso; después, el ROI
        guardado, que por eso permanece visible al soltar (S1). Sin escala
        (camino viejo) se pinta el arrastre en curso en coordenadas de widget.
        """
        if not self._recorte_activo:
            # S6: sin el modo «Rectángulo» el ROI no se pinta ni sus asas.
            return None
        modo = getattr(self, "_modo_arrastre", None)
        candidato = getattr(self, "_roi_arrastre", None)
        if candidato is not None and self._hay_escala():
            return (self._a_widget(candidato), modo != CREAR)
        if getattr(self, "_roi_imagen", None) is not None:
            return (self._a_widget(self._roi_imagen), True)
        if self.arrastrando:
            return (
                (
                    min(self.inicio_x, self.actual_x),
                    min(self.inicio_y, self.actual_y),
                    max(self.inicio_x, self.actual_x),
                    max(self.inicio_y, self.actual_y),
                ),
                False,
            )
        return None

    def draw_callback(
        self,
        drawing_area: Gtk.DrawingArea,
        cr: cairo.Context,
        width: int,
        height: int,
        user_data: Any = None,
    ) -> None:
        """Pinta el rectángulo de recorte (ámbar, 2 px, con asas) usando Cairo."""
        self._tam_widget = (int(width), int(height))
        visible = self._rectangulo_visible()
        if visible is None:
            return
        rect, con_asas = visible
        x1, y1, x2, y2 = rect

        # Relleno translúcido: se ve la imagen que se está recortando.
        cr.set_source_rgba(*COLOR_ROI, ALFA_RELLENO)
        cr.rectangle(x1, y1, x2 - x1, y2 - y1)
        cr.fill_preserve()

        # Borde `color.warning` a 2 px (`border.thick`).
        cr.set_source_rgba(*COLOR_ROI, 1.0)
        cr.set_line_width(GROSOR_ROI)
        cr.stroke()

        if not con_asas:
            return
        # Asas de esquina: cuadrados de ~8 px que delatan que es editable.
        mitad = TAMANO_ASA / 2.0
        for cx, cy in ((x1, y1), (x2, y1), (x1, y2), (x2, y2)):
            cr.rectangle(cx - mitad, cy - mitad, TAMANO_ASA, TAMANO_ASA)
            cr.fill()
