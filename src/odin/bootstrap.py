"""
Infraestructura de arranque estructurado para ODIN.
Proporciona logging homogéneo, detección de entorno, carga de módulos,
validación de display y orquestación completa del bootstrap.
"""

import sys
import os
import time
import logging
import logging.handlers
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, TextIO
import importlib

# Asegurar que la raíz del repo esté en el path para importar
# los módulos de odin/ en lugar de los legacy.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


# Constantes de fases y niveles de log
FASES = ("ENV_PROBE", "MODULE_LOAD", "DISPLAY_VALID", "WINDOW_INIT")
NIVELES = ("INFO", "WARNING", "ERROR")
LOG_FORMAT = "[ODIN] {fase} | {nivel} | {mensaje}\n"
MAX_MSG_LEN = 500
MAX_WARN_LEN = 200

# Registro de la aplicación (distinto del arranque estructurado de StartupLogger).
# Las trazas del pipeline van por `logging` hacia stderr, nunca a stdout: en una
# app GTK, stdout no tiene lector (deuda 4, ver test_registro_sin_stdout.py).
VARIABLE_NIVEL_REGISTRO = "ODIN_LOG_LEVEL"
VARIABLE_DIR_REGISTRO = "ODIN_LOG_DIR"
VARIABLE_ARCHIVO_REGISTRO = "ODIN_LOG_FILE"
NIVEL_REGISTRO_DEFECTO = "INFO"
DIR_REGISTRO_DEFECTO = "log"
NOMBRE_ARCHIVO_REGISTRO = "odin.log"
ROTACION_BYTES = 5 * 1024 * 1024
ROTACION_COPIAS = 3
FORMATO_REGISTRO = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
# Sólo estos valores explícitos apagan el archivo; la variable ausente lo deja
# encendido (ausente != cadena vacía).
VALORES_APAGADO = ("0", "false", "no", "off")
# Marca en los handlers propios: la idempotencia no depende de que el raíz esté
# vacío, porque pytest y otras librerías añaden handlers ajenos.
MARCA_HANDLER = "_odin_registro"
# Destino declarado en cada handler propio. Se guarda explícito en vez de deducirlo
# de la combinación de marcas: quien mantenga los handlers lee la intención sin
# tener que recordar qué combinación significa «consola» y cuál «archivo».
MARCA_DESTINO = "_odin_registro_destino"
DESTINO_CONSOLA = "consola"
DESTINO_ARCHIVO = "archivo"


def configurar_renderizador_wsl(
    entorno: dict[str, str] | None = None,
    ruta_dxg: Path = Path("/dev/dxg"),
    ruta_lib_wsl: Path = Path("/usr/lib/wsl/lib"),
    ruta_runtime_wslg: Path = Path("/mnt/wslg/runtime-dir"),
) -> dict[str, str]:
    """Configura GL sobre D3D12 en WSL2/Docker con `/dev/dxg` si no hay renderer fijado.

    En Linux nativo (sin `/dev/dxg`) o cuando el usuario ya fijó `GSK_RENDERER`
    (p. ej. perfil CPU Cairo), no modifica el entorno. Devuelve las variables
    asignadas para facilitar pruebas e inspección.
    """
    env = os.environ if entorno is None else entorno
    asignadas: dict[str, str] = {}
    if env.get("GSK_RENDERER"):
        return asignadas
    if not ruta_dxg.exists():
        return asignadas

    env["GSK_RENDERER"] = "gl"
    asignadas["GSK_RENDERER"] = "gl"
    if not env.get("GALLIUM_DRIVER"):
        env["GALLIUM_DRIVER"] = "d3d12"
        asignadas["GALLIUM_DRIVER"] = "d3d12"
    if ruta_lib_wsl.is_dir():
        actual = env.get("LD_LIBRARY_PATH", "")
        rutas = [r for r in actual.split(":") if r]
        if str(ruta_lib_wsl) not in rutas:
            nuevo = f"{ruta_lib_wsl}:{actual}" if actual else str(ruta_lib_wsl)
            env["LD_LIBRARY_PATH"] = nuevo
            asignadas["LD_LIBRARY_PATH"] = nuevo
    # En Docker bajo WSLg el socket Wayland vive en /mnt/wslg/runtime-dir.
    if ruta_runtime_wslg.is_dir():
        wayland = env.get("WAYLAND_DISPLAY", "wayland-0")
        runtime_actual = env.get("XDG_RUNTIME_DIR", "")
        socket_actual = Path(runtime_actual) / wayland if runtime_actual else None
        if socket_actual is None or not socket_actual.exists():
            env["XDG_RUNTIME_DIR"] = str(ruta_runtime_wslg)
            asignadas["XDG_RUNTIME_DIR"] = str(ruta_runtime_wslg)
    return asignadas


