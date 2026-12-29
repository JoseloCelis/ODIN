"""Ventana principal de ODIN.

Contiene toda la lógica de la interfaz de usuario (GTK 4 / Libadwaita).
Sin algoritmos de procesamiento ni convoluciones.
"""

from odin.bootstrap import configurar_renderizador_wsl

# Debe ejecutarse antes de importar GTK para que WSL2/Docker con /dev/dxg
# seleccione GL sobre D3D12 en lugar de Vulkan.
configurar_renderizador_wsl()

import gi

from typing import Any, ClassVar

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')

import argparse
import logging
import os
import sys
import time
from pathlib import Path

registro = logging.getLogger(__name__)

from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk

from odin.Procesamiento import Geometria
from odin.bootstrap import (
    BootstrapResult,
    DisplayValidator,
    StartupLogger,
    configurar_registro,
    run_bootstrap,
)
from odin.controllers.main_controller import OdinController
from odin.controllers.plan_geometria import OPCIONES_GEOMETRIA
from odin.views.interactive_viewer import VisualizadorInteractivo
from odin.views.overlay_medicion import CapaMedicion

# Etiquetas del selector «Tipo de área»: única fuente de las filas con radio;
# el índice (0/1) es el contrato con `handleImage.recortar_imagen` (S3).
OPCIONES_RECORTE: tuple[str, ...] = (
    "Imagen Completa",
    "Rectángulo",
)

# Título del aviso no modal de corrida sin medición (S1): el detalle de la
# corrida se antepone en `OdinMainWindow.mostrar_aviso_sin_medicion`.
TITULO_AVISO_SIN_MEDICION = "La corrida terminó sin medición"

# Tokens de color del tema oscuro (design/system.md) en sintaxis CSS GTK4.
_CSS_TEMA_OSCURO = b'''
:root {
    --accent-bg-color: #3584E4;
    --accent-fg-color: #FFFFFF;
    --accent-color: #3584E4;
    --window-bg-color: #1A1A1A;
    --window-fg-color: #FFFFFF;
    --view-bg-color: #141414;
    --view-fg-color: #FFFFFF;
    --headerbar-bg-color: #1A1A1A;
    --headerbar-fg-color: #FFFFFF;
    --sidebar-bg-color: #242424;
    --sidebar-fg-color: #FFFFFF;
    --card-bg-color: #2E2E2E;
    --card-fg-color: #FFFFFF;
    --font-family-ui: "Source Sans 3", "Source Sans Pro", system-ui, sans-serif;
    --font-size-ui: 14px;
    --font-size-body: 13px;
}

window {
    font-family: var(--font-family-ui);
    font-size: var(--font-size-body);
}

.odin-titulo-header {
    font-weight: 600;
    font-size: 16px;
    color: #FFFFFF;
}

.odin-badge-estado {
    background-color: #1E3A2F;
    color: #57E389;
    border: 1px solid #26A269;
    border-radius: 9999px;
    padding: 2px 10px;
    font-size: 12px;
    font-weight: 600;
}

button.accent,
button.suggested-action {
    background-color: #3584E4;
    color: #FFFFFF;
}

button.accent:hover,
button.suggested-action:hover {
    background-color: #1C71D8;
}

.odin-marco-visor {
    background-color: #101010;
    border: 1px solid #3A3A3A;
    border-radius: 8px;
}

.odin-selector-etapa {
    background-color: #242424;
    color: #FFFFFF;
    border: 1px solid #3A3A3A;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    font-weight: 600;
    box-shadow: none;
}

.odin-selector-etapa:hover:not(:checked) {
    background-color: #2E2E2E;
    border-color: #555555;
}

.odin-selector-etapa:checked {
    background-color: #3584E4;
    border-color: #3584E4;
    color: #FFFFFF;
}

.odin-panel-estado {
    background-color: #2E2E2E;
    border: 1px solid #3A3A3A;
    border-radius: 8px;
    padding: 12px 16px;
}

.odin-estado-titulo {
    color: #FFFFFF;
    font-size: 13px;
}

.odin-estado-metricas {
    color: #9A9A9A;
    font-size: 12px;
}

.odin-estado-aviso {
    color: #F59E0B;
    font-size: 12px;
}

.odin-sidebar preferencesgroup > box > box > label.title {
    font-size: 11px;
    font-weight: 600;
    color: #9A9A9A;
    margin-bottom: 2px;
}

.odin-sidebar preferencesgroup > box > box.header {
    min-height: 0;
    margin-bottom: 2px;
}

.odin-sidebar row.action,
.odin-sidebar row.spin {
    min-height: 30px;
}

.odin-sidebar row.action > box.header,
.odin-sidebar row.spin > box.header {
    min-height: 30px;
    padding-top: 0;
    padding-bottom: 0;
}

.odin-sidebar row.action > box.header > box.title,
.odin-sidebar row.spin > box.header > box.title {
    padding-top: 2px;
    padding-bottom: 2px;
}

.odin-sidebar row.action > box.header > box.title > label.title,
.odin-sidebar row.spin > box.header > box.title > label.title {
    font-size: var(--font-size-ui);
}

.odin-sidebar row.action > box.header > box.title > label.subtitle,
.odin-sidebar row.spin > box.header > box.title > label.subtitle {
    font-size: 12px;
}

.odin-sidebar row checkbutton {
    margin-top: 0;
    margin-bottom: 0;
}

.odin-sidebar row.odin-fila-radio,
.odin-sidebar row.odin-fila-radio > box.header {
    min-height: 36px;
    padding-top: 0;
    padding-bottom: 0;
    margin-top: 0;
    margin-bottom: 0;
}

.odin-sidebar row.odin-fila-radio > box.header > box.title {
    padding-top: 3px;
    padding-bottom: 3px;
}

.odin-sidebar row.odin-fila-radio checkbutton {
    min-height: 22px;
    padding-top: 2px;
    padding-bottom: 2px;
}

.odin-sidebar row.odin-fila-radio checkbutton > radio {
    margin-top: 0;
    margin-bottom: 0;
}

.odin-btn-primario {
    background-color: #3584E4;
    color: #FFFFFF;
    border-radius: 6px;
    font-size: var(--font-size-ui);
    font-weight: 600;
    padding: 6px 16px;
}

.odin-btn-primario:hover {
    background-color: #1C71D8;
}
'''

