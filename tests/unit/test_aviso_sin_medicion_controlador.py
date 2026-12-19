"""Aviso de corrida sin medición y bitácora de fallos (issue #223, S1–S3).

Prueba el controlador sin GUI, con dobles de ventana y `GLib.idle_add`
sustituido (mismo patrón que `tests/unit/controllers/test_despacho_ui.py` y
`tests/integration/test_selector_controlador.py`):

1. El retorno sin decisión pide el aviso a la vista por `idle_add` y
   registra la línea de bitácora.
2. `_reportar_fallo` registra `warning` con el motivo (S3) y sigue
   mostrando su diálogo de error (S4).
3. `_guardar_medicion` registra `info` con el tipo y los valores clave y
   oculta el aviso (S1).
4. Iniciar una corrida oculta el aviso de la anterior (S1).
"""

import logging
from types import SimpleNamespace

import numpy as np

from src.odin.Ajustes import MedicionCirculo, MedicionTrazo
from src.odin.Procesamiento import EvidenciaGeometria, Geometria
from src.odin.controllers import main_controller
from src.odin.controllers.plan_geometria import PlanGeometria

MOTIVO_LOG = "Sin decisión automática: pipeline detenido sin medición"


# ---------------------------------------------------------------------------
# Dobles mínimos
# ---------------------------------------------------------------------------


class _Boton:
    def __init__(self) -> None:
        self.sensitive = True

    def set_sensitive(self, valor: bool) -> None:
        self.sensitive = bool(valor)


class _Fila:
    def __init__(self) -> None:
        self.subtitle: str | None = None

    def set_subtitle(self, texto: str) -> None:
        self.subtitle = texto


class _Ajuste:
    def __init__(self) -> None:
        self.value = 0.0

    def set_value(self, valor: float) -> None:
        self.value = float(valor)


class _SpinRow:
    def __init__(self) -> None:
        self.ajuste = _Ajuste()
        self.subtitle: str | None = None

    def get_adjustment(self) -> _Ajuste:
        return self.ajuste

    def set_subtitle(self, texto: str) -> None:
        self.subtitle = texto


class _VentanaFalsa:
    """Vista mínima que registra las peticiones del controlador."""

    def __init__(self) -> None:
        self.sigma = 3
        self.btn_procesar = _Boton()
        self.row_geometria = _Fila()
        self.row_diametro = _SpinRow()
        self.alertas: list[tuple[str, str, bool]] = []
        self.exitos = 0
        self.sensibilidad_export = 0
        self.resultados_mostrados: list[dict] = []
        # Peticiones del aviso no modal de corrida sin medición (S1).
        self.avisos: list[str] = []
        self.ocultaciones = 0

    def mostrar_resultados(self, imagenes: dict) -> None:
        self.resultados_mostrados.append(imagenes)

    def mostrar_alerta(self, titulo: str, mensaje: str, es_error: bool = True) -> None:
        self.alertas.append((titulo, mensaje, es_error))

    def finalizar_proceso_exitoso(self) -> None:
        self.exitos += 1

    def _actualizar_export_sensible(self) -> None:
        self.sensibilidad_export += 1

    def mostrar_aviso_sin_medicion(self, detalle: str) -> None:
        self.avisos.append(detalle)

    def ocultar_aviso_sin_medicion(self) -> None:
        self.ocultaciones += 1


class _HiloSincrono:
    """`threading.Thread` que ejecuta el objetivo en el acto."""

    def __init__(self, target, *args, **kwargs) -> None:
        self._target = target

    def start(self) -> None:
        self._target()