def _ruta_archivo_registro(archivo: str | Path | None) -> Path | None:
    """Ruta del archivo de registro, o None si el archivo está desactivado."""
    if archivo is not None:
        return Path(archivo)
    valor = os.environ.get(VARIABLE_ARCHIVO_REGISTRO, "1").strip().lower()
    if valor in VALORES_APAGADO:
        return None
    directorio = os.environ.get(VARIABLE_DIR_REGISTRO, DIR_REGISTRO_DEFECTO)
    # Relativa a la raíz del repo: bootstrap.py vive en <repo>/src/odin/.
    base = Path(__file__).resolve().parents[2]
    return base / directorio / NOMBRE_ARCHIVO_REGISTRO


def _es_handler_consola(handler: logging.Handler) -> bool:
    """True si el handler es la consola propia de ODIN (destino declarado)."""
    return getattr(handler, MARCA_DESTINO, None) == DESTINO_CONSOLA


def _es_handler_archivo(handler: logging.Handler) -> bool:
    """True si el handler es el archivo propio de ODIN (destino declarado)."""
    return getattr(handler, MARCA_DESTINO, None) == DESTINO_ARCHIVO


def configurar_registro(archivo: str | Path | None = None) -> logging.Logger:
    """Configura el registro raíz de la aplicación y lo devuelve.

    Sin esta llamada el raíz queda en WARNING y sin handlers, así que todos los
    `registro.info` del pipeline se descartan en silencio.

    - Nivel: `ODIN_LOG_LEVEL` (INFO por defecto); un valor desconocido cae a INFO
      en vez de romper el arranque.
    - Destinos: stderr siempre (útil al lanzar desde terminal) y además un archivo
      rotado en `log/odin.log` (útil al lanzar desde el escritorio, donde stderr
      no tiene lector). Nunca stdout: la consola no es configurable, así que ese
      contrato no depende del llamador. `archivo` sólo decide el destino del
      archivo; `None` deja que lo resuelvan `ODIN_LOG_DIR` y `ODIN_LOG_FILE`.
    - `ODIN_LOG_DIR` mueve el directorio; `ODIN_LOG_FILE=0` desactiva el archivo.
    - Idempotente en dos pasos: `MARCA_HANDLER` identifica los handlers de ODIN
      (pytest y otras librerías añaden los suyos) y `MARCA_DESTINO` decide cuál de
      los dos ya existe (`consola` o `archivo`). Una segunda llamada no duplica
      ninguno; si un intento anterior no pudo abrir el archivo, el siguiente lo
      reintenta y recupera el nivel pedido.
    """
    nombre_nivel = os.environ.get(
        VARIABLE_NIVEL_REGISTRO, NIVEL_REGISTRO_DEFECTO
    ).upper()
    nivel = logging.getLevelNamesMapping().get(nombre_nivel)
    if not isinstance(nivel, int):
        nivel = logging.INFO

    raiz = logging.getLogger()
    nivel_final = nivel
    formato = logging.Formatter(FORMATO_REGISTRO)

    # Consola y archivo se marcan por separado con su destino declarado: un fallo
    # al abrir el archivo no puede dejar la configuración marcada como completa.
    if not any(_es_handler_consola(handler) for handler in raiz.handlers):
        consola = logging.StreamHandler(sys.stderr)
        consola.setFormatter(formato)
        setattr(consola, MARCA_HANDLER, True)
        setattr(consola, MARCA_DESTINO, DESTINO_CONSOLA)
        raiz.addHandler(consola)

    ruta = _ruta_archivo_registro(archivo)
    if ruta is not None and not any(
        _es_handler_archivo(handler) for handler in raiz.handlers
    ):
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            fichero = logging.handlers.RotatingFileHandler(
                ruta,
                maxBytes=ROTACION_BYTES,
                backupCount=ROTACION_COPIAS,
                encoding="utf-8",
            )
            fichero.setFormatter(formato)
            setattr(fichero, MARCA_HANDLER, True)
            setattr(fichero, MARCA_DESTINO, DESTINO_ARCHIVO)
            raiz.addHandler(fichero)
        except OSError as error:
            # El registro nunca debe impedir el arranque de la aplicación.
            # Queda sólo la consola y el nivel baja a WARNING: sin archivo,
            # tampoco tiene sentido inundar de INFO la consola. Sin handler de
            # archivo declarado, el siguiente arranque lo reintenta.
            nivel_final = logging.WARNING
            raiz.warning(
                "no se pudo abrir el registro en %s: %s", ruta, error
            )

    raiz.setLevel(nivel_final)
    return raiz

