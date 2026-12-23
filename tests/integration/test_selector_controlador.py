"""Integración del selector de geometría en el controlador (spec S4, T5).

Ejecuta `_tarea_pesada_computacional` con los módulos de pipeline
sustituidos por dobles que registran llamadas, para verificar sin UI:

1. La geometría fijada por el operador se obedece sin consultar al
   clasificador.
2. En automático se consulta `clasificar_geometria` sobre los puntos de borde
   y la propuesta se usa solo si el clasificador decidió.
3. Sin decisión el pipeline se detiene mostrando ambos candidatos, con la
   confianza y la evidencia, y sin lanzar una excepción críptica.
4. La rama de círculo usa ⑦→⑧→⑨ y la de recta ⑩→⑪.
"""

import logging
from types import SimpleNamespace
from unittest.mock import Mock

import gi

gi.require_version('GdkPixbuf', '2.0')
import numpy as np
import pytest
from gi.repository import GdkPixbuf

from src.odin.Ajustes import (
    METODO_LSC,
    METODO_ROBUSTO,
    MedicionCirculo,
    MedicionTrazo,
    ResultadoAjusteCirculo,
)
from src.odin.Ajustes.models import cobertura_angular
from src.odin.Procesamiento import EvidenciaGeometria, Geometria, UMBRAL_AMBIGUEDAD
from src.odin.controllers import main_controller
from src.odin.utils import Recorte, handle as puente_imagen
from src.odin.utils.salida_mediciones import Procedencia


INF = float("inf")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def _evidencia(
    geometria: Geometria | None,
    *,
    confianza: float = 0.9,
    candidatos: tuple[Geometria, ...] | None = None,
    residual_recta: float = 1.0,
    residual_circulo: float = 2.0,
    cobertura: float = 0.5,
    radio: float | None = 10.0,
) -> EvidenciaGeometria:
    if candidatos is None:
        candidatos = (geometria,) if geometria is not None else (
            Geometria.CIRCULO,
            Geometria.RECTA,
        )
    return EvidenciaGeometria(
        geometria=geometria,
        confianza=confianza,
        candidatos=candidatos,
        residual_recta=residual_recta,
        residual_circulo=residual_circulo,
        cobertura_angular=cobertura,
        radio=radio,
        detalle="evidencia de prueba",
    )


def _pixbuf() -> GdkPixbuf.Pixbuf:
    return GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, 2, 2)


class _FakePicture:
    def __init__(self) -> None:
        self.paintable = None

    def set_paintable(self, paintable) -> None:
        self.paintable = paintable


class _FakeRow:
    def __init__(self) -> None:
        self.subtitle: str | None = None

    def set_subtitle(self, texto: str) -> None:
        self.subtitle = texto


class _FakeBoton:
    def __init__(self) -> None:
        self.sensitive = True

    def set_sensitive(self, valor: bool) -> None:
        self.sensitive = bool(valor)


class _FakeAdjustment:
    def __init__(self) -> None:
        self.value = 0.0

    def set_value(self, valor: float) -> None:
        self.value = float(valor)


class _FakeSpinRow:
    """SpinRow mínimo: ajuste y subtítulo, como usa el controlador."""

    def __init__(self) -> None:
        self.ajuste = _FakeAdjustment()
        self.subtitle: str | None = None

    def get_adjustment(self) -> _FakeAdjustment:
        return self.ajuste

    def set_subtitle(self, texto: str) -> None:
        self.subtitle = texto


class _FakeVentana:
    """Ventana mínima: registra alertas y expone el resumen de geometría."""

    def __init__(self) -> None:
        self.sigma = 3
        self.vistas_procesadas = {
            nombre: _FakePicture()
            for nombre in (
                "original", "gradiente x", "gradiente y", "magnitud",
                "maximos", "bordes debiles", "bordes fuertes", "bordes",
            )
        }
        self.btn_procesar = _FakeBoton()
        self.row_geometria = _FakeRow()
        self.row_diametro = _FakeSpinRow()
        self.alertas: list[tuple[str, str, bool]] = []
        self.exitos = 0
        # El controlador entrega los resultados por `mostrar_resultados`
        # (despacho al hilo principal con GLib.idle_add), no tocando las
        # vistas desde el hilo de fondo. Se registran para poder observarlo.
        self.resultados_mostrados: list[dict] = []
        # Cuántas veces se pidió actualizar la sensibilidad del ítem de export.
        self.sensibilidad_export = 0

    def mostrar_resultados(self, imagenes: dict) -> None:
        """Registra los resultados que el controlador entrega para renderizar."""
        self.resultados_mostrados.append(imagenes)

    def mostrar_alerta(self, titulo: str, mensaje: str, es_error: bool = True) -> None:
        self.alertas.append((titulo, mensaje, es_error))

    def finalizar_proceso_exitoso(self) -> None:
        self.exitos += 1

    def _actualizar_export_sensible(self) -> None:
        """Sustituto de la vista: registra la actualización (T4)."""
        self.sensibilidad_export += 1

    def _reset_selecto_geometria(self) -> None:
        """Sustituto de la vista: el selector de geometría vuelve a automático."""


class _FakeContenedorImagen:
    """Contenedor de imagen a escala 1:1: el arrastre son píxeles de matriz."""

    def __init__(
        self, ancho: int, alto: int, x1: int, y1: int, x2: int, y2: int
    ) -> None:
        self.x1, self.y1, self.x2, self.y2 = x1, y1, x2, y2
        self._ancho, self._alto = ancho, alto

    def get_width(self) -> int:
        return self._ancho

    def get_height(self) -> int:
        return self._alto


