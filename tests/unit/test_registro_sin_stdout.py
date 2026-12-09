"""El registro de la aplicación va por `logging`, nunca por stdout (deuda 4).

Reglas cubiertas:

- ningún módulo de `src/odin/` escribe con `print`: hay un sistema de registro
  configurado en `bootstrap.py` y las trazas de depuración no deben llegar a la
  salida estándar;
- el visor interactivo registra el recorte solicitado, y no imprime nada durante
  el repintado, que ocurre en cada movimiento del ratón;
- la ventana principal registra el valor del ajuste y no lo imprime.
"""

import inspect
import logging
import sys
from pathlib import Path

import pytest

from src.odin.views.interactive_viewer import VisualizadorInteractivo
from src.odin.views.main_window import OdinMainWindow

RAIZ_FUENTE = Path(__file__).resolve().parents[2] / "src" / "odin"


def test_ningun_modulo_de_la_aplicacion_escribe_por_stdout():
    """La regla completa: `print` prohibido en `src/odin/`, sin excepciones."""
    ofensores: list[str] = []
    for ruta in sorted(RAIZ_FUENTE.rglob("*.py")):
        for numero, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            desnuda = linea.strip()
            if desnuda.startswith("#"):
                continue
            if "print(" in desnuda:
                ofensores.append(f"{ruta.relative_to(RAIZ_FUENTE)}:{numero}: {desnuda}")

    assert not ofensores, "registro por stdout en:\n" + "\n".join(ofensores)


class _Superficie:
    """Doble mínimo de la capa de dibujo: solo necesita aceptar el repintado."""

    def __init__(self) -> None:
        self.repintados = 0

    def queue_draw(self) -> None:
        self.repintados += 1


class _VisorFalso:
    """Estado mínimo que `on_drag_end` consulta y modifica."""

    def __init__(self) -> None:
        self.arrastrando = True
        self.inicio_x = 1.0
        self.inicio_y = 2.0
        self.actual_x = 4.0
        self.actual_y = 6.0
        self.x1 = self.y1 = self.x2 = self.y2 = 0.0
        self.capa_dibujo = _Superficie()


def test_el_visor_registra_el_recorte_sin_imprimir(capsys, caplog):
    """Sustituye al `print` del recorte: mismo dato, canal de registro."""
    visor = _VisorFalso()
    with caplog.at_level(logging.DEBUG, logger="src.odin.views.interactive_viewer"):
        VisualizadorInteractivo.on_drag_end(visor, None, 0.0, 0.0)

    assert capsys.readouterr().out == ""
    mensajes = " ".join(registro.getMessage() for registro in caplog.records)
    assert "X:1.0" in mensajes and "Y:2.0" in mensajes
    assert "Ancho:3.0" in mensajes and "Alto:4.0" in mensajes
    assert visor.capa_dibujo.repintados == 1


def test_la_ventana_registra_el_ajuste_sin_imprimir(capsys, caplog):
    """Sustituye al `print(spinRow.get_value())`: valor etiquetado, no desnudo."""
    class _FilaFalsa:
        def get_value(self) -> float:
            return 20.0

    class _VentanaFalsa:
        sigma = 0

    ventana = _VentanaFalsa()
    with caplog.at_level(logging.DEBUG, logger="src.odin.views.main_window"):
        OdinMainWindow.slider_changed(ventana, _FilaFalsa())

    assert capsys.readouterr().out == ""
    assert ventana.sigma == 20
    mensajes = " ".join(registro.getMessage() for registro in caplog.records)
    assert "20.0" in mensajes


def _conservar_registro_raiz():
    """Devuelve el estado del registro raíz y una función para restaurarlo."""
    raiz = logging.getLogger()
    handlers = list(raiz.handlers)
    nivel = raiz.level

    def restaurar() -> None:
        raiz.handlers[:] = handlers
        raiz.setLevel(nivel)

    return restaurar