# Orden canónico de importación de la suite de preprocesamiento
# Tuplas: (alias público, ruta completa del módulo en odin/)
PREPROCESAMIENTO_SUITE_ORDER = (
    ("kernelSeparable", "odin.Preprocesamiento.models.deri_gauss"),
    ("MagnitudGradiente", "odin.Preprocesamiento.models.mag_fase"),
    ("NonMaxSup", "odin.Procesamiento.models.non_max_sup"),
    ("Otsu", "odin.Procesamiento.models.otsu_rosin"),
    ("DoubleTh", "odin.Procesamiento.models.edge_track_hyst"),
    ("aproxHough", "odin.Procesamiento.models.hough_circles"),
    ("circleFilter", "odin.Ajustes.models.find_circle"),
    ("LSC", "odin.Ajustes.models.circulo_simple"),
    ("AjusteCirculo", "odin.Ajustes.models.ajuste_circulo"),
    ("HoughLineas", "odin.Procesamiento.models.hough_lineas"),
    ("LineaRobusta", "odin.Ajustes.models.linea_robusta"),
)


@dataclass
class EnvironmentResult:
    """Resultado de la detección de entorno."""
    env_type: str  # "WSL2" | "NATIVE_LINUX" | "DOCKER"
    base_path: Path
    detection_ms: float


@dataclass
class ModuleResult:
    """Resultado de la carga de módulos."""
    preprocesamiento: dict[str, Any]
    handle: Any
    mode: Literal["SCRIPT", "PACKAGE"]


@dataclass
class DisplayResult:
    """Resultado de la validación de display."""
    display: Any
    backend_name: str


@dataclass
class BootstrapResult:
    """Resultado completo del bootstrap."""
    env: EnvironmentResult
    modules: ModuleResult
    logger: "StartupLogger"


class StartupLogger:
    """Traza de arranque con formato canónico, a stdout por defecto.

    No confundir con el registro de la aplicación (`configurar_registro`), que va
    siempre por stderr: esta traza es **salida de CLI** (`python3 main.py
    --version` muestra las fases al usuario) y por eso su destino por defecto es
    stdout. Al lanzar la GUI desde el escritorio esa salida no tiene lector, y
    quien necesite auditoría tiene el archivo `log/odin.log`.
    """

    def __init__(self, stream: TextIO | None = None) -> None:
        self.stream = stream or sys.stdout

    def log(self, fase: str, nivel: str, mensaje: str) -> None:
        """
        Emite una entrada de log con formato canónico.

        Formato: [ODIN] <fase> | <nivel> | <mensaje>\n
        - fase: una de ENV_PROBE, MODULE_LOAD, DISPLAY_VALID, WINDOW_INIT
        - nivel: INFO, WARNING, ERROR
        - mensaje: truncado a 200 caracteres si el nivel es WARNING (R5.3),
          500 en INFO y ERROR (R5.1, R5.4)
        - UTF-8, exactamente un \n por línea
        """
        if fase not in FASES:
            raise ValueError(f"Fase inválida: {fase}. Debe ser una de {FASES}")
        if nivel not in NIVELES:
            raise ValueError(f"Nivel inválido: {nivel}. Debe ser uno de {NIVELES}")

        # Truncar mensaje: las advertencias tienen un límite más corto (R5.3)
        limite = MAX_WARN_LEN if nivel == "WARNING" else MAX_MSG_LEN
        mensaje = mensaje[:limite]

        linea = LOG_FORMAT.format(fase=fase, nivel=nivel, mensaje=mensaje)

        try:
            self.stream.write(linea)
            self.stream.flush()
        except OSError:
            # Fallback a stderr
            try:
                sys.stderr.write(linea)
                sys.stderr.flush()
            except OSError:
                pass
            sys.exit(1)

    def log_phase_complete(self, fase: str, duracion_ms: float) -> None:
        """
        Emite una entrada INFO con la fase y su duración en milisegundos
        con exactamente un decimal.
        """
        if fase not in FASES:
            raise ValueError(f"Fase inválida: {fase}. Debe ser una de {FASES}")

        mensaje = f"{fase} completado en {duracion_ms:.1f} ms"
        self.log(fase, "INFO", mensaje)