def _modulos_falsos() -> tuple[dict[str, Mock], Mock, np.ndarray]:
    """Dobles de la suite con llamadas registradas y una máscara de bordes fija."""
    bordes = np.zeros((12, 12), dtype=float)
    bordes[2, 3] = 1.0
    bordes[5, 7] = 1.0
    bordes[9, 2] = 1.0

    handle = Mock()

    # Cuadrado de 4 puntos alrededor del centro del ajuste (1, 2):
    # su hueco es 90° con el centro del ajuste y 290° con el ancla
    # de Hough (5, 5), así que la cobertura guardada se puede
    # discriminar por el marco en que se calcula.
    puntos_anillo = np.array(
        [[1.0, -1.0], [4.0, 2.0], [1.0, 5.0], [-2.0, 2.0]]
    )

    modulos: dict[str, Mock] = {
        "kernelSeparable": Mock(
            DerivGauss=Mock(return_value=(np.zeros((12, 12)), np.zeros((12, 12))))
        ),
        "MagnitudGradiente": Mock(
            MagFase=Mock(return_value=(np.zeros((12, 12)), np.zeros((12, 12))))
        ),
        "NonMaxSup": Mock(
            LinearInterpolation=Mock(return_value=np.zeros((12, 12))),
            DobleThreshold=Mock(return_value=(np.zeros((12, 12)), np.zeros((12, 12)))),
        ),
        "Otsu": Mock(umbralRosinYOtsu=Mock(return_value=(0.5, 0.6))),
        "DoubleTh": Mock(EdgeTrack_Hyst=Mock(return_value=bordes)),
        "aproxHough": Mock(
            estimar_radio_dominante=Mock(return_value=(10.0, 5, 0.0)),
            hough_circles_vectorizado=Mock(
                return_value=(np.array([1.0]), np.array([2.0]), 1, np.zeros((1, 1)))
            ),
            mejor_centro=Mock(return_value=(5.0, 5.0)),
            UMBRAL_AMBIGUEDAD=0.5,
        ),
        "circleFilter": Mock(
            find_circle=Mock(return_value=puntos_anillo),
            validar_anillo=Mock(return_value=(True, "")),
        ),
        "LSC": Mock(Circulo_simple=Mock(return_value=(1.0, 2.0, 10.0, 0.0))),
        "AjusteCirculo": Mock(
            ajustar_circulo=Mock(
                return_value=ResultadoAjusteCirculo(
                    centro_x=1.0,
                    centro_y=2.0,
                    radio=10.0,
                    pv=0.0,
                    puntos_aceptados=puntos_anillo.copy(),
                )
            )
        ),
        "HoughLineas": Mock(
            direcciones_candidatas=Mock(return_value=[(5.0, 0.1, 3, 10, 0.5)])
        ),
        "LineaRobusta": Mock(
            euc_space=Mock(return_value=np.array([0.0, 0.0, 1.0, 0.0])),
            linea_robusta=Mock(
                return_value=(np.array([0.0, 0.0, 1.0, 0.0]), 0.5, np.array([[1.0, 2.0]]))
            ),
        ),
    }
    return modulos, handle, bordes


def _controlador(ventana: _FakeVentana):
    modulos, handle, bordes = _modulos_falsos()
    bootstrap = SimpleNamespace(
        modules=SimpleNamespace(preprocesamiento=modulos, handle=handle)
    )
    logger = SimpleNamespace(set_application_name=lambda nombre: None)
    controlador = main_controller.OdinController(bootstrap, logger, ventana)
    controlador.current_image = np.zeros((12, 12))
    # El pipeline sólo corre con una imagen cargada; así se reproduce el
    # invariante real (`on_process_clicked` exige `ruta_imagen`).
    controlador.ruta_imagen = "prueba.bmp"
    return controlador, modulos, bordes


def _instalar_idle_sincrono(monkeypatch: pytest.MonkeyPatch) -> None:
    """`GLib.idle_add` ejecuta el callback en el acto, para no necesitar un loop."""

    def _idle(funcion, *args):
        funcion(*args)
        return 0

    monkeypatch.setattr(
        main_controller,
        "GLib",
        SimpleNamespace(idle_add=_idle, Error=main_controller.GLib.Error),
    )


def _instalar_hilo_sincrono(monkeypatch: pytest.MonkeyPatch) -> None:
    """`threading.Thread` ejecuta el objetivo en el acto: sin hilos reales."""

    class _HiloSincrono:
        def __init__(self, target, *args, **kwargs) -> None:
            self._target = target

        def start(self) -> None:
            self._target()

    monkeypatch.setattr(
        main_controller,
        "threading",
        SimpleNamespace(Thread=_HiloSincrono),
    )


@pytest.fixture(autouse=True)
def _conversion_a_pixbuf_falsa(monkeypatch: pytest.MonkeyPatch) -> None:
    """T1: la conversión se simula en su nuevo punto de inyección.

    `matriz_a_pixbuf` vive en `views/pixbuf.py` y el controlador la importa
    directamente, así que el doble se instala sobre `main_controller`, no
    sobre `handle.matriz_a_pixbuf`, que ya no existe.
    """
    monkeypatch.setattr(
        main_controller, "matriz_a_pixbuf", Mock(return_value=_pixbuf())
    )


# ---------------------------------------------------------------------------
# Criterio 1 — la geometría es una entrada explícita
# ---------------------------------------------------------------------------

def test_criterio_1_el_operador_fija_circulo_y_el_pipeline_obede(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    assert controlador.geometria_seleccionada is Geometria.CIRCULO

    def _no_se_consulta(*_args, **_kwargs):
        raise AssertionError("el clasificador no se consulta con geometría fijada")

    monkeypatch.setattr(main_controller, "clasificar_geometria", _no_se_consulta)

    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].hough_circles_vectorizado.assert_called_once()
    modulos["HoughLineas"].direcciones_candidatas.assert_not_called()
    assert ventana.exitos == 1


