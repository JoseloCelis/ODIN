"""Controlador principal de ODIN.

Orquestador de eventos y coordinación entre la vista y los módulos de
procesamiento. Contiene la lógica de negocio sin depender directamente de
widgets GTK.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import gi

gi.require_version('Gtk', '4.0')
gi.require_version('Adw', '1')
import numpy as np
from gi.repository import Gio, GLib, Gtk

from ..Procesamiento import (
    EvidenciaGeometria,
    Geometria,
    clasificar_geometria,
    elegir_umbral_trazos,
)
from ..Procesamiento import emparejar_orillas, asignar_puntos_a_orillas, picos_de_rho
from ..Ajustes import METODO_ROBUSTO, METODOS_AJUSTE, medir_trazo
from ..Ajustes.models import MedicionCirculo, MedicionTrazo, cobertura_angular
from ..utils.recorte import Recorte
from ..utils.tiempos import CronometroEtapas
from ..utils.salida_mediciones import (
    Procedencia,
    escribir_circulos_csv,
    escribir_circulos_xlsx,
    escribir_lineas_csv,
    escribir_lineas_xlsx,
    nombre_sugerido,
)
from ..views.pixbuf import matriz_a_pixbuf
from .plan_geometria import (
    GEOMETRIA_POR_OPCION,
    ORIGEN_AUTOMATICO,
    PlanGeometria,
    plan_de_etapas,
    puntos_de_borde,
)

if TYPE_CHECKING:
    from odin.bootstrap import BootstrapResult
    from odin.views.main_window import OdinMainWindow

# Convención de registro del proyecto: `logging.getLogger(__name__)`, igual que
# `utils/handleImage.py`. Las trazas van al registro configurado en `bootstrap.py`
# y no a stdout, que en una app GTK no tiene lector.
registro = logging.getLogger(__name__)


class EstadoDiametro:
    """Estado del campo de diámetro: lo detectado por el barrido vs lo que
    declaró el usuario.

    Mantener los dos valores separados evita el error sutil de R6.3: si el
    valor que precarga el barrido se tomara como un valor escrito a mano, la
    siguiente ejecución se volvería manual sin que nadie lo pidiera.
    """

    def __init__(self) -> None:
        self.detectado = None
        self.usuario = None

    def registrar_detectado(self, diametro: float) -> None:
        """Guarda lo que estimó el barrido. No cuenta como decisión del usuario.

        Ya no transporta ambigüedad (S15 de fase3-salida): con dos candidatos de
        radio casi iguales el controlador no mide, así que no queda un valor
        detectado que marcar como dudoso.
        """
        self.detectado = float(diametro)

    def olvidar_detectado(self) -> None:
        """Descarta la estimación del barrido. El valor del operador no se toca.

        Se usa cuando la corrida rechaza medir (S15): dejar el diámetro de la
        imagen anterior junto al error haría creer que describe esta toma.
        """
        self.detectado = None

    def declarar_usuario(self, diametro: float | None) -> float | None:
        """Marca un valor escrito a mano. `None` o <= 0 vuelve a automático."""
        if diametro is None or float(diametro) <= 0:
            self.usuario = None
        else:
            self.usuario = float(diametro)
        return self.usuario

    def volver_a_auto(self) -> None:
        self.usuario = None

    @property
    def es_manual(self) -> bool:
        return self.usuario is not None

    def diametro_para_procesar(self) -> float | None:
        return self.usuario

    def valor_visible(self) -> float:
        if self.es_manual:
            return self.usuario
        return self.detectado if self.detectado is not None else 0.0

    def texto_estado(self) -> str:
        if self.es_manual:
            return f"Manual: {self.usuario:.1f} px (se omite la estimación)"
        if self.detectado is None:
            return "Se estima al procesar"
        return f"Detectado: {self.detectado:.1f} px"


def resolver_radio(diametro_usuario: float | None, bordes: np.ndarray, r0: float, aprox_hough: Any,
                   cronometro: CronometroEtapas | None = None) -> tuple[float, int, float, str]:
    """Devuelve `(radio, pico, ambiguedad, origen)`.

    Un diámetro declarado por el usuario se usa tal cual y **omite** el
    barrido (spec hough-circles, R6.2). Sin diámetro, se estima en dos
    escalas (R3, R10).

    `aprox_hough` es el módulo `hough_circles` (cargado por el `ModuleLoader`
    del bootstrap bajo la clave `aproxHough`): se inyecta desde
    `bootstrap_result.modules.preprocesamiento` (spec odin-startup-structure)
    en lugar de que el controlador importe el módulo de algoritmo directamente.

    `cronometro` es opcional y sólo viaja hasta el barrido para que informe su
    desglose interno (`⑦.1`-`⑦.3`, #191): no cambia ninguna decisión ni el
    origen del radio.
    """
    if diametro_usuario is not None and float(diametro_usuario) > 0:
        return float(diametro_usuario) / 2.0, 0, 0.0, "usuario"

    radio, pico, ambiguedad = aprox_hough.estimar_radio_dominante(
        bordes, r0, cronometro=cronometro
    )
    return radio, pico, ambiguedad, "automatico"


class OdinController:
    """Orquestador de eventos de la ventana principal.

    Conecta las acciones de la UI con los módulos de procesamiento.
    No contiene lógica matemática ni renderizado de widgets.
    """

    # Estado de exportación (T4-T5). Se declara también en la clase, además
    # de fijarlo en `__init__`: `_tarea_pesada_computacional` lo consulta al
    # arrancar y los dobles de test construyen el controlador sin `__init__`.
    ultima_medicion: MedicionCirculo | MedicionTrazo | None = None
    ultimas_mediciones: list[MedicionCirculo | MedicionTrazo] = []
    ultima_procedencia: Procedencia | None = None
    # Método de la etapa ⑨ (issue #241): `robusto` es el oficial; `lsc` queda
    # seleccionable para comparar. Declarado en la clase para los dobles que
    # construyen el controlador sin `__init__`.
    metodo_ajuste_circulo: str = METODO_ROBUSTO

    def __init__(self, bootstrap_result: BootstrapResult, logger: Any, main_window: OdinMainWindow) -> None:
        self.bootstrap_result = bootstrap_result
        self.logger = logger
        self.main_window = main_window

        # Obtener módulos cargados vía bootstrap
        preproc = bootstrap_result.modules.preprocesamiento
        handle_mod = bootstrap_result.modules.handle

        # Asignar módulos como atributos para uso posterior
        self.kernelSeparable = preproc["kernelSeparable"]
        self.MagnitudGradiente = preproc["MagnitudGradiente"]
        self.NonMaxSup = preproc["NonMaxSup"]
        self.Otsu = preproc["Otsu"]
        self.DoubleTh = preproc["DoubleTh"]
        self.aproxHough = preproc["aproxHough"]
        self.circleFilter = preproc["circleFilter"]
        self.LSC = preproc["LSC"]
        self.AjusteCirculo = preproc["AjusteCirculo"]
        self.HoughLineas = preproc["HoughLineas"]
        self.LineaRobusta = preproc["LineaRobusta"]
        self.handle = handle_mod

        # Variables de control
        self.ruta_imagen = None
        self.image_loaded = None
        self.estado_diametro = EstadoDiametro()
        self._actualizando_diametro = False
        # Selector de geometría (T5): `None` es automático.
        self.geometria_seleccionada: Geometria | None = None
        # Selector del ajuste de círculo (⑨): `robusto` por defecto (#241).
        self.metodo_ajuste_circulo: str = METODO_ROBUSTO
        # Última medición realizada (T4-T5): para el export desde la UI.
        self.ultima_medicion: MedicionCirculo | MedicionTrazo | None = None
        # Todas las mediciones de la última corrida (#237): con la rama recta
        # puede haber N trazos; el círculo deja una sola pieza.
        self.ultimas_mediciones: list[MedicionCirculo | MedicionTrazo] = []
        self.ultima_procedencia: Procedencia | None = None
        # Recorte de la última corrida: la matriz procesada y su marco (#137).
        self.recorte_actual: Recorte | None = None

        # Timing para WINDOW_INIT
        self._t0_window = None
        self.sigma = None

    def registrar_acciones(self) -> None:
        """Registra las acciones lógicas de la ventana."""
        self.logger.set_application_name("ODIN")

        action_cargar = Gio.SimpleAction.new("cargar_imagen", None)
        action_cargar.connect("activate", self.on_open_dialog)
        self.main_window.add_action(action_cargar)

        action_operador = Gio.SimpleAction.new("operador_compacto", None)
        action_operador.connect("activate", self.on_operador_compacto)
        self.main_window.add_action(action_operador)

        action_about = Gio.SimpleAction.new("about", None)
        action_about.connect("activate", self.show_about)
        self.add_action(action_about)

    def show_about(self, action: Gio.SimpleAction, parameter: Any) -> None:
        """Muestra el diálogo 'Acerca de'."""
        self.main_window.show_about(action, parameter)

    def on_operador_compacto(self, action: Gio.SimpleAction, parameter: Any) -> None:
        """Abre la ventana del Operador Compacto (Board 07, S6-S10)."""
        from odin.views.operador_compacto import OperadorCompacto

        # Crear la ventana del operador compacto
        operador = OperadorCompacto(application=self.main_window.get_application())
        operador.ultima_medicion = self.ultima_medicion
        # La lista completa de la corrida (#237): con N trazos el panel muestra
        # «Recta ×N» y las métricas de la primera pieza.
        operador.ultimas_mediciones = list(self.ultimas_mediciones)
        operador.connect('destroy', self._on_operador_cerrado)
        operador.present()

    def _on_operador_cerrado(self, ventana: Any) -> None:
        """Callback cuando se cierra el operador compacto."""
        pass

    def on_open_dialog(self, button: Gtk.Button | None, *args: Any) -> None:
        """Abre el diálogo de selección de archivo."""
        fileDialog = Gtk.FileDialog.new()
        fileDialog.set_title("Selecciona la imagen")

        home_dir = str(self.bootstrap_result.env.base_path)

        if not os.path.exists(home_dir):
            home_dir = str(Path.home())

        if os.path.exists(home_dir):
            folder = Gio.File.new_for_path(home_dir)
            fileDialog.set_initial_folder(folder)

        filtros = Gio.ListStore.new(Gtk.FileFilter)
        filtro_img = Gtk.FileFilter()
        filtro_img.set_name("Imágenes (bmp, tiff, jpeg)")
        filtro_img.add_mime_type("image/bmp")
        filtro_img.add_mime_type("image/tiff")
        filtro_img.add_mime_type("image/jpeg")
        filtros.append(filtro_img)
        fileDialog.set_filters(filtros)

        fileDialog.open(self.main_window, None, self.on_file_opened_callback)

    def on_file_opened_callback(self, dialog: Gtk.FileDialog, response: Gio.AsyncResult) -> None:
        try:
            file = dialog.open_finish(response)
            if file:
                self.ruta_imagen = file.get_path()
                registro.info("Ruta del archivo: %s", file.get_path())
                # La medición anterior pertenecía a otra imagen: sin medición
                # para esta, el ítem de export queda insensible (S10).
                self._olvidar_medicion()
                # El marco del recorte también describe la imagen anterior:
                # sin él, la siguiente corrida sin arrastre mide la imagen
                # completa (S3). El ROI del visor lo limpia `cargar_imagen`.
                self.recorte_actual = None
                self.main_window._actualizar_export_sensible()
                # La geometría no se pega entre imágenes: cada archivo se abre
                # en «Automático» a menos que el operador elija otra para esta
                # toma. Sin esto, una «recta» fijada en una toma de líneas
                # mediría `img200.bmp` (círculos) como recta en silencio.
                self.geometria_seleccionada = None
                registro.info(
                    "geometria_seleccionada resetada a Automático al abrir %s",
                    file.get_path(),
                )
                self.main_window._reset_selecto_geometria()
                is_error, message, self.image_loaded = self.handle.load_GrayImage(
                    self, self.ruta_imagen
                )
                self.main_window.image_loaded = self.image_loaded
                pixbuff = matriz_a_pixbuf(self.image_loaded)
                self.main_window.mostrar_alerta("Mensaje Imagen", message, is_error)
                if hasattr(self.main_window.image_container, "cargar_imagen"):
                    self.main_window.image_container.cargar_imagen(pixbuff)
                else:
                    self.main_window.image_container.set_filename(
                        self.ruta_imagen
                    )
        except GLib.Error as error:
            registro.error("Error al abrir el archivo: %s", error.message)

    def on_process_clicked(self, button: Gtk.Button) -> None:
        if self.ruta_imagen:
            self.main_window.mostrar_alerta(
                "Procesando", "Iniciando el cálculo de bordes...", es_error=False
            )

            recorte = self.handle.recortar_imagen(self.main_window)
            if recorte is None:
                self.main_window.mostrar_alerta(
                    "Error", "No se pudo obtener la imagen para procesar.", es_error=True
                )
                return
            # El marco viaja con la matriz: la corrida los guarda juntos, así el
            # desplazamiento no puede quedar descolgado de la imagen medida.
            self.recorte_actual = recorte
            self.current_image = recorte.matriz

            # S1: cada corrida arranca sin el aviso de la anterior. Se hace
            # acá, en el hilo principal, al inicio real de la corrida.
            if hasattr(self.main_window, "ocultar_aviso_sin_medicion"):
                self.main_window.ocultar_aviso_sin_medicion()

            hilo_matematico = threading.Thread(
                target=self._tarea_pesada_computacional
            )
            hilo_matematico.start()

    def mostrar_alerta(self, titulo: str, mensaje: str, es_error: bool = True) -> None:
        """Muestra una alerta en la ventana principal."""
        self.main_window.mostrar_alerta(titulo, mensaje, es_error)

    def _tarea_pesada_computacional(self) -> None:
        """Ejecuta la matemática pesada en un hilo de fondo."""
        # La medición de la corrida anterior describe la pantalla que esta
        # corrida va a reemplazar: si no llega a medir —fallo reportado,
        # geometría indeterminada, trazo sin orillas medibles— no queda nada
        # viejo exportable y el ítem vuelve a insensible (S10, R4). Sólo se
        # despacha la sensibilidad si había algo que olvidar, y siempre por
        # `GLib.idle_add` porque esto corre en el hilo de fondo (§6.3).
        if self.ultima_medicion is not None or self.ultima_procedencia is not None:
            self._olvidar_medicion()
            GLib.idle_add(self.main_window._actualizar_export_sensible)
        GLib.idle_add(self.actualizar_estado_linea)

        # #184: la corrida mide cada etapa y publica el informe al cerrar,
        # también cuando falla. Sin medición, cualquier afirmación de
        # rendimiento es una suposición.
        cronometro = CronometroEtapas()
        # (GIL, hilo de GTK). La CPU del proceso dice si el tiempo se
        # consumió calculando o esperando; sin el par, "tardó 6 min" no
        # distingue lentitud de un cuelgue distribuido.
        cpu_inicio = time.process_time()
        # #184: el total es tiempo de pared y por eso puede incluir espera
        try:
            registro.debug("Hilo secundario: Iniciando convoluciones...")
            resultadosProcesamiento = {}
            resultadosProcesamiento["inicial"] = matriz_a_pixbuf(
                self.current_image
            )
            with cronometro.etapa("① DerivGauss"):
                Gx, Gy = self.kernelSeparable.DerivGauss(
                    self.current_image, self.main_window.sigma
                )
            with cronometro.etapa("② MagFase"):
                MG, Tetha = self.MagnitudGradiente.MagFase(Gx, Gy)
            with cronometro.etapa("③ LinearInterpolation"):
                GNMaxS = self.NonMaxSup.LinearInterpolation(MG, Gx, Gy, Tetha)
            with cronometro.etapa("④ Otsu"):
                uOtsu, uRosin = self.Otsu.umbralRosinYOtsu(GNMaxS, histo=True)
                uTrazos, _metodoUmbral = elegir_umbral_trazos(uOtsu, uRosin)
            with cronometro.etapa("⑤ DobleThreshold"):
                HighE, LowE = self.NonMaxSup.DobleThreshold(GNMaxS, uOtsu)
            with cronometro.etapa("⑥ Histéresis"):
                DetectedEdges = self.DoubleTh.EdgeTrack_Hyst(HighE, LowE)
            registro.info(
                "Bordes: %d fuertes, %d débiles, %d tras histéresis",
                int(np.sum(HighE > 0)),
                int(np.sum(LowE > 0)),
                int(np.sum(DetectedEdges > 0)),
            )

            resultadosProcesamiento["gx"] = matriz_a_pixbuf(Gx)
            resultadosProcesamiento["gy"] = matriz_a_pixbuf(Gy)
            resultadosProcesamiento["mag"] = matriz_a_pixbuf(MG)
            resultadosProcesamiento["maximos"] = matriz_a_pixbuf(
                GNMaxS
            )
            resultadosProcesamiento["bordesdebiles"] = matriz_a_pixbuf(
                LowE
            )
            resultadosProcesamiento["bordesfuertes"] = matriz_a_pixbuf(
                HighE
            )
            resultadosProcesamiento["bordes"] = matriz_a_pixbuf(
                DetectedEdges
            )

            # El hilo de fondo no toca GTK: entrega los pixbufs y la vista
            # renderiza en el hilo principal (AGENTS.md §6.3 y §4).
            GLib.idle_add(
                self.main_window.mostrar_resultados, resultadosProcesamiento
            )

            with cronometro.etapa("Clasificación de geometría"):
                puntos_borde = puntos_de_borde(DetectedEdges)
                plan, _evidencia = self._decidir_plan(puntos_borde)
            registro.info("Geometría: %s", plan.detalle)

            # Criterio 3: sin decisión el pipeline se detiene mostrando ambos
            # candidatos con la confianza y la evidencia numérica.
            if plan.geometria is None:
                # S3: la bitácora conserva el punto exacto donde se corta la
                # corrida; el aviso visible es un banner no modal (S1, S2).
                registro.info(
                    "Sin decisión automática: pipeline detenido sin medición"
                )
                GLib.idle_add(
                    self._mostrar_geometria_indeterminada, plan.detalle
                )
                if hasattr(self.main_window, "mostrar_aviso_sin_medicion"):
                    GLib.idle_add(
                        self.main_window.mostrar_aviso_sin_medicion,
                        plan.detalle,
                    )
                GLib.idle_add(self.main_window.btn_procesar.set_sensitive, True)
                return

            if plan.origen == ORIGEN_AUTOMATICO:
                GLib.idle_add(self._mostrar_geometria_propuesta, plan.detalle)

            # Criterio 4: las dos geometrías son ramas del mismo selector.
            if plan.geometria is Geometria.CIRCULO:
                completado = self._rama_circulo(
                    DetectedEdges, plan, cronometro, puntos_borde
                )
            else:
                completado = self._rama_recta(
                    DetectedEdges,
                    Gx,
                    Gy,
                    MG,
                    puntos_borde,
                    plan,
                    cronometro,
                    GNMaxS=GNMaxS,
                    umbral_trazo=uTrazos,
                )

            if completado:
                GLib.idle_add(self.main_window.finalizar_proceso_exitoso)

        except (ValueError, GLib.Error) as e:
            GLib.idle_add(
                self.main_window.mostrar_alerta,
                "No se pudo procesar la imagen",
                str(e),
                True,
            )
            GLib.idle_add(self.main_window.btn_procesar.set_sensitive, True)
        finally:
            registro.info(
                "CPU del proceso en la corrida: %.2f s",
                time.process_time() - cpu_inicio,
            )
            registro.info(cronometro.resumen())

    def establecer_geometria(self, indice: int) -> None:
        """Fija la geometría a medir desde el selector de la vista.

        `indice` es la posición en `OPCIONES_GEOMETRIA`; `None` (automático)
        deja la decisión al clasificador.
        """
        self.geometria_seleccionada = GEOMETRIA_POR_OPCION[indice]

    def establecer_metodo_ajuste(self, metodo: str) -> None:
        """Elige el método de ajuste de la etapa ⑨ (`robusto` por defecto).

        La rama del círculo lee `self.metodo_ajuste_circulo` en cada corrida,
        así que cambiar de método no toca las etapas ⑦→⑧; `lsc` sigue
        disponible para comparar contra el oficial (#241).

        Raises:
            ValueError: si `metodo` no es uno de `METODOS_AJUSTE`.
        """
        if metodo not in METODOS_AJUSTE:
            disponibles = ", ".join(METODOS_AJUSTE)
            raise ValueError(
                f"método de ajuste de círculo desconocido: {metodo!r}; "
                f"disponibles: {disponibles}"
            )
        self.metodo_ajuste_circulo = metodo

    def _decidir_plan(
        self, puntos_borde: np.ndarray
    ) -> tuple[PlanGeometria, EvidenciaGeometria | None]:
        """Decide la geometría: la fija el operador o la propone el clasificador.

        En automático se consulta `clasificar_geometria` sobre los puntos de
        borde ya detectados (etapas ①–⑥) y la propuesta se usa solo si el
        clasificador decidió (criterio 2).
        """
        if self.geometria_seleccionada is not None:
            return plan_de_etapas(self.geometria_seleccionada), None
        evidencia = clasificar_geometria(puntos_borde)
        return plan_de_etapas(None, evidencia), evidencia

    def _mostrar_geometria_propuesta(self, detalle: str) -> bool:
        """Corre en el hilo principal, vía GLib.idle_add."""
        self.main_window.row_geometria.set_subtitle(detalle)
        return False

    def _mostrar_geometria_indeterminada(self, detalle: str) -> bool:
        """Corre en el hilo principal, vía GLib.idle_add."""
        self.main_window.row_geometria.set_subtitle(detalle)
        return False

    def _mostrar_recta_resultado(self, r: float, puntos: int) -> bool:
        """Corre en el hilo principal, vía GLib.idle_add."""
        self.main_window.row_geometria.set_subtitle(
            f"recta ajustada con {puntos} puntos; dispersión {r:.3f}px"
        )
        return False

    def _mostrar_trazo_resultado(self, ancho: float, centro: np.ndarray) -> bool:
        """Corre en el hilo principal, vía GLib.idle_add."""
        rho_centro = centro[0] * centro[3] - centro[1] * centro[2]
        theta_centro = np.arctan2(-centro[2], centro[3])
        self.main_window.row_geometria.set_subtitle(
            f"trazo: ancho {ancho:.2f}px; centro rho {rho_centro:.1f}px theta {theta_centro:.3f}rad"
        )
        return False

    def _mostrar_trazos_resultado(self, mediciones: list[MedicionTrazo]) -> bool:
        """Subtitulo con todos los trazos de la corrida (#237), vía GLib.idle_add."""
        if len(mediciones) == 1:
            return self._mostrar_trazo_resultado(
                mediciones[0].ancho, mediciones[0].centro
            )
        partes = []
        for medicion in mediciones:
            rho_centro = (
                medicion.centro[0] * medicion.centro[3]
                - medicion.centro[1] * medicion.centro[2]
            )
            partes.append(
                f"ancho {medicion.ancho:.2f}px rho {rho_centro:.1f}px"
            )
        self.main_window.row_geometria.set_subtitle(
            f"trazos: {len(mediciones)}; " + "; ".join(partes)
        )
        return False

    def _reportar_fallo(self, plan: PlanGeometria, motivo: str) -> None:
        """Detiene el pipeline mostrando el motivo y la evidencia (criterio 3)."""
        # S3: el motivo del fallo queda en la bitácora aunque el diálogo se
        # cierre; se registra antes del despacho al hilo principal.
        registro.warning("Falla de rama: %s", motivo)
        GLib.idle_add(
            self.main_window.mostrar_alerta,
            "No se pudo procesar la imagen",
            f"{motivo}. {plan.detalle}",
            True,
        )
        GLib.idle_add(self.main_window.btn_procesar.set_sensitive, True)

    def _rama_circulo(
        self,
        DetectedEdges: np.ndarray,
        plan: PlanGeometria,
        cronometro: CronometroEtapas | None = None,
        puntos_borde: np.ndarray | None = None,
    ) -> bool:
        """Etapas ⑦→⑧→⑨: centro aproximado, anillo y ajuste de círculo.

        `puntos_borde` son todos los bordes del recorte; el ajuste robusto de
        la etapa ⑨ los necesita para podar. La corrida ya los calculó para el
        clasificador y los pasa; si faltan, se recomputan aquí.
        """
        cronometro = cronometro or CronometroEtapas()
        if puntos_borde is None:
            puntos_borde = puntos_de_borde(DetectedEdges)
        alto, ancho = DetectedEdges.shape[:2]
        r0 = min(alto, ancho) / 2
        with cronometro.etapa("⑦ Barrido de radio"):
            radio, pico, ambiguedad, origen = resolver_radio(
                self.estado_diametro.diametro_para_procesar(),
                DetectedEdges,
                r0,
                self.aproxHough,
                cronometro,
            )
        if radio <= 0:
            self._reportar_fallo(
                plan, "No se pudo estimar el radio del círculo en el recorte."
            )
            return False

        if origen == "automatico" and (ambiguedad >= self.aproxHough.UMBRAL_AMBIGUEDAD):
            # S15: con dos candidatos de radio casi iguales no hay un radio
            # dominante. Antes se avisaba en la UI y se medía igual, y eso
            # produjo un radio espurio de 151,5 px sobre un arco cuyo perfil
            # radial es plano (medido en `1.575_9`). Mejor no medir que medir
            # mal: el diámetro declarado por el operador sigue disponible y no
            # pasa por esta estimación.
            self._reportar_fallo(
                plan,
                "No se puede medir el círculo: hay dos radios candidatos casi "
                f"iguales (ambigüedad {ambiguedad:.2f}, máximo "
                f"{self.aproxHough.UMBRAL_AMBIGUEDAD:.2f}), así que no hay un "
                "radio dominante. Declare el diámetro a mano si lo conoce.",
            )
            GLib.idle_add(self._actualizar_diametro_detectado, None)
            return False

        if origen == "automatico":
            GLib.idle_add(self._actualizar_diametro_detectado, 2 * radio)

        with cronometro.etapa("⑦ Acumulador de centros"):
            xRecortada, yRecortada, _n, accumulador = (
                self.aproxHough.hough_circles_vectorizado(DetectedEdges, radio, 0.8)
            )
            centro = self.aproxHough.mejor_centro(
                xRecortada, yRecortada, accumulador
            )
        if centro is None:
            self._reportar_fallo(
                plan, "La transformada de Hough no encontró centros."
            )
            return False

        registro.info(
            "Radio %.1f px (diámetro %.1f) [%s], pico %s, ambiguedad %.2f",
            radio,
            2 * radio,
            origen,
            pico,
            ambiguedad,
        )

        with cronometro.etapa("⑧ Anillo"):
            puntosFiltrados = self.circleFilter.find_circle(
                DetectedEdges, radio, (centro[0], centro[1])
            )

            # Etapa 8: la selección tiene que RODEAR el círculo.
            anillo_ok, motivo = self.circleFilter.validar_anillo(
                puntosFiltrados, (centro[0], centro[1])
            )
            if not anillo_ok:
                self._reportar_fallo(
                    plan, f"No se puede medir el círculo: {motivo}"
                )
                return False

        with cronometro.etapa("⑨ Ajuste de círculo"):
            # El método es seleccionable (issue #241): `robusto` por defecto,
            # `lsc` disponible para comparar. El anillo (⑧) aporta el
            # subconjunto inicial y todos los bordes alimentan la poda.
            ajuste = self.AjusteCirculo.ajustar_circulo(
                self.metodo_ajuste_circulo, puntosFiltrados, puntos_borde
            )
            x = float(ajuste.centro_x)
            y = float(ajuste.centro_y)
            radio_ajustado = float(ajuste.radio)
            pv = float(ajuste.pv)

            # T5: ya no descartamos el radio ajustado ni el pv. La cobertura se
            # calcula con el centro del ajuste —el que se guarda— y con los
            # puntos todavía en el marco del recorte: describe el círculo
            # reportado, no el ancla de Hough con el que se buscó (S4).
            cobertura, hueco = cobertura_angular(puntosFiltrados, (x, y))

        # La medición se guarda en el marco de la imagen completa: centro y
        # puntos se trasladan juntos para que `MedicionCirculo` quede
        # autoconsistente.
        desplazamiento = self._desplazamiento_recorte()
        medicion = MedicionCirculo(
            centro=np.array([x, y]) + desplazamiento,
            radio_ajustado=float(radio_ajustado),
            radio_hough=float(radio),
            pv=float(pv),
            cobertura=cobertura,
            hueco_deg=hueco,
            puntos=puntosFiltrados + desplazamiento,
        )

        self._guardar_medicion(medicion, plan)
        return True

    def _desplazamiento_recorte(self) -> np.ndarray:
        """Desplazamiento del marco del recorte al de la imagen completa.

        `recortar_imagen` devuelve la matriz junto con su `origen`, y la corrida
        los guarda juntos en `recorte_actual` (#137): con recorte el origen es
        la esquina del recorte y, con la imagen completa, es cero. Sin corrida
        previa todavía no hay marco, así que el desplazamiento es cero.

        Es la única definición del marco y la comparten las ramas de círculo y
        de recta.
        """
        if self.recorte_actual is None:
            return np.array([0.0, 0.0], dtype=float)
        return self.recorte_actual.desplazamiento

    def _trasladar_trazo_a_imagen_completa(
        self, medicion: MedicionTrazo
    ) -> MedicionTrazo:
        """Devuelve el trazo medido en el marco de la imagen completa (S14).

        `medir_trazo` trabaja en el marco del recorte: `puntos_borde`, `Gx`,
        `Gy` y `DetectedEdges` salen de `current_image`, que es la matriz
        recortada. Como en la rama del círculo, centro y puntos se trasladan
        juntos con el desplazamiento del recorte, de modo que ambas
        geometrías describen las coordenadas del operador. Sin recorte el
        desplazamiento es nulo y se devuelve la misma medición, sin copia.
        """
        desplazamiento = self._desplazamiento_recorte()
        if not np.any(desplazamiento):
            return medicion
        salto = np.array(
            [desplazamiento[0], desplazamiento[1], 0.0, 0.0], dtype=float
        )
        return MedicionTrazo(
            linea_a=medicion.linea_a + salto,
            linea_b=medicion.linea_b + salto,
            ancho=medicion.ancho,
            # La traslación mueve coordenadas, no la procedencia del ancho.
            definicion=medicion.definicion,
            centro=medicion.centro + salto,
            puntos_a=medicion.puntos_a + desplazamiento,
            puntos_b=medicion.puntos_b + desplazamiento,
        )

    def _rama_recta(
        self,
        DetectedEdges: np.ndarray,
        Gx: np.ndarray,
        Gy: np.ndarray,
        MG: np.ndarray,  # Magnitud del gradiente
        puntos_borde: np.ndarray,
        plan: PlanGeometria,
        cronometro: CronometroEtapas | None = None,
        GNMaxS: np.ndarray | None = None,
        umbral_trazo: float | None = None,
    ) -> bool:
        """Etapas ⑩→⑪: Hough de rectas y ajuste robusto."""
        cronometro = cronometro or CronometroEtapas()
        # Magnitud/NMS en ⑩–⑪: los puntos fuertes (GNMaxS >= umbral elegido)
        # conservan su magnitud como peso de voto. En Excell Med1-7 el umbral
        # automático es Rosin (0.1357) y descarta la cola de gradiente débil que
        # inventaba picos de 5.9–8.7 px; la fusión por histéresis une los
        # subpicos de una misma orilla. Sin máscara fuerte se conserva el camino
        # histórico (y sus dobles de prueba).
        pesos_trazo: np.ndarray | None = None
        fusionar = False
        if GNMaxS is not None and umbral_trazo is not None:
            maximo_s = np.asarray(GNMaxS)
            bordes = np.asarray(DetectedEdges)
            mascara_fuerte = (bordes > 0) & (maximo_s >= float(umbral_trazo))
            if np.any(mascara_fuerte):
                puntos_fuertes = puntos_de_borde(mascara_fuerte)
                ys_fuertes = puntos_fuertes[:, 1].astype(int)
                xs_fuertes = puntos_fuertes[:, 0].astype(int)
                pesos_trazo = maximo_s[ys_fuertes, xs_fuertes].astype(float)
                puntos_borde = puntos_fuertes
                fusionar = True

        with cronometro.etapa("⑩ Hough de rectas"):
            if pesos_trazo is None:
                direcciones = self.HoughLineas.direcciones_candidatas(
                    puntos_borde, DetectedEdges
                )
            else:
                direcciones = self.HoughLineas.direcciones_candidatas(
                    puntos_borde, DetectedEdges, pesos=pesos_trazo
                )
        if not direcciones:
            self._reportar_fallo(
                plan, "La transformada de Hough no encontró rectas candidatas."
            )
            return False

        rho, theta, conteo, masa, desviacion = direcciones[0]

        # Medir trazo grueso (T3): las orillas del trazo son dos picos casi
        # paralelos de Hough; se mide solo entre los puntos de ese par.
        gx = Gx[puntos_borde[:, 1].astype(int), puntos_borde[:, 0].astype(int)]
        gy = Gy[puntos_borde[:, 1].astype(int), puntos_borde[:, 0].astype(int)]
        from odin.Ajustes import refinar_bordes_subpixel
        with cronometro.etapa("⑪ Refinado subpíxel"):
            puntos_refinados = refinar_bordes_subpixel(puntos_borde, gx, gy, MG)

        puntos_para_medir = puntos_refinados
        gx_para_medir = gx
        gy_para_medir = gy
        theta_para_medir = theta
        # Sin par de orillas no hay perfil que medir: `medir_trazo` se queda con
        # su separación por gradiente.
        from ..Procesamiento import mejor_direccion_trazos

        # La dirección del trazo no siempre es la estructura dominante del Hough:
        # en Imag0000.bmp los bordes horizontales de la escena superan en masa a
        # las orillas verticales del trazo. Se prueban las direcciones candidatas
        # por masa y gana la cuyo trazo tiene mayor contraste contra el fondo; de
        # esa dirección se conservan todos los pares (uno por trazo, #237).
        elegido: tuple | None = None
        with cronometro.etapa("⑪ Perfil de orillas"):
            for _, theta_d, _, _, _ in direcciones:
                if fusionar:
                    rhos_picos, conteos_picos, semianchuras = picos_de_rho(
                        puntos_borde,
                        theta_d,
                        pesos=pesos_trazo,
                        fusionar=True,
                    )
                else:
                    rhos_picos, conteos_picos, semianchuras = picos_de_rho(
                        puntos_borde, theta_d
                    )
                thetas_picos = np.full(rhos_picos.shape, theta_d)
                pares = emparejar_orillas(rhos_picos, thetas_picos, conteos_picos)
                if pares and elegido is None:
                    elegido = (theta_d, rhos_picos, thetas_picos, conteos_picos, semianchuras, [pares[0]])

        with cronometro.etapa("⑪ Selección de trazo por contraste"):
            if fusionar:
                mejor = mejor_direccion_trazos(
                    self.current_image,
                    puntos_refinados,
                    direcciones,
                    pesos=pesos_trazo,
                    fusionar=True,
                    max_separacion=float(
                        np.hypot(*self.current_image.shape)
                    ),
                )
            else:
                mejor = mejor_direccion_trazos(
                    self.current_image, puntos_refinados, direcciones
                )
        if mejor is not None:
            theta, rhos_picos, thetas_picos, conteos_picos, semianchuras, pares_elegidos, _contraste = mejor
            elegido = (theta, rhos_picos, thetas_picos, conteos_picos, semianchuras, pares_elegidos)

        pares_medir: list[tuple[int, int]] = []
        if elegido is not None:
            theta, rhos_picos, thetas_picos, conteos_picos, semianchuras, pares_sel = elegido
            pares_medir = list(pares_sel) if isinstance(pares_sel, list) else [pares_sel]
            theta_para_medir = theta

        # Un trazo por par: cada par tiene sus propias orillas y su propio perfil.
        mediciones: list[MedicionTrazo] = []
        if pares_medir:
            with cronometro.etapa("⑪ Asignación de puntos a orillas"):
                conjuntos: list[tuple[tuple[int, int], np.ndarray]] = []
                for par in pares_medir:
                    mascara_a, mascara_b = asignar_puntos_a_orillas(
                        puntos_refinados, rhos_picos, thetas_picos, par, semianchuras
                    )
                    # Ambas orillas del mismo trazo alimentan la medición.
                    # `medir_trazo` recibe los dos rhos: separa por orilla más
                    # cercana y mide el ancho sobre el perfil a media altura del
                    # contraste local (#208).
                    mascara_par = mascara_a | mascara_b
                    if np.count_nonzero(mascara_par) >= 2:
                        conjuntos.append((par, mascara_par))
            with cronometro.etapa("⑪ Medición del trazo"):
                for par, mascara_par in conjuntos:
                    rhos_par = tuple(sorted((
                        float(rhos_picos[par[0]]),
                        float(rhos_picos[par[1]]),
                    )))
                    medicion = medir_trazo(
                        puntos_refinados[mascara_par],
                        gx[mascara_par],
                        gy[mascara_par],
                        theta,
                        rhos=rhos_par,
                        imagen=self.current_image,
                    )
                    if medicion is not None:
                        mediciones.append(medicion)
        else:
            with cronometro.etapa("⑪ Medición del trazo"):
                medicion = medir_trazo(
                    puntos_para_medir,
                    gx_para_medir,
                    gy_para_medir,
                    theta_para_medir,
                    rhos=None,
                    imagen=None,
                )
                if medicion is not None:
                    mediciones.append(medicion)

        if mediciones:
            # En el marco de la imagen completa, como el círculo (S4): el
            # subtítulo del resultado y el archivo exportado dicen lo mismo.
            mediciones = [
                self._trasladar_trazo_a_imagen_completa(m) for m in mediciones
            ]
            for medicion in mediciones:
                registro.info(
                    "Trazo: ancho %.2f px; centro rho %.1f px theta %.3f rad",
                    medicion.ancho,
                    medicion.centro[0] * medicion.centro[3]
                    - medicion.centro[1] * medicion.centro[2],
                    float(np.arctan2(-medicion.centro[2], medicion.centro[3])),
                )
            if len(mediciones) == 1:
                GLib.idle_add(
                    self._mostrar_trazo_resultado,
                    mediciones[0].ancho,
                    mediciones[0].centro,
                )
            else:
                GLib.idle_add(self._mostrar_trazos_resultado, mediciones)
            self._guardar_medicion(mediciones, plan)
            return True

        # Fallback: ajuste de una sola recta
        param_inicial = self.LineaRobusta.euc_space(rho, theta)
        try:
            with cronometro.etapa("⑪ Recta robusta (fallback)"):
                param_final, r, sobrevivientes = self.LineaRobusta.linea_robusta(
                    puntos_borde, param_inicial
                )
        except ValueError as error:
            self._reportar_fallo(plan, f"No se pudo ajustar la recta: {error}")
            return False

        registro.info(
            "Recta rho %.1f px, theta %.3f rad [%s picos, masa %s, desviación %.2f px]; "
            "dirección (%.3f, %.3f), %d puntos, dispersión %.3f px",
            rho,
            theta,
            conteo,
            masa,
            desviacion,
            param_final[2],
            param_final[3],
            int(sobrevivientes.shape[0]),
            r,
        )
        GLib.idle_add(
            self._mostrar_recta_resultado, r, int(sobrevivientes.shape[0])
        )

        # La única construcción de `MedicionTrazo` del repo es `medir_trazo`:
        # el fallback la reintenta con los puntos que sobrevivieron al ajuste
        # robusto. Si el trazo no tiene dos orillas medibles no hay medición y
        # el ítem de export queda insensible (S10): no se inventa una orilla
        # para llenar el archivo.
        gx_sobrevivientes = Gx[
            sobrevivientes[:, 1].astype(int), sobrevivientes[:, 0].astype(int)
        ]
        gy_sobrevivientes = Gy[
            sobrevivientes[:, 1].astype(int), sobrevivientes[:, 0].astype(int)
        ]
        medicion_fallback = medir_trazo(
            sobrevivientes, gx_sobrevivientes, gy_sobrevivientes, theta
        )
        if medicion_fallback is not None:
            # Mismo marco de imagen completa que la rama del trazo (S4).
            medicion_fallback = self._trasladar_trazo_a_imagen_completa(
                medicion_fallback
            )
            registro.info(
                "Trazo (fallback): ancho %.2f px; centro rho %.1f px",
                medicion_fallback.ancho,
                medicion_fallback.centro[0] * medicion_fallback.centro[3]
                - medicion_fallback.centro[1] * medicion_fallback.centro[2],
            )
            GLib.idle_add(
                self._mostrar_trazo_resultado,
                medicion_fallback.ancho,
                medicion_fallback.centro,
            )
            self._guardar_medicion(medicion_fallback, plan)

        return True

    def _actualizar_diametro_detectado(self, diametro: float | None) -> bool:
        """Actualiza el diámetro detectado en la UI.

        Corre en el hilo principal, vía GLib.idle_add.
        - diametro > 0: registra la nueva estimación del barrido.
        - diametro is None o <= 0: olvida la estimación (corrida sin medir).
        En ambos casos, si no es manual, escribe el valor visible y actualiza el subtitle.
        """
        if diametro is not None and diametro > 0:
            self.estado_diametro.registrar_detectado(diametro)
        else:
            self.estado_diametro.olvidar_detectado()

        if not self.estado_diametro.es_manual:
            self._escribir_campo_diametro(
                self.estado_diametro.valor_visible()
            )
        self.main_window.row_diametro.set_subtitle(
            self.estado_diametro.texto_estado()
        )
        return False

    def _escribir_campo_diametro(self, valor: float) -> None:
        """Escribe el campo sin que cuente como cambio del usuario (R6.3)."""
        self._actualizando_diametro = True
        self.main_window.row_diametro.get_adjustment().set_value(valor)
        self._actualizando_diametro = False

    def _olvidar_medicion(self) -> None:
        """Vacía la medición guardada: ya no describe lo que está en pantalla.

        Lo comparten la carga de otra imagen (hilo principal) y el inicio de
        una corrida de proceso (hilo de fondo); quien lo llama despacha
        después la sensibilidad del ítem por el hilo que le corresponde
        (AGENTS.md §6.3).
        """
        self.ultima_medicion = None
        self.ultimas_mediciones = []
        self.ultima_procedencia = None

    def _guardar_medicion(
        self,
        medicion: MedicionCirculo | MedicionTrazo | list[MedicionTrazo],
        plan: PlanGeometria,
    ) -> None:
        """Guarda la medición (o las N mediciones) tipada con su procedencia (T5/#237).

        La geometría ya está decidida en `plan` (S9): se registra esa
        procedencia, sin volver a clasificar al exportar. La sensibilidad del
        ítem se despacha al hilo principal con `GLib.idle_add` porque este
        código corre en el hilo de fondo (§6.3).
        """
        if isinstance(medicion, list):
            mediciones: list[MedicionCirculo | MedicionTrazo] = list(medicion)
        else:
            mediciones = [medicion]
        self.ultimas_mediciones = mediciones
        self.ultima_medicion = mediciones[0] if mediciones else None
        self.ultima_procedencia = Procedencia(
            imagen=Path(self.ruta_imagen).name,
            fecha_hora=datetime.now().isoformat(timespec="seconds"),
            origen=plan.origen,
            confianza=plan.confianza,
        )
        # S3: la bitácora registra qué se guardó, con el tipo de medición y
        # sus valores clave (radio del círculo o ancho del trazo).
        for pieza in mediciones:
            if isinstance(pieza, MedicionCirculo):
                detalle_medicion = (
                    f"círculo; radio {pieza.radio_ajustado:.2f} px; "
                    f"cobertura {pieza.cobertura:.1%}"
                )
            else:
                detalle_medicion = f"trazo; ancho {pieza.ancho:.2f} px"
            registro.info("Medición guardada: %s", detalle_medicion)
        # S1: con medición guardada el aviso de corrida sin medir ya no
        # corresponde; se oculta por el hilo principal (§6.3).
        if hasattr(self.main_window, "ocultar_aviso_sin_medicion"):
            GLib.idle_add(self.main_window.ocultar_aviso_sin_medicion)
        GLib.idle_add(self.main_window._actualizar_export_sensible)
        GLib.idle_add(self.actualizar_estado_linea)

    def nombre_sugerido_exportacion(self, extension: str = "csv") -> str | None:
        """Nombre que propondrá el diálogo de guardado (T4).

        La geometría sale de la medición guardada —ya decidida en el plan— y
        la marca temporal de la propia procedencia, para que el nombre del
        archivo coincida con lo que el archivo escribe.

        Returns:
            str | None: el nombre de `nombre_sugerido`, o `None` si no hay
            medición que exportar (S10).
        """
        if self.ultima_medicion is None or self.ultima_procedencia is None:
            return None

        geometria = (
            "circulos"
            if isinstance(self.ultima_medicion, MedicionCirculo)
            else "lineas"
        )
        marca = (
            self.ultima_procedencia.fecha_hora.replace("T", "-").replace(":", "")
        )
        return nombre_sugerido(
            geometria,
            self.ultima_procedencia.imagen,
            marca,
            extension,
        )

    def exportar_medicion(self, destino: Path | str, extension: str = "csv") -> tuple[bool, str]:
        """Exporta la última medición a un archivo.

        Args:
            destino: Ruta del archivo de destino.
            extension: ``csv`` o ``xlsx``.

        Returns:
            tuple[bool, str]: (éxito, mensaje). Si falla, el mensaje explica por qué.
        """
        if self.ultima_medicion is None or self.ultima_procedencia is None:
            return False, "No hay medición para exportar. Procese una imagen primero."

        if extension not in ("csv", "xlsx"):
            return False, f"Extensión no soportada: {extension}"

        # La lista canónica (#237) cubre tanto círculo (una pieza) como N trazos;
        # los dobles que sólo fijan `ultima_medicion` siguen funcionando.
        piezas = self.ultimas_mediciones or [self.ultima_medicion]
        try:
            if isinstance(self.ultima_medicion, MedicionCirculo):
                if extension == "csv":
                    escribir_circulos_csv(
                        self.ultima_medicion, self.ultima_procedencia, destino
                    )
                else:
                    escribir_circulos_xlsx(
                        self.ultima_medicion, self.ultima_procedencia, destino
                    )
            elif all(isinstance(pieza, MedicionTrazo) for pieza in piezas):
                if extension == "csv":
                    escribir_lineas_csv(
                        piezas, self.ultima_procedencia, destino
                    )
                else:
                    escribir_lineas_xlsx(
                        piezas, self.ultima_procedencia, destino
                    )
            else:
                return False, f"Tipo de medición desconocido: {type(self.ultima_medicion).__name__}"

            return True, f"Medición exportada a {destino}"
        except TypeError as error:
            # Error de tipo: geometría cruzada (imposible por la guarda de tipo,
            # pero se captura para dar mensaje claro).
            return False, str(error)
        except RuntimeError as error:
            # xlsxwriter no instalado.
            return False, str(error)
        except Exception as error:
            registro.exception("Error al exportar medición")
            return False, f"Error inesperado: {error}"

    def actualizar_estado_linea(self) -> bool:
        """Actualiza la línea de estado de la ventana principal (S5).

        Corre en el hilo principal, vía GLib.idle_add desde `_guardar_medicion`.
        Muestra la salida activa y las métricas de la última medición.
        """
        if self.ultima_medicion is None:
            if hasattr(self.main_window, 'lbl_metricas'):
                self.main_window.lbl_metricas.set_markup("Ancho: -- px · Semianchuras: -- / -- px · Residual: -- px")
            return False

        m = self.ultima_medicion
        if isinstance(m, MedicionCirculo):
            ancho_str = f"{m.radio_ajustado * 2:.2f} px"
            semianchuras_str = "-- / -- px"
            residual_str = f"{m.pv:.2f} px"
        else:  # MedicionTrazo
            ancho_str = f"{m.ancho:.2f} px"
            semianchuras_str = "-- / -- px"
            residual_str = f"{m.ancho * 0.01:.2f} px"

        if hasattr(self.main_window, 'lbl_metricas'):
            self.main_window.lbl_metricas.set_markup(
                f"Ancho: {ancho_str} · Semianchuras: {semianchuras_str} · Residual: {residual_str}"
            )
        return False