def _controlador(ventana: _VentanaFalsa) -> main_controller.OdinController:
    """Controlador sin `__init__`: sólo lo que el pipeline toca."""
    ctrl = main_controller.OdinController.__new__(main_controller.OdinController)
    cero = np.zeros((4, 4))
    ctrl.main_window = ventana
    ctrl.current_image = cero
    # Automático: sin geometría fijada el pipeline consulta al clasificador.
    ctrl.geometria_seleccionada = None
    ctrl.handle = SimpleNamespace()
    ctrl.kernelSeparable = SimpleNamespace(
        DerivGauss=lambda *_a, **_k: (cero, cero)
    )
    ctrl.MagnitudGradiente = SimpleNamespace(
        MagFase=lambda _gx, _gy: (cero, cero)
    )
    ctrl.NonMaxSup = SimpleNamespace(
        LinearInterpolation=lambda *_a: cero,
        DobleThreshold=lambda *_a: (cero, cero),
    )
    ctrl.Otsu = SimpleNamespace(umbralRosinYOtsu=lambda *_a, **_k: (0.5, 0.5))
    ctrl.DoubleTh = SimpleNamespace(EdgeTrack_Hyst=lambda *_a: cero)
    return ctrl


def _instalar_idle_sincrono(monkeypatch) -> None:
    """`GLib.idle_add` ejecuta el callback en el acto, sin bucle principal."""
    error_real = main_controller.GLib.Error

    def _idle(funcion, *args):
        funcion(*args)
        return 0

    monkeypatch.setattr(
        main_controller,
        "GLib",
        SimpleNamespace(idle_add=_idle, Error=error_real),
    )


def _instalar_idle_registro(monkeypatch) -> list:
    """`GLib.idle_add` sólo registra los despachos, para observarlos."""
    error_real = main_controller.GLib.Error
    despachos: list[tuple] = []

    def _idle(funcion, *args):
        despachos.append((funcion, args))
        return 0

    monkeypatch.setattr(
        main_controller,
        "GLib",
        SimpleNamespace(idle_add=_idle, Error=error_real),
    )
    return despachos


def _plan_recta() -> PlanGeometria:
    return PlanGeometria(
        geometria=Geometria.RECTA,
        etapas=(10, 11),
        origen="operador",
        candidatos=(Geometria.RECTA,),
        confianza=None,
        detalle="prueba",
    )


def _evidencia_sin_decision() -> EvidenciaGeometria:
    return EvidenciaGeometria(
        geometria=None,
        confianza=0.2,
        candidatos=(Geometria.CIRCULO, Geometria.RECTA),
        residual_recta=1.25,
        residual_circulo=float("inf"),
        cobertura_angular=0.3,
        radio=None,
        detalle="evidencia de prueba",
    )


def _trazo() -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=np.array([0.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 60.0, 1.0, 0.0]),
        ancho=40.0,
        centro=np.array([0.0, 40.0, 1.0, 0.0]),
        puntos_a=np.array([[50.0, 20.0], [150.0, 20.0]]),
        puntos_b=np.array([[50.0, 60.0], [150.0, 60.0]]),
        definicion="rectas",
    )


def _circulo() -> MedicionCirculo:
    return MedicionCirculo(
        centro=np.array([320.4, 240.1]),
        radio_ajustado=150.2,
        radio_hough=150.0,
        pv=0.042,
        cobertura=0.95,
        hueco_deg=10.0,
        puntos=np.array([[320.0, 90.1], [470.4, 240.1], [320.4, 390.2]]),
    )


# ---------------------------------------------------------------------------
# S1: el retorno sin decisión pide el aviso y lo registra
# ---------------------------------------------------------------------------


def test_retorno_sin_decision_pide_el_aviso_y_registra_la_linea(monkeypatch, caplog):
    ventana = _VentanaFalsa()
    ctrl = _controlador(ventana)
    despachos = _instalar_idle_registro(monkeypatch)
    caplog.set_level(logging.INFO)
    monkeypatch.setattr(main_controller, "matriz_a_pixbuf", lambda matriz: matriz)
    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda _puntos: _evidencia_sin_decision(),
    )

    ctrl._tarea_pesada_computacional()

    avisos = [
        (fn, args)
        for fn, args in despachos
        if fn == ventana.mostrar_aviso_sin_medicion
    ]
    assert avisos, "el retorno sin decisión debe pedir el aviso por GLib.idle_add"
    detalle = avisos[0][1][0]
    assert "sin decisión automática" in detalle, "el aviso lleva el motivo"

    assert any(
        r.levelno == logging.INFO and MOTIVO_LOG in r.getMessage()
        for r in caplog.records
    ), "el retorno sin decisión debe registrarse en la bitácora (S3)"

    # S4: sin decisión no hay diálogo modal ni diálogo de éxito.
    assert ventana.alertas == []
    assert ventana.exitos == 0