def test_criterio_1_el_operador_fija_recta_y_el_pipeline_obede(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    assert controlador.geometria_seleccionada is Geometria.RECTA

    def _no_se_consulta(*_args, **_kwargs):
        raise AssertionError("el clasificador no se consulta con geometría fijada")

    monkeypatch.setattr(main_controller, "clasificar_geometria", _no_se_consulta)

    controlador._tarea_pesada_computacional()

    modulos["HoughLineas"].direcciones_candidatas.assert_called_once()
    modulos["aproxHough"].hough_circles_vectorizado.assert_not_called()
    assert ventana.exitos == 1


# ---------------------------------------------------------------------------
# Criterio 2 — automático consulta, no adivina
# ---------------------------------------------------------------------------

def test_criterio_2_automatico_consulta_y_usa_la_propuesta(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(2)  # Automático
    assert controlador.geometria_seleccionada is None

    llamadas: list[np.ndarray] = []

    def _clasificar(puntos):
        llamadas.append(np.asarray(puntos))
        return _evidencia(Geometria.CIRCULO, confianza=0.9)

    monkeypatch.setattr(main_controller, "clasificar_geometria", _clasificar)

    controlador._tarea_pesada_computacional()

    assert len(llamadas) == 1
    modulos["aproxHough"].hough_circles_vectorizado.assert_called_once()
    modulos["HoughLineas"].direcciones_candidatas.assert_not_called()
    assert "0.900" in (ventana.row_geometria.subtitle or "")


def test_criterio_2_el_clasificador_recibe_los_puntos_de_borde(monkeypatch):
    ventana = _FakeVentana()
    controlador, _modulos, bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    controlador.establecer_geometria(2)

    capturado: dict[str, np.ndarray] = {}

    def _clasificar(puntos):
        capturado["puntos"] = np.asarray(puntos)
        return _evidencia(Geometria.CIRCULO)

    monkeypatch.setattr(main_controller, "clasificar_geometria", _clasificar)

    controlador._tarea_pesada_computacional()

    esperado = np.argwhere(bordes > 0)[:, ::-1].astype(float)
    np.testing.assert_array_equal(capturado["puntos"], esperado)


def test_criterio_2_automatico_no_adivina_cuando_falla_cerrado(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    controlador.establecer_geometria(2)

    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda puntos: _evidencia(
            None,
            confianza=0.2,
            candidatos=(Geometria.CIRCULO, Geometria.RECTA),
        ),
    )

    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].hough_circles_vectorizado.assert_not_called()
    modulos["HoughLineas"].direcciones_candidatas.assert_not_called()
    assert ventana.exitos == 0


# ---------------------------------------------------------------------------
# Criterio 3 — sin decisión no hay excepción críptica
# ---------------------------------------------------------------------------

def test_criterio_3_sin_decision_reporta_candidatos_confianza_y_evidencia(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    controlador.establecer_geometria(2)

    evidencia = _evidencia(
        None,
        confianza=0.2,
        candidatos=(Geometria.CIRCULO, Geometria.RECTA),
        residual_recta=1.25,
        residual_circulo=INF,
        cobertura=0.3,
        radio=None,
    )
    monkeypatch.setattr(
        main_controller, "clasificar_geometria", lambda puntos: evidencia
    )

    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].hough_circles_vectorizado.assert_not_called()
    modulos["HoughLineas"].direcciones_candidatas.assert_not_called()
    assert ventana.exitos == 0
    assert ventana.alertas == []  # no hay excepción críptica
    assert ventana.btn_procesar.sensitive is True

    subtitulo = (ventana.row_geometria.subtitle or "").lower()
    assert "círculo" in subtitulo
    assert "recta" in subtitulo
    assert "0.200" in subtitulo
    assert "1.250" in subtitulo
    assert "inf" in subtitulo
    assert "30.0%" in subtitulo


# ---------------------------------------------------------------------------
# Criterio 4 — las dos geometrías son ramas del mismo selector
# ---------------------------------------------------------------------------

def test_criterio_4_recta_ejecuta_las_etapas_10_y_11(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda puntos: (_ for _ in ()).throw(AssertionError("no se consulta")),
    )

    controlador._tarea_pesada_computacional()

    modulos["HoughLineas"].direcciones_candidatas.assert_called_once()
    modulos["LineaRobusta"].linea_robusta.assert_called_once()
    modulos["aproxHough"].hough_circles_vectorizado.assert_not_called()
    modulos["circleFilter"].find_circle.assert_not_called()
    assert ventana.exitos == 1

def test_la_medicion_recibe_las_dos_orillas_y_la_imagen(monkeypatch):
    """S2 de `ancho-trazo-perfil.md`: la etapa ⑪ pasa orillas ordenadas e imagen.

    Sin las dos orillas, `medir_trazo` vuelve a separar por signo del
    gradiente, que es justo lo que mezclaba las orillas de una franja ancha.
    """
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    controlador.establecer_geometria(1)  # Recta

    theta = 0.0
    rhos = np.array([8.0, 4.0])            # desordenados a propósito
    thetas = np.zeros(2)
    conteos = np.array([10, 10])
    semianchuras = np.array([50.0, 50.0])
    mejor = (theta, rhos, thetas, conteos, semianchuras, [(0, 1)], 50.0)
    # El controlador importa `mejor_direccion_trazos` del paquete en tiempo de
    # llamada (`from ..Procesamiento import ...`); se parchea ese mismo módulo,
    # derivado del módulo bajo prueba y no de un nombre fijo. Con multi-trazo
    # (#237) la selección devuelve la lista de pares del trazo.
    import importlib

    paquete = main_controller.__name__.rsplit(".", 2)[0] + ".Procesamiento"
    monkeypatch.setattr(
        importlib.import_module(paquete),
        "mejor_direccion_trazos",
        lambda *_a, **_k: mejor,
    )

    # La geometría de la asignación tiene sus propias pruebas: aquí sólo se
    # comprueba qué recibe `medir_trazo`, así que todos los puntos cuentan.
    monkeypatch.setattr(
        main_controller,
        "asignar_puntos_a_orillas",
        lambda puntos, *_a, **_k: (
            np.ones(puntos.shape[0], dtype=bool),
            np.ones(puntos.shape[0], dtype=bool),
        ),
    )

    capturado: dict = {}

    def _medir(puntos, gx, gy, theta_p, **kwargs):
        capturado.update(kwargs)
        capturado["theta"] = theta_p
        return None

    monkeypatch.setattr(main_controller, "medir_trazo", _medir)

    controlador._tarea_pesada_computacional()

    assert capturado["rhos"] == (4.0, 8.0), "las orillas llegan ordenadas"
    assert capturado["imagen"] is controlador.current_image


# T3 - Tests para medir_trazo integration

def test_t3_trazo_grueso_muestra_ancho_y_centro(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda puntos: (_ for _ in ()).throw(AssertionError("no se consulta")),
    )

    # Doble de medir_trazo que devuelve una medición válida.
    medicion_falsa = MedicionTrazo(
        linea_a=np.array([0.0, 0.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 10.0, 1.0, 0.0]),
        ancho=10.0,
        definicion="rectas",
        centro=np.array([0.0, 5.0, 1.0, 0.0]),
        puntos_a=np.array([[1.0, 1.0]]),
        puntos_b=np.array([[1.0, 9.0]])
    )

    def _medir_trazo_falso(puntos, gx, gy, theta, **_kwargs) -> MedicionTrazo:
        return medicion_falsa

    # Reemplazar temporalmente la función en el controlador
    monkeypatch.setattr(main_controller, "medir_trazo", _medir_trazo_falso)

    controlador._tarea_pesada_computacional()

    # Verificar que se muestra el resultado del trazo
    assert ventana.row_geometria.subtitle is not None
    assert "trazo: ancho 10.00px" in ventana.row_geometria.subtitle
    assert "centro rho -5.0px" in ventana.row_geometria.subtitle
    assert ventana.exitos == 1

    # Verificar que no se llamó al fallback
    modulos["LineaRobusta"].linea_robusta.assert_not_called()


def test_criterio_3_el_fallo_de_circulo_se_reporta_sin_excepcion(monkeypatch):
    """El antiguo `ValueError` de círculo ausente ahora es un reporte con evidencia."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    modulos["aproxHough"].estimar_radio_dominante = Mock(return_value=(0.0, 0, 0.0))

    controlador._tarea_pesada_computacional()

    assert ventana.exitos == 0
    assert len(ventana.alertas) == 1
    titulo, mensaje, es_error = ventana.alertas[0]
    assert es_error is True
    assert "No se pudo estimar el radio del círculo" in mensaje
    assert "geometría fijada por el operador" in mensaje
    assert ventana.btn_procesar.sensitive is True


def test_s15_sin_radio_dominante_no_se_mide(monkeypatch):
    """S15: dos candidatos de radio casi iguales no se miden.

    Medido sobre `Imagenes_círculo_DICLECI/`: los anillos reales dan ambigüedad
    **0,159-0,207** y el arco `1.575_9` da **0,727** midiendo un radio espurio de
    151,5 px. El perfil radial de esa toma es plano (−0,9 % sobre la mediana)
    mientras los anillos reales dan +38 %/+41 %: no hay círculo que medir.
    Antes la app avisaba y medía igual.
    """
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    # El 0,5 es la decisión medida en S15, no un literal de conveniencia: se
    # afirma contra la constante real para que una regresión a 0,8 se delate.
    assert UMBRAL_AMBIGUEDAD == 0.5
    modulos["aproxHough"].UMBRAL_AMBIGUEDAD = UMBRAL_AMBIGUEDAD
    modulos["aproxHough"].estimar_radio_dominante = Mock(
        return_value=(151.5, 55, 0.727)
    )

    # Un diámetro de la corrida anterior no debe sobrevivir al rechazo: sería
    # un valor de otra imagen junto a un error que dice que no se midió.
    controlador.estado_diametro.registrar_detectado(853.3)

    controlador._tarea_pesada_computacional()

    assert ventana.exitos == 0
    assert controlador.estado_diametro.detectado is None
    assert controlador.estado_diametro.valor_visible() == 0.0
    assert len(ventana.alertas) == 1
    _titulo, mensaje, es_error = ventana.alertas[0]
    assert es_error is True
    assert "radio dominante" in mensaje
    modulos["AjusteCirculo"].ajustar_circulo.assert_not_called()
    assert controlador.ultima_medicion is None
    assert ventana.btn_procesar.sensitive is True


def test_s15_el_radio_declarado_por_el_operador_no_se_rechaza(monkeypatch):
    """La ambigüedad no aplica a un diámetro declarado: ahí no se estima nada."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    modulos["aproxHough"].UMBRAL_AMBIGUEDAD = UMBRAL_AMBIGUEDAD
    controlador.estado_diametro.declarar_usuario(20.0)

    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].estimar_radio_dominante.assert_not_called()
    assert controlador.metodo_ajuste_circulo == METODO_ROBUSTO
    modulos["AjusteCirculo"].ajustar_circulo.assert_called_once()
    assert ventana.exitos == 1


