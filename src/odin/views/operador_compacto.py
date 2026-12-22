"""Ventana del Operador Compacto (Board 07, S6-S10).

Panel de métricas y controles en una vista compacta tipo operador.
Construido programáticamente con GTK4 / Libadwaita.
"""

from __future__ import annotations

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
gi.require_version('Gdk', '4.0')

from typing import Any, Sequence

from gi.repository import Adw, Gdk, Gio, GLib, Gtk

from odin.Ajustes.models import MedicionCirculo, MedicionTrazo


# Colores según design/system.md
COLOR_BG_BASE = (0.101961, 0.101961, 0.101961)  # #1a1a1a
COLOR_SURFACE = (0.180392, 0.180392, 0.180392)  # #2e2e2e
COLOR_ACCENT = (0.207843, 0.517647, 0.894118)  # #3584e4
COLOR_TEXT_PRIMARY = (1.0, 1.0, 1.0)  # #ffffff
COLOR_TEXT_SECONDARY = (0.603922, 0.603922, 0.603922)  # #9a9a9a


class OperadorCompacto(Adw.ApplicationWindow):
    """Ventana del Operador Compacto.

    Muestra 6 tarjetas de métricas y controles para procesamiento rápido.
    """

    def __init__(self, application: Gtk.Application | None = None, **kwargs: Any) -> None:
        super().__init__(application=application, **kwargs)
        self.set_title("ODIN — Operador Compacto")
        self.set_default_size(1320, 900)
        self.set_size_request(700, 700)

        # Referencias a la medición (se inicializan vacías)
        self.ultima_medicion: MedicionCirculo | MedicionTrazo | None = None
        self.ultima_procedencia = None
        # Lista de todas las mediciones (para multi-trazo, S3)
        self.ultimas_mediciones: Sequence[MedicionCirculo | MedicionTrazo] = []

        # Construir la UI
        self._construir_ui()

    def _construir_ui(self) -> None:
        """Construye toda la interfaz del operador compacto."""
        # === HEADER BAR (S6) ===
        header_bar = Adw.HeaderBar.new()
        header_bar.add_css_class('default')
        # NO usar self.set_titlebar() porque usamos ToolbarView

        # Título del header
        lbl_titulo = Gtk.Label(label="ODIN — Operador Compacto")
        lbl_titulo.get_style_context().add_class('heading')
        lbl_titulo.get_style_context().add_class('headline')
        lbl_titulo_css = b'''
            label {
                font-weight: 600;
                font-size: 18px;
            }
        '''
        lbl_titulo_provider = Gtk.CssProvider()
        lbl_titulo_provider.load_from_data(lbl_titulo_css)
        lbl_titulo.get_style_context().add_provider(
            lbl_titulo_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        header_bar.pack_start(lbl_titulo)

        # Botón "Volver a Original"
        btn_volver = Gtk.Button.new_with_label("Volver a Original")
        btn_volver.get_style_context().add_class('flat')
        btn_volver.set_margin_end(8)
        btn_volver.connect('clicked', self._on_volver_clicked)
        header_bar.pack_end(btn_volver)

        # Botón "Procesar" #3584e4
        self.btn_procesar = Gtk.Button.new_with_label("Procesar")
        self.btn_procesar.add_css_class('accent')
        btn_css = """
            button.accent {
                background-color: #3584e4;
                color: #ffffff;
            }
            button.accent:hover {
                background-color: #1c71d8;
            }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(btn_css.encode())
        self.btn_procesar.get_style_context().add_provider(
            provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        header_bar.pack_end(self.btn_procesar)

        # === MAIN LAYOUT ===
        # ToolbarView con header y footer
        toolbar_view = Adw.ToolbarView.new()
        toolbar_view.add_top_bar(header_bar)

        # Split view (métricas | controles)
        split_view = Adw.NavigationSplitView.new()
        split_view.set_min_sidebar_width(700)
        split_view.set_max_sidebar_width(720)

        # PANEL IZQUIERDO: Métricas Rápidas (S7)
        vbox_izquierdo = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        vbox_izquierdo.set_margin_start(16)
        vbox_izquierdo.set_margin_end(16)
        vbox_izquierdo.set_margin_top(16)
        vbox_izquierdo.set_margin_bottom(16)

        titulo_metricas = Gtk.Label(label="Métricas Rápidas")
        titulo_metricas_css = b'''
            label {
                font-size: 16px;
                font-weight: 600;
            }
        '''
        titulo_metricas_provider = Gtk.CssProvider()
        titulo_metricas_provider.load_from_data(titulo_metricas_css)
        titulo_metricas.get_style_context().add_provider(
            titulo_metricas_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        vbox_izquierdo.append(titulo_metricas)

        # Grid 2x3 de tarjetas
        grid_tarjetas = Gtk.Grid()
        grid_tarjetas.set_row_spacing(12)
        grid_tarjetas.set_column_spacing(12)

        # Tarjeta 1: GEOMETRÍA
        self.tarjeta_geometria = self._crear_tarjeta("GEOMETRÍA", "Recta (1.000)")
        grid_tarjetas.attach(self.tarjeta_geometria, 0, 0, 1, 1)

        # Tarjeta 2: ANCHO DE TRAZO
        self.tarjeta_ancho = self._crear_tarjeta("ANCHO DE TRAZO", "58.37 px")
        grid_tarjetas.attach(self.tarjeta_ancho, 1, 0, 1, 1)

        # Tarjeta 3: SEMIANCHURAS
        self.tarjeta_semianchuras = self._crear_tarjeta("SEMIANCHURAS", "0.77 / 0.78 px")
        grid_tarjetas.attach(self.tarjeta_semianchuras, 0, 1, 1, 1)

        # Tarjeta 4: CENTRO X / Y
        self.tarjeta_centro = self._crear_tarjeta("CENTRO X / Y", "320.4 / 240.1 px")
        grid_tarjetas.attach(self.tarjeta_centro, 1, 1, 1, 1)

        # Tarjeta 5: RADIO (LSC)
        self.tarjeta_radio = self._crear_tarjeta("RADIO (LSC)", "150.2 px")
        grid_tarjetas.attach(self.tarjeta_radio, 0, 2, 1, 1)

        # Tarjeta 6: RESIDUAL RMS
        self.tarjeta_residual = self._crear_tarjeta("RESIDUAL RMS", "0.042 px")
        grid_tarjetas.attach(self.tarjeta_residual, 1, 2, 1, 1)

        vbox_izquierdo.append(grid_tarjetas)

        # PANEL DERECHO: Controles (S8, S9)
        vbox_derecho = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        vbox_derecho.set_margin_start(16)
        vbox_derecho.set_margin_end(16)
        vbox_derecho.set_margin_top(16)
        vbox_derecho.set_margin_bottom(16)

        # Parámetros activos / Imagen / Área / Geometría como filas de texto
        self.lbl_param_imagen = Gtk.Label(label="Imagen: --")
        self.lbl_param_imagen.get_style_context().add_class('caption')
        vbox_derecho.append(self.lbl_param_imagen)

        self.lbl_param_area = Gtk.Label(label="Área: -- px²")
        self.lbl_param_area.get_style_context().add_class('caption')
        vbox_derecho.append(self.lbl_param_area)

        self.lbl_param_geometria = Gtk.Label(label="Geometría: Automático")
        self.lbl_param_geometria.get_style_context().add_class('caption')
        vbox_derecho.append(self.lbl_param_geometria)

        # Selector de archivo de entrada
        btn_seleccionar_img = Gtk.Button.new_with_label("Seleccionar Imagen")
        btn_seleccionar_img.add_css_class('suggested-action')
        btn_seleccionar_img.connect('clicked', self._on_seleccionar_imagen)
        vbox_derecho.append(btn_seleccionar_img)

        # Modo de recorte
        self.cmb_recorte = Adw.ComboRow.new()
        self.cmb_recorte.set_title("Modo recorte")
        self.cmb_recorte.set_selected(0)
        vbox_derecho.append(self.cmb_recorte)

        # Selector de modelo
        modelo_recorte = Gtk.StringList.new(["Imagen completa", "Recorte rectángulo"])
        self.cmb_recorte.set_model(modelo_recorte)

        # Sigma (σ) - entrada numérica
        adj_sigma = Gtk.Adjustment.new(3.0, 0.1, 10.0, 0.1, 1.0, 0.0)
        self.spin_sigma = Adw.SpinRow.new(adjustment=adj_sigma, climb_rate=0.1, digits=1)
        self.spin_sigma.set_title("σ (Sigma)")
        vbox_derecho.append(self.spin_sigma)

        # Diámetro - entrada con "Auto"
        adj_diametro = Gtk.Adjustment.new(0.0, 0.0, 20000.0, 1.0, 100.0, 0.0)
        self.spin_diametro = Adw.SpinRow.new(
            adjustment=adj_diametro, climb_rate=1.0, digits=1
        )
        self.spin_diametro.set_title("Diámetro (px)")
        btn_auto = Gtk.Button.new_with_label("Auto")
        btn_auto.add_css_class('flat')
        btn_auto.set_valign(Gtk.Align.CENTER)
        self.spin_diametro.add_suffix(btn_auto)
        vbox_derecho.append(self.spin_diametro)

        # Opciones avanzadas
        self.cmb_geometria = Adw.ComboRow.new()
        self.cmb_geometria.set_title("Geometría")
        self.cmb_geometria.set_selected(0)
        vbox_derecho.append(self.cmb_geometria)

        modelo_geometria = Gtk.StringList.new(["Automático", "Círculo", "Recta"])
        self.cmb_geometria.set_model(modelo_geometria)

        self.cmb_umbral = Adw.ComboRow.new()
        self.cmb_umbral.set_title("Umbral")
        self.cmb_umbral.set_selected(0)
        vbox_derecho.append(self.cmb_umbral)

        modelo_umbral = Gtk.StringList.new(["Otsu", "Rosin"])
        self.cmb_umbral.set_model(modelo_umbral)

        # Botones de acción
        hbox_botonera = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)

        self.btn_ejecutar = Gtk.Button.new_with_label("Ejecutar Pipeline")
        btn_css_accion = """
            button.suggested-action {
                background-color: #3584e4;
                color: #ffffff;
            }
            button.suggested-action:hover {
                background-color: #1c71d8;
            }
        """
        provider_accion = Gtk.CssProvider()
        provider_accion.load_from_data(btn_css_accion.encode())
        self.btn_ejecutar.get_style_context().add_provider(
            provider_accion, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        self.btn_ejecutar.connect('clicked', self._on_ejecutar_clicked)
        hbox_botonera.append(self.btn_ejecutar)

        btn_exportar = Gtk.Button.new_with_label("Exportar CSV")
        btn_exportar.add_css_class('flat')
        hbox_botonera.append(btn_exportar)

        btn_grafica = Gtk.Button.new_with_label("Guardar Gráfica")
        btn_grafica.add_css_class('flat')
        hbox_botonera.append(btn_grafica)

        vbox_derecho.append(hbox_botonera)

        pagina_izquierda = Adw.NavigationPage.new(vbox_izquierdo, "Métricas")
        pagina_derecha = Adw.NavigationPage.new(vbox_derecho, "Controles")

        split_view = Adw.NavigationSplitView.new()
        split_view.set_min_sidebar_width(700)
        split_view.set_max_sidebar_width(720)
        split_view.set_sidebar(sidebar=pagina_izquierda)
        split_view.set_content(content=pagina_derecha)

        toolbar_view.set_content(split_view)

        # === FOOTER (S10) ===
        footer = Adw.HeaderBar.new()
        footer.add_css_class('dark')

        lbl_estado = Gtk.Label(label="Estado: Listo")
        lbl_estado.get_style_context().add_class('caption')
        lbl_estado.set_margin_start(16)
        footer.pack_start(lbl_estado)

        # Atajos
        lbl_atajos = Gtk.Label(label="Ctrl+O: Abrir  |  Ctrl+R: Reiniciar")
        lbl_atajos.get_style_context().add_class('caption')
        lbl_atajos.set_margin_end(16)
        footer.pack_end(lbl_atajos)

        toolbar_view.add_bottom_bar(footer)

        self.set_content(toolbar_view)

    def _crear_tarjeta(self, titulo: str, valor: str) -> Gtk.Box:
        """Crea una tarjeta con título y valor (S7)."""
        tarjeta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        tarjeta.set_margin_start(8)
        tarjeta.set_margin_end(8)
        tarjeta.set_margin_top(8)
        tarjeta.set_margin_bottom(8)

        # Fondo #1a1a1a
        css = b"""
            box {
                background-color: #1a1a1a;
                border-radius: 8px;
                padding: 12px;
            }
        """
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        tarjeta.get_style_context().add_provider(
            provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        lbl_titulo = Gtk.Label(label=titulo)
        lbl_titulo_css = b'''
            label {
                font-weight: 600;
                font-size: 11px;
            }
        '''
        lbl_titulo_provider = Gtk.CssProvider()
        lbl_titulo_provider.load_from_data(lbl_titulo_css)
        lbl_titulo.get_style_context().add_provider(
            lbl_titulo_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        tarjeta.append(lbl_titulo)

        lbl_valor = Gtk.Label(label=valor)
        lbl_valor_css = b'''
            label {
                font-size: 13px;
            }
        '''
        lbl_valor_provider = Gtk.CssProvider()
        lbl_valor_provider.load_from_data(lbl_valor_css)
        lbl_valor.get_style_context().add_provider(
            lbl_valor_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )
        tarjeta.append(lbl_valor)

        # Guardar referencia al label del valor para actualizarlo después
        tarjeta.valor_label = lbl_valor

        return tarjeta

    def _actualizar_metricas(self) -> None:
        """Actualiza las tarjetas con los valores de la medición (o lista de trazos).

        S3: con N>1 trazos, geometría muestra 'Recta ×N' y métricas de la primera.
        """
        if self.ultima_medicion is None:
            return

        # Contar cuántos trazos hay (para mostrar 'Recta ×N')
        trazos = [
            pieza for pieza in (self.ultimas_mediciones or [self.ultima_medicion])
            if isinstance(pieza, MedicionTrazo)
        ]
        num_trazos = len(trazos) if trazos else 0

        m = self.ultima_medicion
        if isinstance(m, MedicionCirculo):
            # Círculos: sin cambio de comportamiento (S3)
            self.tarjeta_geometria.valor_label.set_text("Círculo")
            self.tarjeta_ancho.valor_label.set_text(f"{m.radio_ajustado * 2:.2f} px")
            self.tarjeta_radio.valor_label.set_text(f"{m.radio_ajustado:.2f} px")
            self.tarjeta_centro.valor_label.set_text(f"{m.centro[0]:.1f} / {m.centro[1]:.1f} px")
            self.tarjeta_residual.valor_label.set_text(f"{m.pv:.3f} px")
        else:  # MedicionTrazo
            # S3: si hay N>1 trazos, mostrar 'Recta ×N'
            if num_trazos > 1:
                self.tarjeta_geometria.valor_label.set_text(f"Recta ×{num_trazos}")
            else:
                self.tarjeta_geometria.valor_label.set_text("Recta")
            # Las tarjetas de ancho, centro y radio muestran los valores de la primera pieza
            self.tarjeta_ancho.valor_label.set_text(f"{m.ancho:.2f} px")
            self.tarjeta_residual.valor_label.set_text(f"--")
            self.tarjeta_centro.valor_label.set_text(f"{m.centro[0]:.1f} / {m.centro[1]:.1f} px")
            self.tarjeta_radio.valor_label.set_text(f"{m.ancho/2:.2f} px")

    # --- Handlers ---

    def _on_volver_clicked(self, boton: Gtk.Button) -> None:
        """Maneja el clic en 'Volver a Original'."""
        self.destroy()

    def _on_seleccionar_imagen(self, boton: Gtk.Button) -> None:
        """Abre el diálogo de selección de archivo."""
        dialogo = Gtk.FileDialog.new()
        dialogo.set_title("Selecciona la imagen")
        dialogo.open(self, None, self._on_imagen_seleccionada)

    def _on_imagen_seleccionada(self, dialogo: Gtk.FileDialog, respuesta: Gio.AsyncResult) -> None:
        """Maneja la imagen seleccionada."""
        try:
            archivo = dialogo.open_finish(respuesta)
        except GLib.Error:
            return
        if archivo is None:
            return
        self.lbl_param_imagen.set_text(f"Imagen: {archivo.get_basename()}")

    def _on_ejecutar_clicked(self, boton: Gtk.Button) -> None:
        """Maneja el clic en 'Ejecutar Pipeline'."""
        # TODO: cablear al controlador
        pass