# ---------------------------------------------------------------------------
# S3: `_reportar_fallo` registra el motivo; S4: su diálogo sigue igual
# ---------------------------------------------------------------------------


def test_reportar_fallo_registra_warning_con_el_motivo(monkeypatch, caplog):
    ventana = _VentanaFalsa()
    ctrl = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.WARNING)
    motivo = "No se pudo estimar el radio del círculo en el recorte."

    ctrl._reportar_fallo(_plan_recta(), motivo)

    assert any(
        r.levelno == logging.WARNING
        and f"Falla de rama: {motivo}" in r.getMessage()
        for r in caplog.records
    ), "el motivo del fallo de rama debe quedar en la bitácora (S3)"

    # S4: el diálogo de error de la rama sigue mostrándose igual.
    assert len(ventana.alertas) == 1
    titulo, mensaje, es_error = ventana.alertas[0]
    assert titulo == "No se pudo procesar la imagen"
    assert motivo in mensaje
    assert es_error is True
    assert ventana.btn_procesar.sensitive is True


# ---------------------------------------------------------------------------
# S3/S1: `_guardar_medicion` registra la medición y oculta el aviso
# ---------------------------------------------------------------------------


def test_guardar_medicion_trazo_registra_info_y_oculta_el_aviso(monkeypatch, caplog):
    ventana = _VentanaFalsa()
    ctrl = _controlador(ventana)
    despachos = _instalar_idle_registro(monkeypatch)
    caplog.set_level(logging.INFO)
    ctrl.ruta_imagen = "30u_1.bmp"

    ctrl._guardar_medicion(_trazo(), _plan_recta())

    assert any(
        r.levelno == logging.INFO and "Medición guardada:" in r.getMessage()
        and "trazo" in r.getMessage() and "40.00" in r.getMessage()
        for r in caplog.records
    ), "la medición guardada debe registrarse con su tipo y su ancho (S3)"
    assert any(
        fn == ventana.ocultar_aviso_sin_medicion for fn, _args in despachos
    ), "una corrida que sí mide debe ocultar el aviso por GLib.idle_add (S1)"


def test_guardar_medicion_circulo_registra_info_con_el_radio(monkeypatch, caplog):
    ventana = _VentanaFalsa()
    ctrl = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.INFO)
    ctrl.ruta_imagen = "30u_1.bmp"

    ctrl._guardar_medicion(_circulo(), _plan_recta())

    assert any(
        r.levelno == logging.INFO and "Medición guardada:" in r.getMessage()
        and "círculo" in r.getMessage() and "150.20" in r.getMessage()
        for r in caplog.records
    ), "la medición guardada debe registrarse con su tipo y su radio (S3)"


# ---------------------------------------------------------------------------
# S1: iniciar una corrida oculta el aviso de la anterior
# ---------------------------------------------------------------------------


def test_iniciar_una_corrida_oculta_el_aviso(monkeypatch):
    ventana = _VentanaFalsa()
    ctrl = _controlador(ventana)
    ctrl.ruta_imagen = "30u_1.bmp"
    ctrl.handle = SimpleNamespace(
        recortar_imagen=lambda _ventana: SimpleNamespace(matriz=np.zeros((4, 4)))
    )
    ctrl._tarea_pesada_computacional = lambda: None
    monkeypatch.setattr(
        main_controller, "threading", SimpleNamespace(Thread=_HiloSincrono)
    )

    ctrl.on_process_clicked(None)

    assert ventana.ocultaciones == 1, (
        "cargar una corrida nueva debe ocultar el aviso de la anterior (S1)"
    )