def test_criterio_4_circulo_ejecuta_las_etapas_7_8_9(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda puntos: (_ for _ in ()).throw(AssertionError("no se consulta")),
    )

    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].hough_circles_vectorizado.assert_called_once()
    modulos["circleFilter"].find_circle.assert_called_once()
    modulos["AjusteCirculo"].ajustar_circulo.assert_called_once()
    metodo, iniciales, totales = (
        modulos["AjusteCirculo"].ajustar_circulo.call_args.args
    )
    assert metodo == METODO_ROBUSTO
    np.testing.assert_array_equal(
        iniciales, modulos["circleFilter"].find_circle.return_value
    )
    np.testing.assert_array_equal(
        totales, np.argwhere(bordes > 0)[:, ::-1].astype(float)
    )
    modulos["LSC"].Circulo_simple.assert_not_called()
    modulos["HoughLineas"].direcciones_candidatas.assert_not_called()
    assert ventana.exitos == 1


def test_metodo_de_ajuste_lsc_es_seleccionable(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_metodo_ajuste(METODO_LSC)
    controlador.establecer_geometria(0)  # Círculo

    controlador._tarea_pesada_computacional()

    metodo = modulos["AjusteCirculo"].ajustar_circulo.call_args.args[0]
    assert metodo == METODO_LSC
    assert ventana.exitos == 1


def test_establecer_metodo_de_ajuste_rechaza_desconocido():
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)

    with pytest.raises(ValueError, match="método de ajuste de círculo"):
        controlador.establecer_metodo_ajuste("kasa-inventado")

    assert controlador.metodo_ajuste_circulo == METODO_ROBUSTO


def test_t3_trazo_delgado_usa_fallback_linea_unica(monkeypatch):
    ventana = _FakeVentana()
    controlador, modulos, bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    monkeypatch.setattr(
        main_controller,
        "clasificar_geometria",
        lambda puntos: (_ for _ in ()).throw(AssertionError("no se consulta")),
    )

    # Mock medir_trazo para devolver None (línea delgada)
    def _medir_trazo_falso_none(puntos, gx, gy, theta, **_kwargs) -> None:
        return None

    # Reemplazar temporalmente la función en el controlador
    monkeypatch.setattr(main_controller, "medir_trazo", _medir_trazo_falso_none)

    controlador._tarea_pesada_computacional()

    # Verificar que se hizo fallback a ajuste de recta única
    modulos["LineaRobusta"].linea_robusta.assert_called_once()
    assert ventana.exitos == 1


# ---------------------------------------------------------------------------
# T5 — ambas ramas entregan su medición tipada a la capa de salida
# ---------------------------------------------------------------------------

