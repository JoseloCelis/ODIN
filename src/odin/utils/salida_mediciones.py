"""Escritura de mediciones a CSV y XLSX: la salida del instrumento.

No es capa de modelo: hace I/O de archivo. Vive fuera de `models/` a propósito
(`odd/tasks/fase3-salida.md`, S12).

Contrato (S2, S3, S8, S11):
  - Un escritor por geometría y ningún camino que acepte las dos: mezclar el
    círculo con la línea es un error de tipo, no un descuido de formato.
  - CSV según RFC 4180: coma como separador de campos, comilla doble para el
    campo que la necesite, CRLF, cabecera en la primera línea, sin filas vacías
    al final, UTF-8 sin BOM.
  - Números con punto decimal (es-MX), sin separador de miles, tres decimales
    fijos y sin notación científica.
  - `Procedencia` registra quién decidió la geometría (`operador` o
    `automatico`) y con qué confianza; es lo único que el archivo dice de sí
    mismo además de los valores medidos.
  - La definición que produjo el ancho viaja como última columna
    (`definicion`, `perfil` o `rectas`): un número sin su procedencia no es
    auditable (#214). Las 15 columnas previas no cambian de orden ni de valor.
  - XLSX: mismas columnas y mismos valores, pero con los números como números
    (formato `0.000` en la celda, no texto) para que el operador pueda sumar
    una columna en Excel. El import de `xlsxwriter` es perezoso: la aplicación
    no paga su costo si nadie exporta.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from ..Ajustes.models import MedicionCirculo, MedicionTrazo

SEPARADOR = ","
FIN_DE_LINEA = "\r\n"
DECIMALES = 3

GEOMETRIAS = ("circulos", "lineas")

EXTENSIONES = ("csv", "xlsx")

ORIGENES = ("operador", "automatico")

COLUMNAS_CIRCULOS = (
    "fecha_hora",
    "imagen",
    "origen",
    "confianza",
    "radio_px",
    "centro_x_px",
    "centro_y_px",
    "pv_px",
    "cobertura",
    "hueco_deg",
)

COLUMNAS_LINEAS = (
    "fecha_hora",
    "imagen",
    "origen",
    "confianza",
    "ancho_px",
    "centro_x_px",
    "centro_y_px",
    "orilla_a_x_px",
    "orilla_a_y_px",
    "orilla_a_cos_x",
    "orilla_a_cos_y",
    "orilla_b_x_px",
    "orilla_b_y_px",
    "orilla_b_cos_x",
    "orilla_b_cos_y",
    "definicion",
)

# Un tipo por columna, en el mismo orden que su `COLUMNAS_*`. El test que compara
# largos impide que las dos listas se desfasen en silencio.
TIPOS_CIRCULOS = (
    "texto",
    "texto",
    "texto",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
)

TIPOS_LINEAS = (
    "texto",
    "texto",
    "texto",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "numero",
    "texto",
)

FORMATO_DECIMAL = "0.000"


@dataclass(frozen=True, slots=True)
class Procedencia:
    """De dónde salió la medición que se va a escribir.

    Attributes:
        imagen (str): Nombre del archivo medido, tal como lo eligió el operador.
        fecha_hora (str): Marca temporal de la corrida, en ISO 8601.
        origen (str): `operador` o `automatico`. `indeterminado` no se escribe:
            sin decisión de geometría no hubo medición (S10).
        confianza (float | None): Confianza del clasificador en `[0, 1]`.
            Obligatoria cuando decidió el clasificador y ausente cuando decidió
            el operador, que es cuando no hubo consulta.
    """

    imagen: str
    fecha_hora: str
    origen: str
    confianza: float | None

    def __post_init__(self) -> None:
        if not isinstance(self.imagen, str) or not self.imagen.strip():
            raise ValueError("Procedencia.imagen:: el nombre de la imagen no puede venir vacío")
        if not isinstance(self.fecha_hora, str) or not self.fecha_hora.strip():
            raise ValueError("Procedencia.fecha_hora:: la marca temporal no puede venir vacía")
        if self.origen not in ORIGENES:
            raise ValueError(
                f"Procedencia.origen:: debe ser uno de {ORIGENES}; recibido {self.origen!r}"
            )

        if self.origen == "operador":
            if self.confianza is not None:
                raise ValueError(
                    "Procedencia.confianza:: debe quedar vacía cuando la geometría "
                    "la fijó el operador, porque no hubo consulta al clasificador"
                )
            return

        if self.confianza is None:
            raise ValueError(
                "Procedencia.confianza:: es obligatoria cuando la geometría la "
                "decidió el clasificador"
            )

        confianza = float(self.confianza)
        if not 0.0 <= confianza <= 1.0:
            raise ValueError(
                f"Procedencia.confianza:: debe estar en [0, 1]; recibida {confianza}"
            )
        object.__setattr__(self, "confianza", confianza)


def _numero(valor: float | None) -> str:
    """Formatea un valor para el archivo: tres decimales, punto, sin signo inútil."""
    if valor is None:
        return ""

    texto = f"{float(valor):.{DECIMALES}f}"

    # Un residual de -1e-9 formatea como "-0.000"; el archivo no debe declarar
    # un signo que el número no tiene.
    if texto.startswith("-") and float(texto) == 0.0:
        texto = texto[1:]

    return texto


def _escribir(destino: Path | str, columnas: tuple[str, ...], valores: list[str]) -> None:
    """Escribe cabecera y una fila, sin crear directorios ni agregar líneas vacías."""
    _escribir_filas(destino, columnas, [valores])


def _escribir_filas(
    destino: Path | str,
    columnas: tuple[str, ...],
    filas: list[list[str]],
) -> None:
    """Escribe cabecera y N filas (una por trazo), sin líneas vacías extra."""
    buffer = io.StringIO(newline="")
    escritor = csv.writer(
        buffer,
        delimiter=SEPARADOR,
        lineterminator=FIN_DE_LINEA,
        quoting=csv.QUOTE_MINIMAL,
    )
    escritor.writerow(columnas)
    for valores in filas:
        escritor.writerow(valores)

    texto = buffer.getvalue()
    if texto.endswith(FIN_DE_LINEA):
        texto = texto[: -len(FIN_DE_LINEA)]

    Path(destino).write_text(texto, encoding="utf-8", newline="")


def _celdas_circulos(medicion: MedicionCirculo, procedencia: Procedencia) -> list[object]:
    """Valores de una fila de círculo, en el orden de `COLUMNAS_CIRCULOS`.

    Es la única definición de ese orden: el CSV la formatea y el XLSX la escribe
    con sus tipos, así que las dos salidas no pueden desfasarse.
    """
    return [
        procedencia.fecha_hora,
        procedencia.imagen,
        procedencia.origen,
        procedencia.confianza,
        medicion.radio_ajustado,
        float(medicion.centro[0]),
        float(medicion.centro[1]),
        medicion.pv,
        medicion.cobertura,
        medicion.hueco_deg,
    ]


def _celdas_lineas(medicion: MedicionTrazo, procedencia: Procedencia) -> list[object]:
    """Valores de una fila de trazo, en el orden de `COLUMNAS_LINEAS`."""
    linea_a = medicion.linea_a
    linea_b = medicion.linea_b
    centro = medicion.centro

    return [
        procedencia.fecha_hora,
        procedencia.imagen,
        procedencia.origen,
        procedencia.confianza,
        medicion.ancho,
        float(centro[0]),
        float(centro[1]),
        float(linea_a[0]),
        float(linea_a[1]),
        float(linea_a[2]),
        float(linea_a[3]),
        float(linea_b[0]),
        float(linea_b[1]),
        float(linea_b[2]),
        float(linea_b[3]),
        # Última columna (#214): el lector por índice de las 15 previas no
        # se entera de que la lista creció.
        medicion.definicion,
    ]


def _a_texto(celdas: list[object]) -> list[str]:
    """Convierte las celdas al texto del CSV: número con tres decimales, vacío si falta.

    Cualquier valor que no sea texto se formatea como número, así que un
    `np.float32` que venga del ajuste no se cuela con `str()` y pierde los
    decimales.
    """
    texto: list[str] = []
    for celda in celdas:
        if isinstance(celda, str):
            texto.append(celda)
        elif celda is None:
            texto.append("")
        else:
            texto.append(_numero(float(celda)))
    return texto


def _cargar_xlsxwriter() -> ModuleType:
    """Importa `xlsxwriter` sólo cuando alguien exporta.

    Raises:
        RuntimeError: si el paquete no está instalado en el sistema.
    """
    try:
        import xlsxwriter
    except ModuleNotFoundError as error:  # pragma: no cover - depende del sistema
        raise RuntimeError(
            "exportar a XLSX necesita el paquete del sistema python3-xlsxwriter "
            "(apt install python3-xlsxwriter)"
        ) from error

    return xlsxwriter


def _escribir_xlsx(
    destino: Path | str,
    hoja: str,
    columnas: tuple[str, ...],
    tipos: tuple[str, ...],
    celdas: list[object],
) -> None:
    """Escribe una hoja con cabecera y una fila, respetando el tipo de cada columna."""
    _escribir_xlsx_filas(destino, hoja, columnas, tipos, [celdas])


def _escribir_xlsx_filas(
    destino: Path | str,
    hoja: str,
    columnas: tuple[str, ...],
    tipos: tuple[str, ...],
    filas: list[list[object]],
) -> None:
    """Escribe una hoja con cabecera y N filas, respetando el tipo de cada columna."""
    libro = _cargar_xlsxwriter().Workbook(str(destino))
    try:
        planilla = libro.add_worksheet(hoja)
        formato = libro.add_format({"num_format": FORMATO_DECIMAL})

        planilla.write_row(0, 0, list(columnas))

        for numero_fila, celdas in enumerate(filas, start=1):
            for columna, (tipo, celda) in enumerate(zip(tipos, celdas, strict=True)):
                if tipo != "numero":
                    planilla.write_string(numero_fila, columna, str(celda))
                    continue

                if celda is None:
                    planilla.write_blank(numero_fila, columna, None, formato)
                    continue

                valor = float(celda)
                # El libro guarda el mismo número que el CSV (tres decimales) y el
                # formato lo muestra; así las dos salidas no dicen cosas distintas.
                redondeado = round(valor, DECIMALES)
                # Un residual de -1e-9 no debe llegar como cero negativo a la celda.
                planilla.write_number(
                    numero_fila, columna, 0.0 if redondeado == 0.0 else redondeado, formato
                )
    finally:
        libro.close()


def _normalizar_trazos(
    medicion: MedicionTrazo | list[MedicionTrazo],
) -> list[MedicionTrazo]:
    """Acepta un `MedicionTrazo` o una lista de ellos y devuelve siempre lista."""
    if isinstance(medicion, MedicionTrazo):
        return [medicion]
    if isinstance(medicion, (list, tuple)):
        trazos = list(medicion)
        for trazo in trazos:
            if not isinstance(trazo, MedicionTrazo):
                raise TypeError(
                    "salida_mediciones:: se esperaba MedicionTrazo o una lista "
                    f"de MedicionTrazo; recibido {type(trazo).__name__}"
                )
        return trazos
    raise TypeError(
        "salida_mediciones:: se esperaba MedicionTrazo o una lista de "
        f"MedicionTrazo; recibido {type(medicion).__name__}"
    )



def escribir_circulos_csv(
    medicion: MedicionCirculo,
    procedencia: Procedencia,
    destino: Path | str,
) -> None:
    """Escribe la medición de un círculo, y sólo de un círculo.

    Raises:
        TypeError: si la medición no es de un círculo (la mezcla es un error de
            tipo, no un formato tolerado).
    """
    if not isinstance(medicion, MedicionCirculo):
        raise TypeError(
            "escribir_circulos_csv:: se esperaba MedicionCirculo; recibido "
            f"{type(medicion).__name__}"
        )

    valores = _a_texto(_celdas_circulos(medicion, procedencia))
    _escribir(destino, COLUMNAS_CIRCULOS, valores)


def escribir_circulos_xlsx(
    medicion: MedicionCirculo,
    procedencia: Procedencia,
    destino: Path | str,
) -> None:
    """Escribe la medición de un círculo como libro de Excel de una hoja.

    Raises:
        TypeError: si la medición no es de un círculo.
        RuntimeError: si `xlsxwriter` no está instalado.
    """
    if not isinstance(medicion, MedicionCirculo):
        raise TypeError(
            "escribir_circulos_xlsx:: se esperaba MedicionCirculo; recibido "
            f"{type(medicion).__name__}"
        )

    _escribir_xlsx(
        destino,
        "circulos",
        COLUMNAS_CIRCULOS,
        TIPOS_CIRCULOS,
        _celdas_circulos(medicion, procedencia),
    )


def escribir_lineas_xlsx(
    medicion: MedicionTrazo | list[MedicionTrazo],
    procedencia: Procedencia,
    destino: Path | str,
) -> None:
    """Escribe uno o varios trazos como libro de Excel: una fila por trazo.

    Raises:
        TypeError: si la medición no es de un trazo (ni lista de trazos).
        RuntimeError: si `xlsxwriter` no está instalado.
    """
    trazos = _normalizar_trazos(medicion)
    _escribir_xlsx_filas(
        destino,
        "lineas",
        COLUMNAS_LINEAS,
        TIPOS_LINEAS,
        [_celdas_lineas(trazo, procedencia) for trazo in trazos],
    )


def escribir_lineas_csv(
    medicion: MedicionTrazo | list[MedicionTrazo],
    procedencia: Procedencia,
    destino: Path | str,
) -> None:
    """Escribe uno o varios trazos, con los cosenos directores de cada orilla.

    Con una lista escribe una fila de datos por trazo; con un único trazo el
    archivo es byte a byte el de siempre.

    Raises:
        TypeError: si la medición no es de un trazo (ni lista de trazos).
    """
    trazos = _normalizar_trazos(medicion)
    filas = [
        _a_texto(_celdas_lineas(trazo, procedencia)) for trazo in trazos
    ]
    _escribir_filas(destino, COLUMNAS_LINEAS, filas)


def nombre_sugerido(geometria: str, imagen: str, marca: str, extension: str = "csv") -> str:
    """Nombre de archivo propuesto: geometría, imagen y marca temporal.

    El nombre declara la geometría porque el archivo no la mezcla: es el único
    lugar donde esa información aparece una sola vez.

    Args:
        geometria (str): `circulos` o `lineas`.
        imagen (str): Ruta o nombre de la imagen medida; se usa sólo el tallo.
        marca (str): Marca temporal ya formateada por quien llama.
        extension (str): `csv` (por defecto) o `xlsx`.
    """
    if geometria not in GEOMETRIAS:
        raise ValueError(
            f"nombre_sugerido:: la geometría debe ser una de {GEOMETRIAS}; "
            f"recibida {geometria!r}"
        )

    if extension not in EXTENSIONES:
        raise ValueError(
            f"nombre_sugerido:: la extensión debe ser una de {EXTENSIONES}; "
            f"recibida {extension!r}"
        )

    tallo = Path(imagen).stem
    limpio = "".join(caracter if caracter.isalnum() or caracter in "-_." else "_" for caracter in tallo)

    return f"mediciones_{geometria}_{limpio}_{marca}.{extension}"