def test_el_registro_de_la_aplicacion_queda_configurado_en_info(monkeypatch, tmp_path):
    """El registro configurado en el arranque: INFO por defecto, y llega.

    Antes de este arreglo el raíz quedaba en WARNING sin handlers, así que todos
    los `registro.info` del pipeline se descartaban en silencio: sólo se veía
    `StartupLogger` por stderr.
    """
    from src.odin.bootstrap import configurar_registro

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    restaurar = _conservar_registro_raiz()
    try:
        monkeypatch.delenv("ODIN_LOG_LEVEL", raising=False)
        logging.getLogger().handlers.clear()

        configurar_registro()

        raiz = logging.getLogger()
        assert raiz.handlers, "el registro raíz quedó sin handlers"
        assert raiz.level == logging.INFO

        # El logger real del pipeline: `registro = getLogger(__name__)`.
        registro = logging.getLogger("odin.controllers.main_controller")
        assert registro.getEffectiveLevel() == logging.INFO
        assert registro.isEnabledFor(logging.INFO)

        salida = []
        raiz.handlers[0].stream = type(" _Flujo", (), {"write": lambda _, t: salida.append(t), "flush": lambda _: None})()
        registro.info("corrida medida")
        assert "corrida medida" in "".join(salida)
    finally:
        restaurar()


def test_el_registro_respeta_odin_log_level(monkeypatch, tmp_path):
    """`ODIN_LOG_LEVEL` manda; un valor inválido no rompe el arranque."""
    from src.odin.bootstrap import configurar_registro

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    for valor, esperado in (("DEBUG", logging.DEBUG), ("WARNING", logging.WARNING), ("basura", logging.INFO)):
        restaurar = _conservar_registro_raiz()
        try:
            logging.getLogger().handlers.clear()
            monkeypatch.setenv("ODIN_LOG_LEVEL", valor)
            configurar_registro()
            assert logging.getLogger().level == esperado
        finally:
            restaurar()
            monkeypatch.delenv("ODIN_LOG_LEVEL", raising=False)


def test_el_registro_va_a_stderr_y_a_un_archivo_rotado(monkeypatch, tmp_path):
    """Dos destinos: stderr (terminal) y `log/odin.log` rotado (escritorio).

    Sin terminal, stderr no tiene lector: el archivo es la única forma de auditar
    una corrida lanzada desde el escritorio.
    """
    from src.odin.bootstrap import (
        NOMBRE_ARCHIVO_REGISTRO,
        ROTACION_BYTES,
        ROTACION_COPIAS,
        configurar_registro,
    )

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    monkeypatch.delenv("ODIN_LOG_FILE", raising=False)
    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()

        handlers = logging.getLogger().handlers
        assert len(handlers) == 2
        assert handlers[0].stream is sys.stderr
        assert isinstance(handlers[1], logging.handlers.RotatingFileHandler)
        assert handlers[1].maxBytes == ROTACION_BYTES
        assert handlers[1].backupCount == ROTACION_COPIAS

        logging.getLogger("odin.controllers.main_controller").info("medicion de img200")
        for handler in handlers:
            handler.flush()

        archivo = tmp_path / NOMBRE_ARCHIVO_REGISTRO
        assert archivo.is_file()
        assert "medicion de img200" in archivo.read_text(encoding="utf-8")
    finally:
        restaurar()


def test_el_archivo_de_registro_se_puede_desactivar(monkeypatch, tmp_path):
    """`ODIN_LOG_FILE=0` deja sólo stderr: es lo que usan los tests."""
    from src.odin.bootstrap import configurar_registro

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    monkeypatch.setenv("ODIN_LOG_FILE", "0")
    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()
        assert len(logging.getLogger().handlers) == 1
        assert not list(tmp_path.glob("**/*.log"))
    finally:
        restaurar()
        monkeypatch.delenv("ODIN_LOG_FILE", raising=False)


def test_dos_arranques_no_duplican_handlers(monkeypatch, tmp_path):
    """Llamar dos veces no acumula handlers ni reabre el archivo."""
    from src.odin.bootstrap import configurar_registro

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    monkeypatch.delenv("ODIN_LOG_FILE", raising=False)
    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()
        configurar_registro()
        assert len(logging.getLogger().handlers) == 2
    finally:
        restaurar()


def test_si_el_archivo_no_se_puede_abrir_degrada_sin_romper_el_arranque(monkeypatch, tmp_path):
    """R3-002: la rama `except OSError` existe, se ejerce y degrada el nivel.

    El registro nunca debe impedir el arranque: si `log/` no se puede crear, queda
    sólo la consola y el nivel baja a WARNING en vez de inundar de INFO.
    """
    from src.odin.bootstrap import configurar_registro

    ocupado = tmp_path / "no-es-un-directorio"
    ocupado.write_text("archivo, no directorio", encoding="utf-8")
    monkeypatch.setenv("ODIN_LOG_DIR", str(ocupado))
    monkeypatch.delenv("ODIN_LOG_FILE", raising=False)
    monkeypatch.delenv("ODIN_LOG_LEVEL", raising=False)

    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()

        configurar_registro()  # no debe lanzar

        raiz = logging.getLogger()
        propios = [h for h in raiz.handlers if getattr(h, "_odin_registro", False)]
        assert len(propios) == 1, "debe quedar sólo el handler de consola"
        assert isinstance(propios[0], logging.StreamHandler)
        assert propios[0].stream is sys.stderr
        assert raiz.level == logging.WARNING
    finally:
        restaurar()