def test_t5_circulo_guarda_medicion_en_el_marco_de_la_imagen(monkeypatch):
    """Centro, puntos y cobertura comparten marco y procedencia (S4, S9)."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    # El marco de la corrida lo guarda el controlador, no la ventana (#137).
    controlador.recorte_actual = Recorte(
        matriz=np.zeros((1, 1), dtype=np.uint8), origen=(50, 30)
    )
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()

    medicion = controlador.ultima_medicion
    assert isinstance(medicion, MedicionCirculo)

    # Centro y puntos, juntos, en el marco de la imagen completa.
    np.testing.assert_allclose(medicion.centro, [51.0, 32.0])
    puntos_recorte = modulos["circleFilter"].find_circle.return_value
    np.testing.assert_allclose(medicion.puntos, puntos_recorte + [50.0, 30.0])

    # La cobertura describe el círculo del ajuste —el que se guarda— y no el
    # ancla de Hough: el cuadrado mide 90° de hueco con (1, 2) y 290° con
    # (5, 5), así que un cálculo en el marco equivocado se nota.
    esperado_cobertura, esperado_hueco = cobertura_angular(
        puntos_recorte, (1.0, 2.0)
    )
    assert medicion.cobertura == pytest.approx(esperado_cobertura)
    assert medicion.hueco_deg == pytest.approx(esperado_hueco)

    # S9: la procedencia es la del plan, sin volver a clasificar.
    assert controlador.ultima_procedencia.origen == "operador"
    assert controlador.ultima_procedencia.confianza is None
    assert controlador.ultima_procedencia.imagen == "prueba.bmp"

    # La sensibilidad del ítem se despacha al hilo principal (§6.3).
    assert ventana.sensibilidad_export >= 1
    assert ventana.exitos == 1


def test_t5_recta_con_trazo_guarda_medicion_tipada(monkeypatch):
    """La rama de la recta guarda el `MedicionTrazo` de `medir_trazo` (S8)."""
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    medicion_falsa = MedicionTrazo(
        linea_a=np.array([0.0, 0.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 10.0, 1.0, 0.0]),
        ancho=10.0,
        definicion="rectas",
        centro=np.array([0.0, 5.0, 1.0, 0.0]),
        puntos_a=np.array([[1.0, 1.0]]),
        puntos_b=np.array([[1.0, 9.0]]),
    )
    monkeypatch.setattr(
        main_controller, "medir_trazo", lambda *_args, **_kwargs: medicion_falsa
    )

    controlador._tarea_pesada_computacional()

    assert controlador.ultima_medicion is medicion_falsa
    assert controlador.ultima_procedencia.origen == "operador"
    assert controlador.ultima_procedencia.confianza is None
    assert ventana.sensibilidad_export >= 1
    assert ventana.exitos == 1


def test_t5_recta_guarda_la_medicion_en_el_marco_de_la_imagen_completa(
    monkeypatch, tmp_path
):
    """Con recorte activo el trazo se guarda en el marco de la imagen completa.

    `puntos_borde`, `Gx`, `Gy` y `DetectedEdges` salen de `current_image`, que
    es la matriz recortada, y `medir_trazo` mide en ese marco: como la rama del
    círculo, centro y puntos se trasladan juntos con el desplazamiento de
    `recorte_actual` antes de guardar, para que ambas geometrías exporten las
    coordenadas del operador (S4). El subtítulo del resultado dice el mismo
    marco que el archivo.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    # El marco de la corrida lo guarda el controlador, no la ventana (#137).
    controlador.recorte_actual = Recorte(
        matriz=np.zeros((1, 1), dtype=np.uint8), origen=(50, 30)
    )
    _instalar_idle_sincrono(monkeypatch)

    # Primero la rama del círculo: su medición guarda el marco de referencia.
    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()
    medicion_circulo = controlador.ultima_medicion
    assert isinstance(medicion_circulo, MedicionCirculo)
    # Centro del ajuste (1, 2) en el recorte, trasladado por el controlador.
    np.testing.assert_allclose(medicion_circulo.centro, [51.0, 32.0])

    # Después la rama de la recta, con la medición en el marco del recorte.
    controlador.establecer_geometria(1)  # Recta
    en_recorte = MedicionTrazo(
        linea_a=np.array([432.49, 205.0, 1.0, 0.0]),
        linea_b=np.array([490.97, 205.0, 1.0, 0.0]),
        ancho=58.3727,
        # Valor distintivo: la traslación al marco completo debe conservarlo.
        definicion="perfil",
        centro=np.array([461.73, 205.0, 1.0, 0.0]),
        puntos_a=np.array([[432.5, 200.0], [432.5, 210.0]]),
        puntos_b=np.array([[491.0, 200.0], [491.0, 210.0]]),
    )
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: en_recorte)

    controlador._tarea_pesada_computacional()

    medicion = controlador.ultima_medicion
    assert isinstance(medicion, MedicionTrazo)
    # La traslación mueve coordenadas, no la procedencia del ancho (#214).
    assert medicion.definicion == "perfil"
    desplazamiento = controlador.recorte_actual.desplazamiento

    # Centro, orillas y puntos, juntos, en el marco de la imagen completa.
    np.testing.assert_allclose(
        medicion.centro[:2], en_recorte.centro[:2] + desplazamiento
    )
    np.testing.assert_allclose(
        medicion.linea_a[:2], en_recorte.linea_a[:2] + desplazamiento
    )
    np.testing.assert_allclose(
        medicion.linea_b[:2], en_recorte.linea_b[:2] + desplazamiento
    )
    np.testing.assert_allclose(medicion.puntos_a, en_recorte.puntos_a + desplazamiento)
    np.testing.assert_allclose(medicion.puntos_b, en_recorte.puntos_b + desplazamiento)

    # Direcciones y ancho no dependen del marco.
    np.testing.assert_allclose(medicion.centro[2:], en_recorte.centro[2:])
    assert medicion.ancho == pytest.approx(en_recorte.ancho)

    # Mismo desplazamiento que la rama del círculo: una sola convención.
    np.testing.assert_allclose(
        medicion.centro[:2] - en_recorte.centro[:2],
        medicion_circulo.centro - np.array([1.0, 2.0]),
    )

    # Lo que muestra la UI es el mismo marco que se guarda.
    rho = float(
        medicion.centro[0] * medicion.centro[3]
        - medicion.centro[1] * medicion.centro[2]
    )
    assert f"centro rho {rho:.1f}px" in (ventana.row_geometria.subtitle or "")

    # Y el archivo exportado lleva esas coordenadas, no las del recorte.
    destino = tmp_path / "lineas.csv"
    exito, mensaje = controlador.exportar_medicion(destino, "csv")
    assert exito is True, mensaje
    texto = destino.read_bytes().decode("utf-8")
    assert "511.730" in texto  # centro_x en el marco de la imagen completa
    assert "235.000" in texto  # centro_y
    assert "482.490" in texto  # orilla_a_x trasladada
    assert "461.730" not in texto  # la coordenada del recorte no se exporta


