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
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from ..Ajustes.models import MedicionCirculo, MedicionTrazo

SEPARADOR = ","
FIN_DE_LINEA = "\r\n"
DECIMALES = 3

GEOMETRIAS = ("circulos", "lineas")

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
)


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
    buffer = io.StringIO(newline="")
    escritor = csv.writer(
        buffer,
        delimiter=SEPARADOR,
        lineterminator=FIN_DE_LINEA,
        quoting=csv.QUOTE_MINIMAL,
    )
    escritor.writerow(columnas)
    escritor.writerow(valores)

    texto = buffer.getvalue()
    if texto.endswith(FIN_DE_LINEA):
        texto = texto[: -len(FIN_DE_LINEA)]

    Path(destino).write_text(texto, encoding="utf-8", newline="")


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

    valores = [
        procedencia.fecha_hora,
        procedencia.imagen,
        procedencia.origen,
        _numero(procedencia.confianza),
        _numero(medicion.radio_ajustado),
        _numero(medicion.centro[0]),
        _numero(medicion.centro[1]),
        _numero(medicion.pv),
        _numero(medicion.cobertura),
        _numero(medicion.hueco_deg),
    ]
    _escribir(destino, COLUMNAS_CIRCULOS, valores)


def escribir_lineas_csv(
    medicion: MedicionTrazo,
    procedencia: Procedencia,
    destino: Path | str,
) -> None:
    """Escribe la medición de un trazo, con los cosenos directores de cada orilla.

    Raises:
        TypeError: si la medición no es de un trazo.
    """
    if not isinstance(medicion, MedicionTrazo):
        raise TypeError(
            "escribir_lineas_csv:: se esperaba MedicionTrazo; recibido "
            f"{type(medicion).__name__}"
        )

    linea_a = medicion.linea_a
    linea_b = medicion.linea_b
    centro = medicion.centro

    valores = [
        procedencia.fecha_hora,
        procedencia.imagen,
        procedencia.origen,
        _numero(procedencia.confianza),
        _numero(medicion.ancho),
        _numero(centro[0]),
        _numero(centro[1]),
        _numero(linea_a[0]),
        _numero(linea_a[1]),
        _numero(linea_a[2]),
        _numero(linea_a[3]),
        _numero(linea_b[0]),
        _numero(linea_b[1]),
        _numero(linea_b[2]),
        _numero(linea_b[3]),
    ]
    _escribir(destino, COLUMNAS_LINEAS, valores)


def nombre_sugerido(geometria: str, imagen: str, marca: str) -> str:
    """Nombre de archivo propuesto: geometría, imagen y marca temporal.

    El nombre declara la geometría porque el archivo no la mezcla: es el único
    lugar donde esa información aparece una sola vez.

    Args:
        geometria (str): `circulos` o `lineas`.
        imagen (str): Ruta o nombre de la imagen medida; se usa sólo el tallo.
        marca (str): Marca temporal ya formateada por quien llama.
    """
    if geometria not in GEOMETRIAS:
        raise ValueError(
            f"nombre_sugerido:: la geometría debe ser una de {GEOMETRIAS}; "
            f"recibida {geometria!r}"
        )

    tallo = Path(imagen).stem
    limpio = "".join(caracter if caracter.isalnum() or caracter in "-_." else "_" for caracter in tallo)

    return f"mediciones_{geometria}_{limpio}_{marca}.csv"