def test_el_destino_del_registro_no_es_configurable(monkeypatch, tmp_path):
    """El contrato «nunca stdout» no puede depender del llamador.

    Mientras `stream` exista, cualquier llamador puede pasar `sys.stdout` y
    romper el contrato del módulo: en una app GTK stdout no tiene lector.
    """
    from src.odin.bootstrap import configurar_registro

    assert "stream" not in inspect.signature(configurar_registro).parameters

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    monkeypatch.setenv("ODIN_LOG_FILE", "0")
    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()
        propios = [
            h for h in logging.getLogger().handlers
            if getattr(h, "_odin_registro", False)
        ]
        assert len(propios) == 1
        assert propios[0].stream is sys.stderr
    finally:
        restaurar()
        monkeypatch.delenv("ODIN_LOG_FILE", raising=False)


def test_un_archivo_que_falla_se_reintenta_en_el_siguiente_arranque(monkeypatch, tmp_path):
    """Un fallo al abrir el archivo no debe cerrar la configuración.

    La marca se ponía antes de abrir el archivo: el `OSError` dejaba consola
    marcada y nivel WARNING, y el siguiente arranque no reintentaba aunque el
    directorio ya fuera escribible.
    """
    from src.odin.bootstrap import configurar_registro

    ocupado = tmp_path / "no-es-un-directorio"
    ocupado.write_text("archivo, no directorio", encoding="utf-8")
    monkeypatch.setenv("ODIN_LOG_DIR", str(ocupado))
    monkeypatch.delenv("ODIN_LOG_FILE", raising=False)
    monkeypatch.delenv("ODIN_LOG_LEVEL", raising=False)

    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()
        raiz = logging.getLogger()
        assert raiz.level == logging.WARNING
        assert len(raiz.handlers) == 1

        # El entorno se arregla: el siguiente arranque debe completar el archivo.
        monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path / "log"))
        configurar_registro()

        propios = [h for h in raiz.handlers if getattr(h, "_odin_registro", False)]
        assert len(propios) == 2, "consola + archivo, sin duplicar la consola"
        assert any(
            getattr(h, "_odin_registro_destino", None) == "archivo"
            for h in propios
        )
        assert raiz.level == logging.INFO
        assert (tmp_path / "log" / "odin.log").exists()
    finally:
        restaurar()


def test_cada_handler_propio_declara_su_destino(monkeypatch, tmp_path):
    """El destino se declara en el handler, no se deduce de las marcas.

    Deducir «consola» de «tiene marca propia y no marca de archivo» obliga a
    recordar esa combinación al mantener los handlers: declarar el destino deja
    la intención legible y equivocarse más difícil.
    """
    from src.odin.bootstrap import configurar_registro

    monkeypatch.setenv("ODIN_LOG_DIR", str(tmp_path))
    monkeypatch.delenv("ODIN_LOG_FILE", raising=False)
    restaurar = _conservar_registro_raiz()
    try:
        logging.getLogger().handlers.clear()
        configurar_registro()
        propios = [
            h for h in logging.getLogger().handlers
            if getattr(h, "_odin_registro", False)
        ]
        destinos = sorted(getattr(h, "_odin_registro_destino", "") for h in propios)
        assert destinos == ["archivo", "consola"]
    finally:
        restaurar()


def test_la_traza_de_arranque_es_salida_de_cli_y_va_por_stdout(capsys):
    """Excepción documentada a la regla: la traza de arranque no es el registro.

    `configurar_registro` garantiza stderr para el registro de la aplicación; la
    traza de fases de `StartupLogger` es salida de CLI (`main.py --version`) y su
    destino por defecto es stdout. El test fija esa decisión: cambiarla debe ser
    deliberado, no un efecto colateral de «arreglar» el otro flujo.
    """
    from src.odin.bootstrap import StartupLogger

    StartupLogger().log("ENV_PROBE", "INFO", "traza de arranque")

    capturado = capsys.readouterr()
    assert "traza de arranque" in capturado.out
    assert capturado.err == ""