def test_s5_recortar_imagen_real_trae_el_marco_a_ambas_ramas(monkeypatch):
    """S5: el `recortar_imagen` real devuelve el marco 50/30 a las dos ramas.

    El marco no lo lleva la vista: el puente calcula la submatriz del arrastre
    y la devuelve en el `Recorte` que el controlador guarda en
    `recorte_actual` (#137). Con el recorte activo, círculo y recta miden en
    el marco de la imagen completa; vuelta a la imagen completa, ambas miden
    sin desplazamiento.
    """
    ventana = _FakeVentana()
    # Imagen de 100x60 en un widget a escala 1:1: el arrastre (50,30)-(90,55)
    # son píxeles exactos de la matriz cargada.
    ventana.image_loaded = np.tile(np.arange(100, dtype=np.uint8), (60, 1))
    ventana.modo_recorte = 1  # índice 1: «Rectángulo»
    ventana.image_container = _FakeContenedorImagen(
        ancho=100, alto=60, x1=50, y1=30, x2=90, y2=55
    )
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    _instalar_hilo_sincrono(monkeypatch)
    # El puente real, no el doble: `recortar_imagen` es la que calcula el marco.
    monkeypatch.setattr(
        controlador.handle,
        "recortar_imagen",
        puente_imagen.recortar_imagen,
        raising=False,
    )

    # --- Con recorte: ambas ramas miden en el marco de la imagen completa.
    controlador.establecer_geometria(0)  # Círculo
    controlador.on_process_clicked(None)

    recorte = controlador.recorte_actual
    assert recorte is not None
    assert recorte.origen == (50, 30)
    np.testing.assert_array_equal(
        controlador.current_image, ventana.image_loaded[30:55, 50:90]
    )
    medicion_circulo = controlador.ultima_medicion
    assert isinstance(medicion_circulo, MedicionCirculo)
    # Centro del ajuste (1, 2) en el recorte, trasladado por el controlador.
    np.testing.assert_allclose(medicion_circulo.centro, [51.0, 32.0])

    controlador.establecer_geometria(1)  # Recta
    en_recorte = MedicionTrazo(
        linea_a=np.array([12.0, 5.0, 1.0, 0.0]),
        linea_b=np.array([28.0, 5.0, 1.0, 0.0]),
        ancho=3.0,
        definicion="rectas",
        centro=np.array([20.0, 12.5, 1.0, 0.0]),
        puntos_a=np.array([[12.0, 8.0]]),
        puntos_b=np.array([[28.0, 8.0]]),
    )
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: en_recorte)
    controlador.on_process_clicked(None)

    medicion_trazo = controlador.ultima_medicion
    assert isinstance(medicion_trazo, MedicionTrazo)
    np.testing.assert_allclose(
        medicion_trazo.centro[:2], en_recorte.centro[:2] + [50.0, 30.0]
    )
    np.testing.assert_allclose(
        medicion_trazo.linea_a[:2], en_recorte.linea_a[:2] + [50.0, 30.0]
    )
    np.testing.assert_allclose(
        medicion_trazo.puntos_a, en_recorte.puntos_a + [50.0, 30.0]
    )
    np.testing.assert_allclose(
        medicion_trazo.puntos_b, en_recorte.puntos_b + [50.0, 30.0]
    )

    # --- De vuelta a imagen completa: mismo camino, origen (0, 0), sin salto.
    ventana.modo_recorte = 0
    controlador.establecer_geometria(0)  # Círculo
    controlador.on_process_clicked(None)

    recorte_completo = controlador.recorte_actual
    assert recorte_completo is not None
    assert recorte_completo.origen == (0, 0)
    np.testing.assert_array_equal(controlador.current_image, ventana.image_loaded)
    medicion_circulo_completa = controlador.ultima_medicion
    assert isinstance(medicion_circulo_completa, MedicionCirculo)
    np.testing.assert_allclose(medicion_circulo_completa.centro, [1.0, 2.0])

    controlador.establecer_geometria(1)  # Recta
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: en_recorte)
    controlador.on_process_clicked(None)

    medicion_trazo_completa = controlador.ultima_medicion
    assert isinstance(medicion_trazo_completa, MedicionTrazo)
    np.testing.assert_allclose(medicion_trazo_completa.centro, en_recorte.centro)
    np.testing.assert_allclose(
        medicion_trazo_completa.puntos_a, en_recorte.puntos_a
    )

    # La vista no lleva el marco: sólo el controlador, en `recorte_actual`.
    assert not hasattr(ventana, "xRecorte")
    assert not hasattr(ventana, "yRecorte")
    assert ventana.exitos == 4


def test_sin_corrida_previa_ambas_ramas_midieron_con_desplazamiento_cero(
    monkeypatch,
):
    """Sin corrida previa no hay marco: el desplazamiento leído es cero.

    La ventana no pasó por `recortar_imagen`, así que el controlador no tiene
    `recorte_actual`. Ahora eso significa «todavía no hubo recorte» y no «el
    atributo no existía» (#137). Las dos ramas leen el mismo desplazamiento: la
    medición se guarda en el marco de la imagen completa —que en este modo
    coincide con el de trabajo—.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()
    medicion_circulo = controlador.ultima_medicion
    assert isinstance(medicion_circulo, MedicionCirculo)
    np.testing.assert_allclose(medicion_circulo.centro, [1.0, 2.0])

    controlador.establecer_geometria(1)  # Recta
    en_recorte = MedicionTrazo(
        linea_a=np.array([10.0, 20.0, 1.0, 0.0]),
        linea_b=np.array([10.0, 30.0, 1.0, 0.0]),
        ancho=10.0,
        definicion="rectas",
        centro=np.array([10.0, 25.0, 1.0, 0.0]),
        puntos_a=np.array([[10.0, 20.0]]),
        puntos_b=np.array([[10.0, 30.0]]),
    )
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: en_recorte)

    controlador._tarea_pesada_computacional()

    medicion_trazo = controlador.ultima_medicion
    assert isinstance(medicion_trazo, MedicionTrazo)
    np.testing.assert_allclose(medicion_trazo.centro, en_recorte.centro)
    assert ventana.exitos == 2


def test_t5_recta_fallback_tambien_entrega_medicion_tipada(monkeypatch):
    """El fallback de recta única reintenta `medir_trazo` con sus sobrevivientes."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    medicion_falsa = MedicionTrazo(
        linea_a=np.array([0.0, 0.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 10.0, 1.0, 0.0]),
        ancho=10.0,
        definicion="rectas",
        centro=np.array([0.0, 5.0, 1.0, 0.0]),
        puntos_a=np.array([[1.0, 1.0]]),
        puntos_b=np.array([[1.0, 9.0]]),
    )
    llamadas: list[np.ndarray] = []

    def _medir_trazo(puntos, gx, gy, theta, **_kwargs):
        llamadas.append(puntos)
        # Primera llamada (trazo): sin orillas medibles; segunda (fallback): sí.
        return None if len(llamadas) == 1 else medicion_falsa

    monkeypatch.setattr(main_controller, "medir_trazo", _medir_trazo)

    controlador._tarea_pesada_computacional()

    modulos["LineaRobusta"].linea_robusta.assert_called_once()
    assert len(llamadas) == 2, "el fallback debe reintentar la medición tipada"
    assert controlador.ultima_medicion is medicion_falsa
    assert controlador.ultima_procedencia is not None
    assert ventana.sensibilidad_export >= 1
    assert ventana.exitos == 1


def test_t5_recta_fallback_sin_trazo_no_inventa_medicion(monkeypatch):
    """Sin dos orillas medibles no hay medición: S10, el ítem queda insensible."""
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: None)

    controlador._tarea_pesada_computacional()

    # La recta sí se ajustó y se mostró, pero no hay medición que exportar.
    assert controlador.ultima_medicion is None
    assert controlador.ultima_procedencia is None
    assert ventana.sensibilidad_export == 0
    assert ventana.exitos == 1