class EnvironmentProbe:
    """Detecta el entorno de ejecución y resuelve la ruta base de archivos."""

    def __init__(self, logger: StartupLogger) -> None:
        self.logger = logger

    def _classify(self, release: str, dockerenv_path: Path) -> str:
        """Clasifica el entorno: DOCKER > WSL2 > NATIVE_LINUX."""
        if dockerenv_path.exists():
            return "DOCKER"
        if "microsoft" in release.lower():
            return "WSL2"
        return "NATIVE_LINUX"

    @staticmethod
    def _resolve_base_path(env_type: str, username: str) -> Path:
        """Resuelve la ruta base con cascada de prioridades.

        Nota: `env_type` se conserva en la firma (API pública, tests la usan
        posicional), pero no altera la cascada: es un placeholder.
        """
        # Todas las rutas usan /home/ (Linux nativo) por rendimiento en WSL2.
        # /workspaces/ODIN es el workspace canónico del devcontainer (DOCKER),
        # donde la imagen monta el repo y no existe /home/<usuario>.
        candidatos = [
            Path(f"/home/{username}/proyectos/ODIN"),
            Path("/workspaces/ODIN"),
            Path(f"/home/{username}"),
            Path.home(),
        ]
        for candidato in candidatos:
            if candidato.exists() and candidato.is_dir():
                return candidato
        # Fallback garantizado (Path.home() siempre existe)
        return Path.home()

    def detect(self) -> EnvironmentResult:
        """Ejecuta la detección completa del entorno."""
        t0 = time.monotonic()

        # Obtener username
        try:
            username = os.getlogin()
        except (OSError, AttributeError):
            username = Path.home().name

        # Clasificar entorno. `os.uname()` no existe fuera de POSIX y puede
        # lanzar; en ese caso no hay release que contenga "microsoft" y el
        # entorno se clasifica como NATIVE_LINUX (R3.1), conservando la
        # prioridad de DOCKER que resuelve `_classify`.
        try:
            release = os.uname().release
        except (AttributeError, OSError):
            release = ""

        env_type = self._classify(release, Path("/.dockerenv"))

        # Resolver ruta base
        base_path = self._resolve_base_path(env_type, username)

        detection_ms = (time.monotonic() - t0) * 1000

        # Log WARNING si detección > 200ms
        if detection_ms > 200:
            self.logger.log(
                "ENV_PROBE",
                "WARNING",
                f"Detección de entorno superó 200 ms: {detection_ms:.1f} ms"
            )

        # Log INFO con resultado
        self.logger.log(
            "ENV_PROBE",
            "INFO",
            f"Entorno: {env_type}, base_path: {base_path}"
        )

        return EnvironmentResult(
            env_type=env_type,
            base_path=base_path,
            detection_ms=detection_ms
        )