# Etiquetas cortas de la barra inferior de etapas (board 02).
_ETIQUETAS_ETAPA: dict[str, str] = {
    "original": "Original",
    "gradiente x": "Gradiente X",
    "gradiente y": "Gradiente Y",
    "magnitud": "Magnitud",
    "maximos": "Máximos",
    "bordes debiles": "Bordes déb.",
    "bordes fuertes": "Bordes ftes.",
    "bordes": "Bordes",
}

_CSS_TEMA_OSCURO_CARGADO = False


def _aplicar_tema_oscuro() -> None:
    """Fuerza el esquema oscuro de Libadwaita y carga los tokens de ODIN."""
    global _CSS_TEMA_OSCURO_CARGADO
    Adw.StyleManager.get_default().set_color_scheme(
        Adw.ColorScheme.FORCE_DARK
    )
    if _CSS_TEMA_OSCURO_CARGADO:
        return
    pantalla = Gdk.Display.get_default()
    if pantalla is None:
        return
    proveedor = Gtk.CssProvider()
    proveedor.load_from_data(_CSS_TEMA_OSCURO)
    Gtk.StyleContext.add_provider_for_display(
        pantalla, proveedor, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )
    _CSS_TEMA_OSCURO_CARGADO = True


class OdinMainWindow(Adw.ApplicationWindow):
    """Ventana principal de ODIN.

    Solo posicionamiento de widgets, estilos y renderizado.
    Toda la lógica de negocio vive en OdinController.
    """

    def __init__(self, *args: Any, bootstrap_result: BootstrapResult, logger: StartupLogger, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)

        self._bootstrap_result = bootstrap_result
        self._logger = logger

        # Crear el controlador (inyecta los módulos de bootstrap)
        self.controller = OdinController(
            bootstrap_result, logger, self
        )

        # Atributos expuestos para compatibilidad con el controlador
        self.kernelSeparable = self.controller.kernelSeparable
        self.MagnitudGradiente = self.controller.MagnitudGradiente
        self.NonMaxSup = self.controller.NonMaxSup
        self.Otsu = self.controller.Otsu
        self.DoubleTh = self.controller.DoubleTh
        self.aproxHough = self.controller.aproxHough
        self.circleFilter = self.controller.circleFilter
        self.LSC = self.controller.LSC
        self.handle = self.controller.handle

        # Variables de control
        self.ruta_imagen = None
        self.image_loaded = None
        self.estado_diametro = self.controller.estado_diametro
        self._actualizando_diametro = self.controller._actualizando_diametro

        # Configuración de la ventana principal
        self.set_title("ODIN")
        self.set_default_size(1680, 900)
        self.set_size_request(width=1024, height=600)

        # Timing para WINDOW_INIT
        self._t0_window = time.monotonic()

        # Capa de geometría medida de la pestaña «bordes» (S2): se monta en
        # `_construir_ui`; `None` hasta entonces, porque las llamadas previas
        # a `_actualizar_export_sensible` llegan antes de crear las páginas.
        self.capa_mediciones: CapaMedicion | None = None

        # Construir la UI
        self._construir_ui()

    def _construir_ui(self) -> None:
        """Construye toda la interfaz de usuario."""
        _aplicar_tema_oscuro()

        # Contenedor principal adaptativo
        toolbar_view = Adw.ToolbarView.new()
        self.set_content(toolbar_view)

        # --- BARRA SUPERIOR (HeaderBar) S1 ---
        header_bar = Adw.HeaderBar.new()
        # Oculta el título centrado duplicado; "ODIN" vive a la izquierda.
        header_bar.set_title_widget(Gtk.Box())
        toolbar_view.add_top_bar(header_bar)

        # Título "ODIN" a la izquierda + badge "Listo · GTK4/Adw" S1
        box_titulo = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        box_titulo.set_margin_start(16)
        box_titulo.set_margin_top(8)
        box_titulo.set_margin_bottom(8)

        lbl_titulo = Gtk.Label(label="ODIN")
        lbl_titulo.add_css_class("odin-titulo-header")
        box_titulo.append(lbl_titulo)

        # Badge con contenedor para márgenes derecha
        badge_cont = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        badge_cont.set_margin_end(16)
        badge_cont.set_margin_top(4)
        badge_cont.set_margin_bottom(4)

        badge = Gtk.Label(label="Listo · GTK4/Adw")
        badge.add_css_class("odin-badge-estado")
        badge_cont.append(badge)
        box_titulo.append(badge_cont)

        header_bar.pack_start(box_titulo)

        # Botones de control (Extremo derecho). El menú apunta a acciones
        # `win.*`: tienen que existir antes de montar el modelo (T4).
        self._registrar_acciones()
        menu = Gio.Menu.new()
        menu.append("Cargar Imagen", "win.cargar_imagen")
        menu.append("Operador Compacto", "win.operador_compacto")
        menu.append("Exportar mediciones", "win.exportar_mediciones")
        menu.append("Acerca de...", "win.about")

        self.hamburger = Gtk.MenuButton()
        self.hamburger.set_icon_name("open-menu-symbolic")
        self.hamburger.set_tooltip_text("Menú principal")
        self.hamburger.set_menu_model(menu)
        header_bar.pack_end(self.hamburger)

        # S10: sin medición no hay archivo; la sensibilidad vive en la acción.
        self._actualizar_export_sensible()

        settings_button = Gtk.Button.new_from_icon_name("emblem-system-symbolic")
        header_bar.pack_end(settings_button)

        # Acción principal de la barra: el mismo control que el de la barra lateral.
        self.btn_procesar_header = Gtk.Button.new_with_label("⚡ Procesar")
        self.btn_procesar_header.add_css_class("accent")
        self.btn_procesar_header.set_tooltip_text("Ejecutar filtro")
        self.btn_procesar_header.connect("clicked", self.on_process_clicked)
        header_bar.pack_end(self.btn_procesar_header)

        reset_button = Gtk.Button.new_with_label("Volver a Original")
        header_bar.pack_end(reset_button)

        # --- CUERPO PRINCIPAL (Panel Dividido) ---
        split_view = Adw.NavigationSplitView.new()
        split_view.set_min_sidebar_width(340)
        split_view.set_max_sidebar_width(380)
        # Sin expandir, el split recibe su altura natural y, sin imagen
        # cargada, todo el contenido queda colapsado arriba con espacio vacío
        # abajo. El aviso de corrida sin medición ya no vive aquí: va en la
        # línea de estado (board 02, issue #231).
        split_view.set_vexpand(True)
        self.split_view = split_view
        toolbar_view.set_content(split_view)

        # --- BARRA LATERAL DE CONTROLES ---
        vbox_sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        scroll_sidebar = Gtk.ScrolledWindow.new()
        scroll_sidebar.set_vexpand(True)
        vbox_sidebar.append(scroll_sidebar)

        pag_opciones = Adw.PreferencesPage.new()
        pag_opciones.add_css_class("odin-sidebar")
        pag_opciones.set_margin_start(12)
        pag_opciones.set_margin_end(12)
        pag_opciones.set_margin_top(0)
        pag_opciones.set_margin_bottom(4)
        scroll_sidebar.set_child(pag_opciones)

        # Grupo: Archivo
        grupo_archivo = Adw.PreferencesGroup.new()
        grupo_archivo.set_title("Origen de datos")
        grupo_archivo.set_margin_top(0)
        grupo_archivo.set_margin_bottom(0)
        pag_opciones.add(grupo_archivo)

        row_cargar = Adw.ActionRow.new()
        row_cargar.set_title("Selecciona un archivo")

        btn_cargar = Gtk.Button.new_with_label("Cargar Imagen")
        btn_cargar.add_css_class("suggested-action")
        btn_cargar.set_valign(Gtk.Align.CENTER)
        btn_cargar.connect('clicked', self.show_openDialog)
        row_cargar.add_suffix(btn_cargar)
        grupo_archivo.add(row_cargar)

        # Grupo: Modo de Recorte
        grupo_recorte = Adw.PreferencesGroup.new()
        grupo_recorte.set_title("Selección / Recorte")
        grupo_recorte.set_margin_top(8)
        grupo_recorte.set_margin_bottom(0)
        pag_opciones.add(grupo_recorte)

        # Tipo de área con radios siempre visibles (mismo patrón que el
        # selector de geometría): el HIG prefiere la selección visible y se
        # evita el popover nativo que en WSLg queda detrás de la ventana
        # (microsoft/wslg#1299).
        self.chk_recorte_completa = Gtk.CheckButton.new()
        self.chk_recorte_rectangulo = Gtk.CheckButton.new()
        self.chk_recorte_rectangulo.set_group(self.chk_recorte_completa)
        # T6/S6: los radios del modo de recorte sincronizan el visor; sólo
        # el botón que queda activo fija el modo (patrón de
        # `_geometria_elegida`).
        self.chk_recorte_completa.connect("toggled", self._modo_recorte_cambiado)
        self.chk_recorte_rectangulo.connect("toggled", self._modo_recorte_cambiado)

        self.fila_recorte_completa = Adw.ActionRow.new()
        self.fila_recorte_completa.add_css_class("odin-fila-radio")
        self.fila_recorte_completa.set_title(OPCIONES_RECORTE[0])
        self.fila_recorte_completa.add_prefix(self.chk_recorte_completa)
        self.fila_recorte_completa.set_activatable_widget(
            self.chk_recorte_completa
        )

        self.fila_recorte_rectangulo = Adw.ActionRow.new()
        self.fila_recorte_rectangulo.add_css_class("odin-fila-radio")
        self.fila_recorte_rectangulo.set_title(OPCIONES_RECORTE[1])
        self.fila_recorte_rectangulo.add_prefix(self.chk_recorte_rectangulo)
        self.fila_recorte_rectangulo.set_activatable_widget(
            self.chk_recorte_rectangulo
        )

        grupo_recorte.add(self.fila_recorte_completa)
        grupo_recorte.add(self.fila_recorte_rectangulo)

        # «Imagen Completa» activa por defecto (índice 0); un radio agrupado
        # no nace activo, hay que pedirlo explícitamente.
        self.chk_recorte_completa.set_active(True)

        # Grupo: Geometría (T5, selector explícito + autodetección)
        grupo_geometria = Adw.PreferencesGroup.new()
        grupo_geometria.set_title("Geometría")
        grupo_geometria.set_margin_top(8)
        grupo_geometria.set_margin_bottom(0)
        pag_opciones.add(grupo_geometria)

        # Selector de geometría (T5): radios siempre visibles en lugar de un
        # desplegable. Con 3 opciones fijas el HIG prefiere la selección
        # visible, y en WSLg evita el popover nativo que el compositor
        # posiciona detrás de la ventana (microsoft/wslg#1299).
        self.chk_geometria_circulo = Gtk.CheckButton.new()
        self.chk_geometria_recta = Gtk.CheckButton.new()
        self.chk_geometria_recta.set_group(self.chk_geometria_circulo)
        self.chk_geometria_auto = Gtk.CheckButton.new()
        self.chk_geometria_auto.set_group(self.chk_geometria_circulo)

        self.fila_geometria_circulo = Adw.ActionRow.new()
        self.fila_geometria_circulo.add_css_class("odin-fila-radio")
        self.fila_geometria_circulo.set_title(OPCIONES_GEOMETRIA[0])
        self.fila_geometria_circulo.add_prefix(self.chk_geometria_circulo)
        self.fila_geometria_circulo.set_activatable_widget(
            self.chk_geometria_circulo
        )

        self.fila_geometria_recta = Adw.ActionRow.new()
        self.fila_geometria_recta.add_css_class("odin-fila-radio")
        self.fila_geometria_recta.set_title(OPCIONES_GEOMETRIA[1])
        self.fila_geometria_recta.add_prefix(self.chk_geometria_recta)
        self.fila_geometria_recta.set_activatable_widget(
            self.chk_geometria_recta
        )

        self.fila_geometria_automatico = Adw.ActionRow.new()
        self.fila_geometria_automatico.add_css_class("odin-fila-radio")
        self.fila_geometria_automatico.set_title(OPCIONES_GEOMETRIA[2])
        self.fila_geometria_automatico.add_prefix(self.chk_geometria_auto)
        self.fila_geometria_automatico.set_activatable_widget(
            self.chk_geometria_auto
        )

        for boton in (
            self.chk_geometria_circulo,
            self.chk_geometria_recta,
            self.chk_geometria_auto,
        ):
            boton.connect("toggled", self._geometria_elegida)

        grupo_geometria.add(self.fila_geometria_circulo)
        grupo_geometria.add(self.fila_geometria_recta)
        grupo_geometria.add(self.fila_geometria_automatico)

        self.row_geometria = Adw.ActionRow.new()
        self.row_geometria.set_title("Geometría propuesta")
        self.row_geometria.set_subtitle("Automático: se decide al procesar")
        grupo_geometria.add(self.row_geometria)

        # Automático por defecto (índice 2). Va después de crear
        # `row_geometria`: el handler `toggled` escribe su subtítulo.
        self.chk_geometria_auto.set_active(True)

        # Grupo: Parámetros científicos
        grupo_parametros = Adw.PreferencesGroup.new()
        grupo_parametros.set_title("Parámetros del Algoritmo")
        grupo_parametros.set_margin_top(8)
        grupo_parametros.set_margin_bottom(0)
        pag_opciones.add(grupo_parametros)

        adj_sigma = Gtk.Adjustment.new(3, 0.1, 10.0, 0.1, 1.0, 0.0)
        self.sigma = int(adj_sigma.get_value())
        adj_sigma.connect('value_changed', self.slider_changed)
        self.row_sigma = Adw.SpinRow.new(
            adjustment=adj_sigma, climb_rate=0.1, digits=1
        )
        self.row_sigma.set_title("Sigma (σ)")
        grupo_parametros.add(self.row_sigma)

        # Diámetro (etapa 7, R6)
        adj_diametro = Gtk.Adjustment.new(0.0, 0.0, 20000.0, 1.0, 100.0, 0.0)
        self.row_diametro = Adw.SpinRow.new(
            adjustment=adj_diametro, climb_rate=1.0, digits=1
        )
        self.row_diametro.set_title("Diámetro (px)")
        self.row_diametro.set_subtitle(
            self.estado_diametro.texto_estado()
        )

        self.btn_diametro_auto = Gtk.Button.new_with_label("Auto")
        self.btn_diametro_auto.add_css_class("flat")
        self.btn_diametro_auto.set_valign(Gtk.Align.CENTER)
        self.btn_diametro_auto.set_tooltip_text(
            "Volver a estimar el diámetro automáticamente"
        )
        self.btn_diametro_auto.connect("clicked", self._volver_a_diametro_auto)
        self.row_diametro.add_suffix(self.btn_diametro_auto)

        adj_diametro.connect('value_changed', self._diametro_cambiado)
        grupo_parametros.add(self.row_diametro)

        # --- GRUPO PARA EL BOTÓN PROCESAR ---
        grupo_accion_procesar = Adw.PreferencesGroup.new()
        grupo_accion_procesar.set_margin_top(8)
        grupo_accion_procesar.set_margin_bottom(0)
        pag_opciones.add(grupo_accion_procesar)

        self.btn_procesar = Gtk.Button.new_with_label("⚡ Ejecutar filtro")
        self.btn_procesar.add_css_class("accent")
        self.btn_procesar.add_css_class("odin-btn-primario")
        self.btn_procesar.set_hexpand(True)
        self.btn_procesar.set_size_request(-1, 36)
        self.btn_procesar.connect("clicked", self.on_process_clicked)

        # La acción de la barra sigue la sensibilidad que controla el controlador.
        self.btn_procesar.bind_property(
            "sensitive",
            self.btn_procesar_header,
            "sensitive",
            GObject.BindingFlags.SYNC_CREATE,
        )

        grupo_accion_procesar.add(self.btn_procesar)

        # Asignar sidebar al split view
        pagina_sidebar = Adw.NavigationPage.new(vbox_sidebar, "Controles")
        split_view.set_sidebar(sidebar=pagina_sidebar)

        # --- PANEL CENTRAL DE VISUALIZACIÓN ---
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        try:
            self.image_container = VisualizadorInteractivo()
        except (NameError, ImportError):
            # Errores de programación: no degradar en silencio, propagar.
            raise
        except Exception as e:
            self.image_container = Gtk.Picture()
            self.image_container.set_hexpand(True)
            self.image_container.set_vexpand(True)
            self.image_container.set_can_shrink(True)
            self.image_container.set_content_fit(Gtk.ContentFit.CONTAIN)
            self._logger.log(
                "WINDOW_INIT",
                "ERROR",
                f"VisualizadorInteractivo falló, usando Gtk.Picture como respaldo: "
                f"{type(e).__name__}: {e}",
            )
            # Traza completa en log/odin.log (el mensaje de StartupLogger se trunca).
            registro.exception(
                "VisualizadorInteractivo falló; se usa Gtk.Picture de respaldo"
            )

        # T6/S6: auto-switch — crear un ROI nuevo por arrastre activa el
        # radio «Rectángulo».
        if hasattr(self.image_container, "al_crear_roi"):
            self.image_container.al_crear_roi = (
                lambda: self.chk_recorte_rectangulo.set_active(True)
            )
        # Estado inicial acorde al radio por defecto («Imagen Completa»).
        if hasattr(self.image_container, "set_recorte_activo"):
            self.image_container.set_recorte_activo(
                self.chk_recorte_rectangulo.get_active()
            )

        self.resultados_stack = Adw.ViewStack()
        # El ViewStack es ahora el área principal: sin el visor arriba, sus
        # pestañas ocupan el espacio central (expande en vertical).
        self.resultados_stack.set_size_request(-1, 150)
        self.resultados_stack.set_vexpand(True)

        paginas = [
            ("Original", "image-x-generic-symbolic"),
            ("Gradiente X", "go-next-symbolic"),
            ("Gradiente Y", "go-down-symbolic"),
            ("Magnitud", "view-grid-symbolic"),
            ("Maximos", "view-grid-symbolic"),
            ("Bordes debiles", "view-conceal-symbolic"),
            ("Bordes fuertes", "focus-windows-symbolic"),
            ("Bordes", "focus-windows-symbolic"),
        ]

        self.vistas_procesadas = {}

        for nombre, icono in paginas:
            id_pestaña = nombre.lower()

            box_pestaña = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=4
            )
            img_result = Gtk.Picture()
            img_result.set_can_shrink(True)
            img_result.set_content_fit(Gtk.ContentFit.CONTAIN)

            if id_pestaña == "original":
                # La pestaña «Original» ES el visor interactivo (decisión del
                # usuario, 2026-12-19): la imagen cargada se ve una sola vez
                # y el ROI de recorte se edita ahí mismo. No lleva
                # `Gtk.Picture`: el visor muestra la imagen con
                # `cargar_imagen`, no con texturas del pipeline.
                box_pestaña.append(self.image_container)
                self.vistas_procesadas[id_pestaña] = self.image_container
            elif id_pestaña == "bordes":
                # S2: la geometría medida se pinta en su propia capa de
                # dibujo, como overlay del ráster, nunca dentro de él.
                marco = Gtk.Overlay()
                marco.set_child(img_result)
                self.capa_mediciones = CapaMedicion()
                marco.add_overlay(self.capa_mediciones)
                box_pestaña.append(marco)
                self.vistas_procesadas[id_pestaña] = img_result
            else:
                box_pestaña.append(img_result)
                self.vistas_procesadas[id_pestaña] = img_result

            self.resultados_stack.add_titled_with_icon(
                box_pestaña, id_pestaña, nombre, icono
            )

        self.resultados_stack.add_css_class("odin-marco-visor")
        self.resultados_stack.set_margin_start(16)
        self.resultados_stack.set_margin_end(16)
        self.resultados_stack.set_margin_top(12)
        main_box.append(self.resultados_stack)

        # Barra compacta de etapas debajo del visor (board 02).
        barra_etapas = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=8
        )
        barra_etapas.set_homogeneous(True)
        barra_etapas.set_margin_start(16)
        barra_etapas.set_margin_end(16)
        barra_etapas.set_margin_top(12)
        barra_etapas.set_margin_bottom(12)
        self._botones_etapa: dict[str, Gtk.ToggleButton] = {}
        primer_boton: Gtk.ToggleButton | None = None
        for nombre, _icono in paginas:
            id_pestaña = nombre.lower()
            etiqueta = _ETIQUETAS_ETAPA.get(id_pestaña, nombre)
            boton = Gtk.ToggleButton(label=etiqueta)
            boton.add_css_class("odin-selector-etapa")
            if primer_boton is None:
                primer_boton = boton
                boton.set_active(True)
            else:
                boton.set_group(primer_boton)
            boton.connect(
                "toggled", self._al_cambiar_boton_etapa, id_pestaña
            )
            barra_etapas.append(boton)
            self._botones_etapa[id_pestaña] = boton

        self.resultados_stack.connect(
            "notify::visible-child-name", self._sincronizar_botones_etapa
        )
        main_box.append(barra_etapas)

        # --- LÍNEA DE ESTADO S5 (tarjeta debajo del selector de etapas) ---
        self.lbl_estado_salida = Gtk.Label()
        self.lbl_estado_salida.set_markup(
            "<b>Salida activa:</b> Bordes finales (histéresis no recursiva + ajuste subpíxel)"
        )
        self.lbl_estado_salida.set_xalign(0.0)
        self.lbl_estado_salida.set_wrap(True)
        self.lbl_estado_salida.add_css_class("odin-estado-titulo")

        self.lbl_metricas = Gtk.Label()
        self.lbl_metricas.set_markup(
            "Ancho: 58.37 px · Semianchuras: 0.77 / 0.78 px · Residual: 4.38 px"
        )
        self.lbl_metricas.set_xalign(0.0)
        self.lbl_metricas.set_wrap(True)
        self.lbl_metricas.add_css_class("odin-estado-metricas")

        box_estado = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box_estado.add_css_class("odin-panel-estado")
        box_estado.set_margin_start(16)
        box_estado.set_margin_end(16)
        box_estado.set_margin_bottom(12)

        # Aviso para el usuario (issue #231, board 02): todo mensaje va en la
        # caja de estado, sólo texto en color de aviso (#F59E0B), sin banner ni
        # botón. Arranca oculto.
        self.lbl_aviso = Gtk.Label()
        self.lbl_aviso.set_xalign(0.0)
        self.lbl_aviso.set_wrap(True)
        self.lbl_aviso.set_visible(False)
        self.lbl_aviso.add_css_class("odin-estado-aviso")

        box_estado.set_size_request(-1, 96)
        box_estado.append(self.lbl_estado_salida)
        box_estado.append(self.lbl_metricas)
        box_estado.append(self.lbl_aviso)
        self.box_estado = box_estado

        main_box.append(box_estado)

        pagina_contenido = Adw.NavigationPage.new(
            main_box, "Visualizador"
        )
        split_view.set_content(content=pagina_contenido)

    def _al_cambiar_boton_etapa(
        self, boton: Gtk.ToggleButton, id_pestaña: str
    ) -> None:
        if boton.get_active() and (
            self.resultados_stack.get_visible_child_name() != id_pestaña
        ):
            self.resultados_stack.set_visible_child_name(id_pestaña)

    def _sincronizar_botones_etapa(
        self, stack: Adw.ViewStack, _param: GObject.ParamSpec
    ) -> None:
        activa = stack.get_visible_child_name()
        if activa is None:
            return
        boton = self._botones_etapa.get(activa)
        if boton is not None and not boton.get_active():
            boton.set_active(True)

    @property
    def modo_recorte(self) -> int:
        """Índice del modo de área elegido: 0 imagen completa, 1 rectángulo.

        Se lee bajo demanda (el selector no tiene handler): el grupo de radios
        garantiza exactamente uno activo y `handleImage.recortar_imagen`
        consulta esta propiedad al procesar, tratando 0 como imagen completa
        y cualquier otro valor como rectángulo (S3).
        """
        if self.chk_recorte_rectangulo.get_active():
            return 1
        return 0

    # --- Métodos de la ventana (delegan al controlador) ---

    def slider_changed(self, spinRow: Adw.SpinRow) -> None:
        registro.debug("Valor del ajuste: %s", spinRow.get_value())
        self.sigma = int(spinRow.get_value())

    def _diametro_cambiado(self, ajuste: Gtk.Adjustment) -> None:
        """El usuario tocó el campo: su valor pasa a mandar sobre el barrido."""
        if self._actualizando_diametro:
            return
        self.estado_diametro.declarar_usuario(ajuste.get_value())
        self.row_diametro.set_subtitle(
            self.estado_diametro.texto_estado()
        )

    def _geometria_elegida(self, boton: Gtk.CheckButton) -> None:
        """El operador cambió el selector: se fija la geometría del pipeline.

        Corre por `toggled` de cada radio; sólo el botón que quedó activo
        fija la geometría, así el desactivado de su pareja no pisa la
        elección (GTK emite `toggled` en ambos).
        """
        if not boton.get_active():
            return
        if boton is self.chk_geometria_circulo:
            indice = 0
        elif boton is self.chk_geometria_recta:
            indice = 1
        else:
            indice = 2
        self.controller.establecer_geometria(indice)
        if indice == 2:
            self.row_geometria.set_subtitle("Automático: se decide al procesar")
        elif indice == 0:
            self.row_geometria.set_subtitle("Fijada por el operador: círculo")
        else:
            self.row_geometria.set_subtitle("Fijada por el operador: recta")

    def _modo_recorte_cambiado(self, boton: Gtk.CheckButton) -> None:
        """El operador cambió el selector de recorte: sincroniza el visor.

        Sigue el patrón de `_geometria_elegida`: sólo el botón que quedó
        activo fija el modo; el desactivado no pisa la elección.
        """
        if not boton.get_active():
            return
        contenedor = getattr(self, "image_container", None)
        if contenedor is None or not hasattr(
            contenedor, "set_recorte_activo"
        ):
            # El visor aún no existe (los radios se crean antes que el
            # visor) o es el fallback `Gtk.Picture`, sin recorte.
            return
        contenedor.set_recorte_activo(self.chk_recorte_rectangulo.get_active())

    def _reset_selecto_geometria(self) -> None:
        """Vuelve el selector de geometría a «Automático» para la nueva imagen.

        Se invoca desde el controlador al abrir un archivo, para que la
        decisión de geometría de la toma anterior no se pegue a la siguiente.
        Activa el radio Automático y actualiza el subtítulo. Si Automático ya
        estaba activo, GTK no emite `toggled`, pero `geometria_seleccionada`
        ya es `None` (único estado coherente con ese radio) y el subtítulo
        igual se refresca.
        """
        self.chk_geometria_auto.set_active(True)
        self.row_geometria.set_subtitle("Automático: se decide al procesar")

    def _volver_a_diametro_auto(self, _boton: Gtk.Button | None) -> None:
        """Descarta el valor manual y vuelve a estimar en la próxima corrida."""
        self.estado_diametro.volver_a_auto()
        self._escribir_campo_diametro(
            self.estado_diametro.valor_visible()
        )
        self.row_diametro.set_subtitle(
            self.estado_diametro.texto_estado()
        )

    def _escribir_campo_diametro(self, valor: float) -> None:
        """Escribe el campo sin que cuente como cambio del usuario (R6.3)."""
        self._actualizando_diametro = True
        self.row_diametro.get_adjustment().set_value(valor)
        self._actualizando_diametro = False

    def _mostrar_diametro_detectado(self, diametro: float) -> bool:
        """Corre en el hilo principal, vía GLib.idle_add."""
        self.estado_diametro.registrar_detectado(diametro)
        if not self.estado_diametro.es_manual:
            self._escribir_campo_diametro(
                self.estado_diametro.valor_visible()
            )
        self.row_diametro.set_subtitle(
            self.estado_diametro.texto_estado()
        )
        return False

    def _registrar_acciones(self) -> None:
        """Inicializa y registra las acciones lógicas de la ventana."""
        action_cargar = Gio.SimpleAction.new("cargar_imagen", None)
        action_cargar.connect("activate", self.show_openDialog)
        self.add_action(action_cargar)

        action_about = Gio.SimpleAction.new("about", None)
        action_about.connect("activate", self.show_about)
        self.add_action(action_about)

        # S10: el ítem arranca insensible y se habilita con la primera
        # medición. En GTK4 la sensibilidad de un ítem de `Gio.Menu` se toca
        # en su acción, no en el ítem.
        action_exportar = Gio.SimpleAction.new("exportar_mediciones", None)
        action_exportar.set_enabled(False)
        action_exportar.connect("activate", self.on_exportar_mediciones)
        self.add_action(action_exportar)
        self.action_exportar = action_exportar

    def _actualizar_export_sensible(self) -> bool:
        """Sincroniza export y capa de geometría con la medición guardada.

        Habilita «Exportar mediciones» sólo cuando hay medición (S10, T4) y
        publica o limpia la capa de la pestaña «bordes» (S3, S4, S6): ambas
        derivan del mismo estado. El controlador la despacha con
        `GLib.idle_add` porque la medición se guarda en el hilo de fondo
        (§6.3); también se llama directo al construir la ventana y al cargar
        otra imagen.

        Returns:
            bool: `False`, para que el callback de `idle_add` se retire.
        """
        hay_medicion = (
            self.controller.ultima_medicion is not None
            and self.controller.ultima_procedencia is not None
        )
        self.action_exportar.set_enabled(hay_medicion)
        self.actualizar_capa_mediciones()
        return False

    def actualizar_capa_mediciones(self) -> bool:
        """Publica (o limpia) la capa de geometría de la pestaña «bordes».

        Corre en el hilo principal: directo desde la vista o vía
        `GLib.idle_add` desde `_actualizar_export_sensible`, que el controlador
        despacha después de guardar u olvidar la medición (S3). Lee el estado
        ya guardado en el controlador —capturarlo antes dejaría la capa con la
        medición vieja—, y con recorte baja la medición del marco de la imagen
        completa al del ráster mostrado (S4, S6).

        S3: publica `ultimas_mediciones` si no está vacía, si no `ultima_medicion`
        (fallback para compatibilidad con dobles/consumidores que sólo fijan
        `ultima_medicion`).

        Returns:
            bool: `False`, para que el callback de `idle_add` se retire.
        """
        capa = self.capa_mediciones
        if capa is None:
            return False
        recorte = self.controller.recorte_actual
        desplazamiento = (
            (0.0, 0.0) if recorte is None else tuple(recorte.desplazamiento)
        )
        # S3: publica la lista si existe y no está vacía
        medicion = self.controller.ultimas_mediciones or self.controller.ultima_medicion
        capa.actualizar(medicion, desplazamiento)
        return False

    def on_exportar_mediciones(self, action: Any, _param: Any) -> None:
        """Abre el diálogo de guardado con el nombre sugerido (S5, T4)."""
        nombre = self.controller.nombre_sugerido_exportacion("csv")
        if nombre is None:
            # S10: sin medición no se propone archivo.
            return
        dialogo = Gtk.FileDialog.new()
        dialogo.set_title("Exportar mediciones")
        dialogo.set_initial_name(nombre)
        dialogo.save(self, None, self._exportacion_guardada)

    def _exportacion_guardada(
        self, dialogo: Gtk.FileDialog, respuesta: Gio.AsyncResult
    ) -> None:
        """Escribe la medición con la extensión del nombre elegido por el operador."""
        try:
            archivo = dialogo.save_finish(respuesta)
        except GLib.Error:
            return  # el operador canceló el diálogo
        if archivo is None:
            return
        destino = Path(archivo.get_path())
        extension = destino.suffix.lstrip(".").lower()
        exito, mensaje = self.controller.exportar_medicion(destino, extension)
        self.mostrar_alerta(
            "Exportación completada" if exito else "No se pudo exportar",
            mensaje,
            es_error=not exito,
        )

    def show_openDialog(self, button: Any, *args: Any) -> None:
        self.controller.on_open_dialog(button, *args)

    def on_file_opened_callback(self, dialog: Gtk.FileDialog, response: Gio.AsyncResult) -> None:
        self.controller.on_file_opened_callback(dialog, response)

    def on_process_clicked(self, button: Gtk.Button) -> None:
        self.controller.on_process_clicked(button)

    def mostrar_aviso_sin_medicion(self, detalle: str) -> bool:
        """Hace visible el aviso no modal de la corrida sin medir (S1, S2).

        Corre en el hilo principal, vía `GLib.idle_add` desde el controlador
        (AGENTS.md §6.3). Idempotente: repetirla sólo refresca el motivo y
        mantiene el aviso visible; la acción del botón sigue siendo ir al
        selector «Geometría».

        Returns:
            bool: `False`, para que el callback de `idle_add` se retire.
        """
        self.lbl_aviso.set_text(
            f"{TITULO_AVISO_SIN_MEDICION}: {detalle}"
            if detalle
            else TITULO_AVISO_SIN_MEDICION
        )
        self.lbl_aviso.set_visible(True)
        return False

    def ocultar_aviso_sin_medicion(self) -> bool:
        """Oculta el aviso: corrida nueva o corrida que sí midió (S1).

        Idempotente: ocultar un aviso ya oculto no tiene efecto. Se llama
        desde el hilo principal (directo al iniciar la corrida y vía
        `GLib.idle_add` al guardar la medición).

        Returns:
            bool: `False`, para que el callback de `idle_add` se retire.
        """
        self.lbl_aviso.set_visible(False)
        return False

    # Qué resultado del pipeline se publica en qué pestaña. El mapeo es
    # conocimiento de la vista: el controlador solo nombra las salidas del
    # pipeline, no las pestañas (AGENTS.md §4).
    # «inicial» no se publica: la pestaña «Original» ES el visor interactivo
    # y muestra siempre la imagen cargada (`cargar_imagen`), no la del
    # pipeline (que con recorte sería la recortada).
    _PESTAÑA_POR_RESULTADO: ClassVar[dict[str, str]] = {
        "gx": "gradiente x",
        "gy": "gradiente y",
        "mag": "magnitud",
        "maximos": "maximos",
        "bordesdebiles": "bordes debiles",
        "bordesfuertes": "bordes fuertes",
        "bordes": "bordes",
    }

    def mostrar_resultados(self, imagenes: dict[str, Any]) -> None:
        """Publica los resultados del pipeline en las pestañas.

        Corre en el hilo principal, despachada por `GLib.idle_add`: el hilo de
        fondo entrega pixbufs y acá se convierten a textura y se pintan
        (AGENTS.md §6.3). El controlador no conoce estos widgets (§4).
        """
        for nombre, id_pestaña in self._PESTAÑA_POR_RESULTADO.items():
            pixbuf = imagenes.get(nombre)
            vista = self.vistas_procesadas.get(id_pestaña)
            if pixbuf is None or vista is None:
                continue
            vista.set_paintable(Gdk.Texture.new_for_pixbuf(pixbuf))
            if id_pestaña == "bordes" and self.capa_mediciones is not None:
                # S6: la capa se publica con la imagen nueva y se limpia junto
                # con las vistas; si la medición de la corrida ya se guardó,
                # este mismo paso la vuelve a publicar.
                self.capa_mediciones.definir_imagen(
                    pixbuf.get_width(), pixbuf.get_height()
                )
                self.actualizar_capa_mediciones()

    def finalizar_proceso_exitoso(self) -> None:
        """Este método corre en el hilo principal de la UI cuando la
        matemática termina."""
        self.mostrar_alerta(
            titulo="¡Proceso Completado!",
            mensaje=(
                "Los bordes se han calculado con éxito mediante "
                "el kernel separable."
            ),
            es_error=False,
        )

    def mostrar_alerta(self, titulo: str, mensaje: str, es_error: bool = True) -> None:
        """Crea una ventana flotante independiente con la estética exacta
        de Adwaita."""
        dialog_win = Gtk.Window(
            title=titulo,
            transient_for=self,
            modal=True,
            resizable=False,
        )
        dialog_win.set_deletable(True)

        main_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=16
        )
        main_box.set_margin_top(32)
        main_box.set_margin_bottom(32)
        main_box.set_margin_start(32)
        main_box.set_margin_end(32)
        dialog_win.set_child(main_box)

        lbl_mensaje = Gtk.Label()
        lbl_mensaje.set_markup(mensaje)
        lbl_mensaje.set_justify(Gtk.Justification.CENTER)
        lbl_mensaje.set_wrap(True)
        lbl_mensaje.set_max_width_chars(40)
        main_box.append(lbl_mensaje)

        button_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=12
        )
        button_box.set_homogeneous(True)
        main_box.append(button_box)

        btn_cancelar = Gtk.Button(label="Cancelar")
        btn_cancelar.connect("clicked", lambda w: dialog_win.destroy())
        button_box.append(btn_cancelar)

        btn_accion = Gtk.Button(
            label="Entendido" if es_error else "Aceptar"
        )
        if es_error:
            btn_accion.add_css_class("destructive-action")
        else:
            btn_accion.add_css_class("suggested-action")

        btn_accion.connect("clicked", lambda w: dialog_win.destroy())
        button_box.append(btn_accion)

        dialog_win.add_css_class("dialog")

        css_provider = Gtk.CssProvider()
        css_code = """
            window.dialog {
                border-radius: 12px;
            }
            window.dialog > box {
                background-color: #242424;
                border: 1px solid #353535;
                border-bottom-left-radius: 12px;
                border-bottom-right-radius: 12px;
            }
        """
        display = dialog_win.get_display()
        Gtk.StyleContext.add_provider_for_display(
            display,
            css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        dialog_win.present()

    def show_about(self, action: Any, param: Any) -> None:
        self.about = Gtk.AboutDialog()
        self.about.set_transient_for(self)
        self.about.set_modal(True)
        self.about.set_authors(["José Armando López Celis"])
        self.about.set_copyright("Copyright 2026 José Armando López Celis")
        self.about.set_license_type(Gtk.License.GPL_3_0)
        self.about.set_website("http://example.com")
        self.about.set_website_label("My Website")
        self.about.set_version("1.0")
        self.about.set_logo_icon_name("org.example.example")
        self.about.set_visible(True)


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal de ODIN.

    Puede llamarse desde otro módulo o ejecutarse directamente.
    """
    if argv is None:
        argv = sys.argv

    # Antes de cualquier otra cosa: sin esto el raíz queda en WARNING y todo
    # `registro.info` del pipeline se descarta (ver configurar_registro).
    configurar_registro()
    registro.info("Arranque de ODIN")

    parser = argparse.ArgumentParser(
        description="ODIN — Detección de bordes y medición geométrica"
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Verificar arranque e imprimir versión sin abrir la GUI",
    )
    args = parser.parse_args(argv[1:])

    if args.version:
        result = run_bootstrap(__package__)
        validator = DisplayValidator(result.logger)
        validator.validate()
        result.logger.log("DISPLAY_VALID", "INFO", "ODIN 1.0")
        return 0

    result = run_bootstrap(__package__)
    app = ODINAdwaita(
        bootstrap_result=result,
        logger=result.logger,
        application_id="com.detectorDistancias.Odin",
    )
    exit_status = app.run(argv)
    if app.error_arranque is not None:
        return 1
    return exit_status


class ODINAdwaita(Adw.Application):
    def __init__(self, bootstrap_result: BootstrapResult | None = None, logger: StartupLogger | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.bootstrap_result = bootstrap_result
        self.logger = logger
        self.win: OdinMainWindow | None = None
        # Issue #201: fallo fatal de arranque, ya reportado al usuario.
        self.error_arranque: BaseException | None = None
        self.ventana_error: Adw.ApplicationWindow | None = None
        self.dialogo_error: Adw.AlertDialog | None = None
        self.connect('activate', self.on_activate)

    def on_activate(self, app: Adw.Application) -> None:
        # Validación de display primero (spec: antes de construir MainWindow)
        validator = DisplayValidator(self.logger or StartupLogger())
        validator.validate()  # sys.exit(1) si falla
        _aplicar_tema_oscuro()

        try:
            self.win = OdinMainWindow(
                application=app,
                bootstrap_result=self.bootstrap_result,
                logger=self.logger,
            )
        except (NameError, ImportError) as error:
            # #187/#201: un error de programación no se degrada a Gtk.Picture,
            # pero tampoco puede propagarse fuera de `activate`: el diálogo que
            # lo hace visible necesita el bucle principal vivo. Se reporta y la
            # app termina con estado 1 sin construir la ventana.
            self._reportar_error_fatal(error)
            return

        # Logging de WINDOW_INIT completo
        if self.logger:
            duracion_ms = (time.monotonic() - self.win._t0_window) * 1000
            self.logger.log_phase_complete("WINDOW_INIT", duracion_ms)

        self.win.present()

    def _reportar_error_fatal(self, error: BaseException) -> None:
        """Presenta el fallo de arranque en un diálogo modal real (issue #201).

        La ventana principal no llegó a construirse, así que el modal necesita un
        padre: se presenta sobre una ventana mínima que repite el mensaje, para
        que el error siga visible si el compositor no muestra el modal.
        """
        detalle = f"{type(error).__name__}: {error}"
        self.error_arranque = error

        # stderr para el lanzamiento desde terminal; traza completa para el log.
        sys.stderr.write(
            f"[ODIN] WINDOW_INIT | ERROR | {detalle}\n"
            "Acción recomendada: revise log/odin.log e informe el error.\n"
        )
        sys.stderr.flush()
        if self.logger:
            self.logger.log("WINDOW_INIT", "ERROR", detalle)
        registro.exception("WINDOW_INIT fatal: la ventana no se pudo construir")

        ventana = Adw.ApplicationWindow(
            application=self, title="ODIN — error de arranque"
        )
        ventana.set_default_size(560, 320)
        ventana.set_content(
            Adw.StatusPage(
                icon_name="dialog-error-symbolic",
                title="No se pudo iniciar ODIN",
                description=detalle,
            )
        )
        self.ventana_error = ventana

        dialogo = Adw.AlertDialog.new("No se pudo iniciar ODIN", detalle)
        dialogo.add_response("cerrar", "Cerrar")
        dialogo.set_close_response("cerrar")
        dialogo.set_default_response("cerrar")
        dialogo.connect("response", self._al_cerrar_error_fatal)
        self.dialogo_error = dialogo

        ventana.present()
        dialogo.present(ventana)

    def _al_cerrar_error_fatal(
        self, _dialogo: Adw.AlertDialog, _respuesta: str
    ) -> None:
        """Cierra la app tras leer el fallo: no hay ventana principal que usar."""
        self.quit()


# Instanciar y ejecutar la aplicación solo al ejecutar el archivo directamente,
# para que `import odin.views.main_window` no lance la GUI.
if __name__ == "__main__":
    sys.exit(main(sys.argv))