def test_corrida_sin_medicion_borra_la_medicion_anterior(monkeypatch):
    """R4: una corrida que no mide no deja exportable la medición de la anterior.

    Sin dos orillas medibles no hay medición (S10): lo que quedaba del run
    anterior ya no corresponde a lo que está en pantalla, se borra y la
    sensibilidad del ítem se despacha al hilo principal (§6.3).
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    # Medición de la corrida anterior, todavía en el menú.
    controlador.ultima_medicion = MedicionTrazo(
        linea_a=np.array([0.0, 0.0, 1.0, 0.0]),
        linea_b=np.array([0.0, 10.0, 1.0, 0.0]),
        ancho=10.0,
        definicion="rectas",
        centro=np.array([0.0, 5.0, 1.0, 0.0]),
        puntos_a=np.array([[1.0, 1.0]]),
        puntos_b=np.array([[1.0, 9.0]]),
    )
    controlador.ultima_procedencia = Procedencia(
        imagen="prueba.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="operador",
        confianza=None,
    )

    controlador.establecer_geometria(1)  # Recta
    # Ninguna de las dos oportunidades (trazo y fallback) encuentra orillas.
    monkeypatch.setattr(main_controller, "medir_trazo", lambda *_args, **_kwargs: None)

    controlador._tarea_pesada_computacional()

    # Nada de la corrida anterior queda exportable: sin medición no hay nombre
    # sugerido, no hay archivo y el ítem se vuelve insensible.
    assert controlador.ultima_medicion is None
    assert controlador.ultima_procedencia is None
    assert controlador.nombre_sugerido_exportacion("csv") is None
    assert ventana.sensibilidad_export == 1
    assert ventana.exitos == 1


# ---------------------------------------------------------------------------
# S16 — escritura visible del diámetro detectado (#155, R3-001 de #150)
# ---------------------------------------------------------------------------

def test_s16_un_diametro_nuevo_se_escribe_en_el_campo_y_en_el_subtitulo():
    """Con un valor estimado la UI muestra ese valor, no uno de la corrida previa.

    `_actualizar_diametro_detectado` es el único camino que escribe el campo
    visible y el subtítulo del ítem. Sin este test, una regresión que dejara
    el diámetro de la imagen anterior pasaría la suite sin delatarse.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    # La corrida anterior había dejado otro valor en el campo.
    ventana.row_diametro.ajuste.value = 853.3
    controlador.estado_diametro.registrar_detectado(853.3)

    resultado = controlador._actualizar_diametro_detectado(42.5)

    assert controlador.estado_diametro.detectado == 42.5
    assert ventana.row_diametro.ajuste.value == 42.5
    assert ventana.row_diametro.subtitle == "Detectado: 42.5 px"
    # Contrato de `GLib.idle_add`: devolver True lo reprogramaría sin fin.
    assert resultado is False
    # La bandera que distingue la escritura programática del operador se apaga.
    assert controlador._actualizando_diametro is False


@pytest.mark.parametrize("diametro", [None, 0.0, -5.0])
def test_s16_una_corrida_sin_medir_borra_el_valor_visible(diametro):
    """`diametro` nulo o no positivo olvida la estimación también en la UI.

    Es el path «nada medido» de S15: el ítem no puede seguir anunciando un
    diámetro que la corrida acaba de rechazar.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    ventana.row_diametro.ajuste.value = 853.3
    controlador.estado_diametro.registrar_detectado(853.3)

    resultado = controlador._actualizar_diametro_detectado(diametro)

    assert controlador.estado_diametro.detectado is None
    assert ventana.row_diametro.ajuste.value == 0.0
    assert controlador.estado_diametro.valor_visible() == 0.0
    assert ventana.row_diametro.subtitle == "Se estima al procesar"
    assert resultado is False


def test_s16_un_valor_manual_no_se_pisa_aunque_la_corrida_no_mida():
    """Con un diámetro declarado por el operador el campo se respeta.

    Se olvida la estimación interna, pero reescribir el campo borraría la
    decisión del operador; el subtítulo sí se actualiza siempre.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    controlador.estado_diametro.declarar_usuario(20.0)
    ventana.row_diametro.ajuste.value = 20.0
    controlador.estado_diametro.registrar_detectado(853.3)

    resultado = controlador._actualizar_diametro_detectado(None)

    assert controlador.estado_diametro.detectado is None
    assert ventana.row_diametro.ajuste.value == 20.0
    assert controlador.estado_diametro.valor_visible() == 20.0
    assert ventana.row_diametro.subtitle == (
        "Manual: 20.0 px (se omite la estimación)"
    )
    assert resultado is False


def test_s16_un_valor_manual_sobrevive_a_un_diametro_estimado():
    """`es_manual` protege el campo también cuando llega una estimación nueva."""
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    controlador.estado_diametro.declarar_usuario(20.0)
    ventana.row_diametro.ajuste.value = 20.0

    resultado = controlador._actualizar_diametro_detectado(42.5)

    assert controlador.estado_diametro.detectado == 42.5
    assert ventana.row_diametro.ajuste.value == 20.0
    assert ventana.row_diametro.subtitle == (
        "Manual: 20.0 px (se omite la estimación)"
    )
    assert resultado is False


# ---------------------------------------------------------------------------
# #184 — el procesamiento registra la duración de cada etapa y el total
# ---------------------------------------------------------------------------

def _linea_de_tiempos(caplog: pytest.LogCaptureFixture) -> str:
    """Devuelve la única línea del informe de tiempos de la corrida."""
    lineas = [
        registro.getMessage()
        for registro in caplog.records
        if "Tiempos por etapa" in registro.getMessage()
    ]
    assert len(lineas) == 1, lineas
    return lineas[0]


def test_184_la_rama_del_circulo_registra_las_etapas_y_el_total(
    monkeypatch, caplog
):
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.INFO)

    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()

    linea = _linea_de_tiempos(caplog)
    for etapa in (
        "① DerivGauss",
        "② MagFase",
        "③ LinearInterpolation",
        "④ Otsu",
        "⑤ DobleThreshold",
        "⑥ Histéresis",
        "⑦ Barrido de radio",
        "⑦ Acumulador de centros",
        "⑧ Anillo",
        "⑨ Ajuste de círculo",
    ):
        assert etapa in linea, etapa
    assert "total" in linea
    # La rama de recta no corrió, así que no puede aparecer en el informe.
    assert "⑩" not in linea


def test_184_la_rama_de_la_recta_registra_sus_etapas(monkeypatch, caplog):
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.INFO)

    controlador.establecer_geometria(1)  # Recta
    controlador._tarea_pesada_computacional()

    linea = _linea_de_tiempos(caplog)
    assert "⑩ Hough de rectas" in linea
    assert "⑪" in linea
    assert "⑨" not in linea