class ModuleLoader:
    """Carga y valida los módulos de preprocesamiento y utilidades."""

    def __init__(self, logger: StartupLogger, package_context: str | None) -> None:
        self.logger = logger
        self.package_context = package_context

    def _detect_mode(self) -> Literal["SCRIPT", "PACKAGE"]:
        """Detecta el modo de ejecución basado en __package__."""
        if self.package_context is not None and self.package_context != "":
            return "PACKAGE"
        return "SCRIPT"

    def load(self) -> ModuleResult:
        """Carga todos los módulos requeridos en orden."""
        mode = self._detect_mode()

        # Log modo detectado
        self.logger.log(
            "MODULE_LOAD",
            "INFO",
            f"Modo de ejecución: {mode}"
        )

        preprocesamiento = {}

        # Importar Preprocesamiento_Suite en orden
        for alias, modulo_ruta in PREPROCESAMIENTO_SUITE_ORDER:
            try:
                modulo = importlib.import_module(modulo_ruta)

                preprocesamiento[alias] = modulo
                self.logger.log("MODULE_LOAD", "INFO", f"{alias}: OK")

            except ImportError as e:
                self.logger.log(
                    "MODULE_LOAD",
                    "ERROR",
                    f"Fallo al importar {modulo_ruta}: {e}"
                )
                raise RuntimeError(
                    f"No se pudo cargar el módulo {alias} ({modulo_ruta}) "
                    f"en modo {mode}: {e}"
                ) from e

        # Importar Handle_Module
        try:
            handle = importlib.import_module("odin.utils.handleImage")

            self.logger.log("MODULE_LOAD", "INFO", "Handle_Module: OK")

        except ImportError as e:
            self.logger.log(
                "MODULE_LOAD",
                "ERROR",
                f"Fallo al importar Handle_Module: {e}"
            )
            raise RuntimeError(f"Handle_Module no disponible en modo {mode}: {e}") from e

        # Log módulos resueltos
        self.logger.log(
            "MODULE_LOAD",
            "INFO",
            f"Módulos resueltos: {', '.join(preprocesamiento.keys())}, handle"
        )

        return ModuleResult(
            preprocesamiento=preprocesamiento,
            handle=handle,
            mode=mode
        )


class DisplayValidator:
    """Valida la disponibilidad de un display GDK."""

    def __init__(self, logger: StartupLogger) -> None:
        self.logger = logger

    def validate(self) -> DisplayResult:
        """Valida que exista un display GDK disponible."""
        import gi
        gi.require_version('Gtk', '4.0')
        gi.require_version('Gdk', '4.0')
        from gi.repository import Gdk

        display = Gdk.Display.get_default()

        if display is None:
            error_msg = (
                "Display_Validator: no se encontró un display GDK disponible.\n"
                "Acción recomendada: Verifique que DISPLAY o WAYLAND_DISPLAY estén configurados.\n"
            )
            sys.stderr.write(f"[ODIN] DISPLAY_VALID | ERROR | {error_msg}")
            sys.stderr.flush()
            sys.exit(1)

        backend_name = type(display).__name__
        self.logger.log("DISPLAY_VALID", "INFO", f"Backend GDK: {backend_name}")

        return DisplayResult(display=display, backend_name=backend_name)


def run_bootstrap(package_context: str | None = None) -> BootstrapResult:
    """Orquesta el bootstrap completo de ODIN."""
    logger = StartupLogger()
    # Componente en curso para el ERROR de R5.4. Solo cubre las fases que
    # corren dentro de este try (ENV_PROBE y MODULE_LOAD); DisplayValidator
    # se ejecuta en on_activate, fuera, con su propio sys.exit(1). Si se
    # añade una fase aquí, DEBE asignar esta variable antes de ejecutarse.
    componente = "EnvironmentProbe"

    try:
        # Fase 1: ENV_PROBE
        t0 = time.monotonic()
        env_probe = EnvironmentProbe(logger)
        env = env_probe.detect()
        logger.log_phase_complete("ENV_PROBE", (time.monotonic() - t0) * 1000)

        # Fase 2: MODULE_LOAD
        componente = "ModuleLoader"
        t0 = time.monotonic()
        module_loader = ModuleLoader(logger, package_context)
        modules = module_loader.load()
        logger.log_phase_complete("MODULE_LOAD", (time.monotonic() - t0) * 1000)

        # Fase 3 y 4 se ejecutan más tarde (en on_activate y MainWindow)

        return BootstrapResult(env=env, modules=modules, logger=logger)

    except Exception as e:
        logger.log(
            "WINDOW_INIT",
            "ERROR",
            f"{componente}: {type(e).__name__}: {e}"
        )
        sys.exit(1)