def test_184_una_corrida_que_falla_tambien_registra_los_tiempos(
    monkeypatch, caplog
):
    """Sin radio dominante la corrida no mide, pero el informe se registra."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.INFO)
    modulos["aproxHough"].estimar_radio_dominante = Mock(
        return_value=(10.0, 5, 0.9)
    )

    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()

    linea = _linea_de_tiempos(caplog)
    assert "⑦ Barrido de radio" in linea
    # Falló antes del anillo: ⑧ no llegó a medirse y no se inventa.
    assert "⑧" not in linea
    assert ventana.exitos == 0


def test_191_el_controlador_pasa_su_cronometro_al_barrido(monkeypatch, caplog):
    """S1: el barrido recibe el MISMO cronómetro que informa la línea de tiempos.

    El modelo ya prueba que emite `⑦.1`-`⑦.3` (`test_191_*` en la etapa 7); esto
    prueba el cableado: si el controlador dejara de pasarlo, el desglose
    desaparecería del informe sin que ninguna prueba del modelo lo note.
    """
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    caplog.set_level(logging.INFO)

    controlador.establecer_geometria(0)  # Círculo
    controlador._tarea_pesada_computacional()

    llamada = modulos["aproxHough"].estimar_radio_dominante.call_args
    assert llamada is not None
    cronometro = llamada.kwargs.get("cronometro")
    assert isinstance(cronometro, main_controller.CronometroEtapas)
    # Es el mismo objeto que produjo la línea registrada: su resumen nombra la
    # etapa ⑦ completa, que envuelve al barrido.
    assert "⑦ Barrido de radio" in cronometro.resumen()
    assert "⑦ Barrido de radio" in _linea_de_tiempos(caplog)


def test_191_el_barrido_no_recibe_cronometro_sin_corrida_del_circulo(
    monkeypatch,
):
    """S1: la rama de la recta no dispara el barrido ni su cronometraje."""
    ventana = _FakeVentana()
    controlador, modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)

    controlador.establecer_geometria(1)  # Recta
    controlador._tarea_pesada_computacional()

    modulos["aproxHough"].estimar_radio_dominante.assert_not_called()


def test_s3_al_abrir_imagen_nueva_se_limpia_el_recorte_anterior(monkeypatch):
    """S3: un recorte viejo no sobrevive a otra imagen (roi-recorte-overlay).

    `recorte_actual` sólo se olvidaba con `_olvidar_medicion`, que la corrida
    en curso comparte: al abrir otro archivo el marco de la imagen anterior
    seguía descontándose de la medición de la nueva. Al abrir, el controlador
    olvida la medición Y el marco; sin arrastre nuevo, la siguiente corrida
    procesa la imagen completa.
    """
    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    controlador.recorte_actual = Recorte(
        matriz=np.zeros((4, 4), dtype=np.uint8), origen=(5, 7)
    )
    # El visor ya limpió su ROI al recibir la imagen nueva (S3): sólo queda
    # la imagen cargada por el puente, sin rectángulo arrastrado.
    ventana.image_container = SimpleNamespace(cargar_imagen=lambda _pixbuf: None)
    controlador.handle.load_GrayImage = Mock(
        return_value=(False, "ok", np.zeros((6, 6), dtype=np.uint8))
    )
    monkeypatch.setattr(
        controlador.handle,
        "recortar_imagen",
        puente_imagen.recortar_imagen,
        raising=False,
    )

    class _Archivo:
        def get_path(self) -> str:
            return "/tmp/otra_imagen.bmp"

    class _Dialogo:
        def open_finish(self, _respuesta):
            return _Archivo()

    controlador.on_file_opened_callback(_Dialogo(), None)

    assert controlador.recorte_actual is None, (
        "abrir otra imagen dejó el marco del recorte anterior"
    )

    # La corrida siguiente, sin arrastre, vuelve a la imagen completa (S3).
    ventana.modo_recorte = 1  # «Rectángulo», pero el visor quedó sin ROI
    ventana.image_container = _FakeContenedorImagen(
        ancho=6, alto=6, x1=0, y1=0, x2=0, y2=0
    )
    recorte = controlador.handle.recortar_imagen(ventana)

    assert recorte is not None
    assert recorte.origen == (0, 0)
    assert recorte.matriz.shape == (6, 6), (
        "sin arrastre la corrida no usó la imagen completa"
    )


# ---------------------------------------------------------------------------
# Multi-trazo (#237): el controlador mide y exporta todos los trazos
# ---------------------------------------------------------------------------

def _medicion_trazo(ancho: float, x_centro: float) -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=np.array([x_centro - ancho / 2, 0.0, 1.0, 0.0]),
        linea_b=np.array([x_centro + ancho / 2, 0.0, 1.0, 0.0]),
        ancho=ancho,
        definicion="rectas",
        centro=np.array([x_centro, 0.0, 1.0, 0.0]),
        puntos_a=np.array([[x_centro - ancho / 2, 1.0]]),
        puntos_b=np.array([[x_centro + ancho / 2, 1.0]]),
    )


def test_multi_trazo_guarda_y_exporta_todos_los_trazos(monkeypatch, tmp_path):
    """S1/S2/S4 (#237): dos pares medidos -> dos mediciones y dos filas."""
    import importlib

    ventana = _FakeVentana()
    controlador, _modulos, _bordes = _controlador(ventana)
    _instalar_idle_sincrono(monkeypatch)
    controlador.establecer_geometria(1)  # Recta

    theta = 0.0
    rhos = np.array([10.0, 30.0, 90.0, 125.0])
    thetas = np.zeros(4)
    conteos = np.array([10, 10, 10, 10])
    semianchuras = np.array([50.0, 50.0, 50.0, 50.0])
    multipar = (theta, rhos, thetas, conteos, semianchuras, [(0, 1), (2, 3)], 50.0)
    paquete = main_controller.__name__.rsplit(".", 2)[0] + ".Procesamiento"
    monkeypatch.setattr(
        importlib.import_module(paquete),
        "mejor_direccion_trazos",
        lambda *_a, **_k: multipar,
    )
    monkeypatch.setattr(
        main_controller,
        "asignar_puntos_a_orillas",
        lambda puntos, *_a, **_k: (
            np.ones(puntos.shape[0], dtype=bool),
            np.ones(puntos.shape[0], dtype=bool),
        ),
    )

    def _medir(puntos, gx, gy, theta_p, *, rhos=None, **_k):
        ancho = 20.0 if rhos == (10.0, 30.0) else 35.0
        return _medicion_trazo(ancho, 20.0 if ancho == 20.0 else 107.5)

    monkeypatch.setattr(main_controller, "medir_trazo", _medir)

    controlador._tarea_pesada_computacional()

    assert [m.ancho for m in controlador.ultimas_mediciones] == [20.0, 35.0]
    assert controlador.ultima_medicion is controlador.ultimas_mediciones[0]
    assert ventana.row_geometria.subtitle is not None
    assert "20.00px" in ventana.row_geometria.subtitle
    assert "35.00px" in ventana.row_geometria.subtitle
    assert ventana.exitos == 1

    destino = tmp_path / "multi.csv"
    ok, mensaje = controlador.exportar_medicion(destino, "csv")
    assert ok, mensaje
    filas = destino.read_text(encoding="utf-8").splitlines()
    assert len(filas) == 3
    assert ",20.000," in filas[1]
    assert ",35.000," in filas[2]
