"""Tests del escritor XLSX de mediciones (Fase 3, T3).

El `.xlsx` no se verifica con la API que lo escribió: se abre como zip y se lee
su XML. Una aserción sobre el objeto de XlsxWriter probaría que llamamos a una
función, no que el archivo quedó bien.

`xlsxwriter` es un paquete del sistema; sin él, estos tests se saltean.
"""

from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pytest

pytest.importorskip("xlsxwriter")

from odin.Ajustes import MedicionCirculo, MedicionTrazo
from odin.utils.salida_mediciones import (
    COLUMNAS_CIRCULOS,
    COLUMNAS_LINEAS,
    FORMATO_DECIMAL,
    TIPOS_CIRCULOS,
    TIPOS_LINEAS,
    Procedencia,
    escribir_circulos_csv,
    escribir_circulos_xlsx,
    escribir_lineas_csv,
    escribir_lineas_xlsx,
    nombre_sugerido,
)

ESPACIO = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def procedencia_automatica(confianza: float = 0.87) -> Procedencia:
    return Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="automatico",
        confianza=confianza,
    )


def circulo(radio_ajustado: float = 25.5, pv: float = 0.4, centro=None) -> MedicionCirculo:
    return MedicionCirculo(
        centro=np.array([100.0, 200.0]) if centro is None else np.asarray(centro, dtype=float),
        radio_ajustado=radio_ajustado,
        radio_hough=25.0,
        pv=pv,
        cobertura=0.92,
        hueco_deg=18.0,
        puntos=np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]),
    )


def trazo(ancho: float = 58.3727) -> MedicionTrazo:
    return MedicionTrazo(
        linea_a=[10.0, 20.0, 1.0, 0.0],
        linea_b=[10.0, 26.0, 1.0, 0.0],
        ancho=ancho,
        centro=np.array([12.5, 23.0]),
        puntos_a=np.array([[10.0, 20.0], [15.0, 20.0], [20.0, 20.0]]),
        puntos_b=np.array([[10.0, 26.0], [15.0, 26.0], [20.0, 26.0]]),
        definicion="rectas",
    )


def _paquete(destino: Path) -> zipfile.ZipFile:
    return zipfile.ZipFile(destino)


def _cadenas(paquete: zipfile.ZipFile) -> list[str]:
    """Textos compartidos, en el orden en que la hoja los referencia por índice."""
    raiz = ElementTree.fromstring(paquete.read("xl/sharedStrings.xml"))
    return ["".join(nodo.itertext()) for nodo in raiz.findall(f"{ESPACIO}si")]


def _fila(paquete: zipfile.ZipFile, numero: int) -> list[tuple[str | None, str, str | None]]:
    """Celdas de una fila: `(tipo, valor, índice de estilo)` en orden de columna."""
    cadenas = _cadenas(paquete)
    raiz = ElementTree.fromstring(paquete.read("xl/worksheets/sheet1.xml"))
    hoja = raiz.find(f"{ESPACIO}sheetData")
    assert hoja is not None

    filas = {int(fila.get("r", "0")): fila for fila in hoja.findall(f"{ESPACIO}row")}
    assert numero in filas, f"la hoja no tiene la fila {numero}"

    celdas: list[tuple[str | None, str, str | None]] = []
    for celda in filas[numero].findall(f"{ESPACIO}c"):
        tipo = celda.get("t")
        estilo = celda.get("s")
        if tipo == "s":
            indice = celda.find(f"{ESPACIO}v")
            assert indice is not None and indice.text is not None
            valor = cadenas[int(indice.text)]
        elif tipo == "inlineStr":
            nodo = celda.find(f"{ESPACIO}is")
            assert nodo is not None
            valor = "".join(nodo.itertext())
        else:
            nodo = celda.find(f"{ESPACIO}v")
            valor = "" if nodo is None or nodo.text is None else nodo.text
        celdas.append((tipo, valor, estilo))
    return celdas


def _formato_de_estilo(paquete: zipfile.ZipFile, indice: str) -> str:
    """Código del formato numérico que usa un índice de estilo de celda."""
    raiz = ElementTree.fromstring(paquete.read("xl/styles.xml"))

    personalizados: dict[int, str] = {}
    nodos = raiz.find(f"{ESPACIO}numFmts")
    if nodos is not None:
        for nodo in nodos.findall(f"{ESPACIO}numFmt"):
            personalizados[int(nodo.get("numFmtId", "0"))] = nodo.get("formatCode", "")

    estilos = raiz.find(f"{ESPACIO}cellXfs")
    assert estilos is not None
    xf = estilos.findall(f"{ESPACIO}xf")[int(indice)]
    identificador = int(xf.get("numFmtId", "0"))

    incorporados = {0: "General", 1: "0", 2: "0.00", 3: "#,##0", 4: "#,##0.00"}
    return personalizados.get(identificador, incorporados.get(identificador, ""))


def test_escribe_cabecera_y_una_fila_de_circulo(tmp_path):
    destino = tmp_path / "circulos.xlsx"
    escribir_circulos_xlsx(circulo(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        cabecera = [valor for _, valor, _ in _fila(paquete, 1)]
        datos = [valor for _, valor, _ in _fila(paquete, 2)]

    assert cabecera == list(COLUMNAS_CIRCULOS)
    assert len(datos) == len(COLUMNAS_CIRCULOS)
    assert datos[0] == "2026-12-02T10:00:00"
    assert datos[1] == "img150.bmp"
    assert datos[2] == "automatico"


def test_escribe_cabecera_y_una_fila_de_linea(tmp_path):
    destino = tmp_path / "lineas.xlsx"
    escribir_lineas_xlsx(trazo(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        cabecera = [valor for _, valor, _ in _fila(paquete, 1)]
        datos = [valor for _, valor, _ in _fila(paquete, 2)]

    assert cabecera == list(COLUMNAS_LINEAS)
    assert len(datos) == len(COLUMNAS_LINEAS)
    # Redondeado a tres decimales en el libro, igual que en el CSV (`58.373`).
    assert datos[4] == "58.373"


@pytest.mark.parametrize(
    ("escribir", "medicion", "columnas_de_texto", "columnas_de_texto_al_final"),
    [
        (escribir_circulos_xlsx, circulo, 3, 0),
        (escribir_lineas_xlsx, trazo, 3, 1),
    ],
    ids=["circulos", "lineas"],
)
def test_los_numeros_son_numeros_y_no_texto(
    tmp_path, escribir, medicion, columnas_de_texto, columnas_de_texto_al_final
):
    """Un número escrito como texto no se puede sumar en Excel; se verifica en las dos geometrías."""
    destino = tmp_path / "medicion.xlsx"
    escribir(medicion(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        tipos = [tipo for tipo, _, _ in _fila(paquete, 2)]

    texto = tipos[:columnas_de_texto]
    assert texto == ["s"] * columnas_de_texto, "texto: fecha, imagen y origen"
    fin_numeros = len(tipos) - columnas_de_texto_al_final
    assert all(tipo is None for tipo in tipos[columnas_de_texto:fin_numeros]), (
        "los números no llevan atributo de tipo"
    )
    cola = tipos[fin_numeros:]
    assert cola == ["s"] * columnas_de_texto_al_final, "texto: definicion al final"


def test_el_formato_de_los_numeros_es_de_tres_decimales(tmp_path):
    destino = tmp_path / "circulos.xlsx"
    escribir_circulos_xlsx(circulo(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        estilos = {estilo for _, _, estilo in _fila(paquete, 2)}
        formatos = {_formato_de_estilo(paquete, estilo) for estilo in estilos if estilo is not None}

    assert formatos == {FORMATO_DECIMAL}


def test_no_escribe_cero_negativo(tmp_path):
    destino = tmp_path / "circulos.xlsx"
    escribir_circulos_xlsx(circulo(centro=[-0.0, -1e-9]), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        valores = [valor for _, valor, _ in _fila(paquete, 2)]

    centro_x = float(valores[5])
    centro_y = float(valores[6])
    assert centro_x == 0.0 and str(centro_x)[0] != "-"
    assert centro_y == 0.0 and str(centro_y)[0] != "-"


def test_la_confianza_vacia_no_se_inventa(tmp_path):
    destino = tmp_path / "circulos.xlsx"
    procedencia = Procedencia(
        imagen="img150.bmp",
        fecha_hora="2026-12-02T10:00:00",
        origen="operador",
        confianza=None,
    )
    escribir_circulos_xlsx(circulo(), procedencia, destino)

    with _paquete(destino) as paquete:
        datos = [valor for _, valor, _ in _fila(paquete, 2)]

    assert datos[3] == ""


def test_el_escritor_xlsx_de_lineas_rechaza_un_circulo(tmp_path):
    with pytest.raises(TypeError):
        escribir_lineas_xlsx(circulo(), procedencia_automatica(), tmp_path / "x.xlsx")


def test_el_escritor_xlsx_de_circulos_rechaza_un_trazo(tmp_path):
    with pytest.raises(TypeError):
        escribir_circulos_xlsx(trazo(), procedencia_automatica(), tmp_path / "x.xlsx")


def test_una_medicion_rechazada_no_deja_archivo(tmp_path):
    destino = tmp_path / "x.xlsx"

    with pytest.raises(TypeError):
        escribir_circulos_xlsx(trazo(), procedencia_automatica(), destino)

    assert not destino.exists()


def test_la_hoja_lleva_el_nombre_de_su_geometria(tmp_path):
    destino = tmp_path / "circulos.xlsx"
    escribir_circulos_xlsx(circulo(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        libro = ElementTree.fromstring(paquete.read("xl/workbook.xml"))

    nombres = [hoja.get("name") for hoja in libro.iter(f"{ESPACIO}sheet")]
    assert nombres == ["circulos"]


def test_los_tipos_declarados_describen_el_archivo(tmp_path):
    """El tipo de cada columna se declara una vez; el archivo tiene que respetarlo.

    Leer la fila del `.xlsx` prueba que la declaración describe lo escrito; comparar
    sólo los largos habría pasado con tipos mal declarados.
    """
    destino = tmp_path / "circulos.xlsx"
    escribir_circulos_xlsx(circulo(), procedencia_automatica(), destino)

    with _paquete(destino) as paquete:
        celdas = _fila(paquete, 2)

    assert len(celdas) == len(COLUMNAS_CIRCULOS)
    for declarado, (tipo_xml, _valor, _estilo) in zip(
        TIPOS_CIRCULOS, celdas, strict=True
    ):
        assert declarado in ("numero", "texto")
        # XlsxWriter omite `t` en las celdas numéricas: el tipo por defecto es `n`.
        esperado = "s" if declarado == "texto" else None
        assert tipo_xml == esperado, (declarado, tipo_xml)

    assert len(TIPOS_LINEAS) == len(COLUMNAS_LINEAS)


def test_el_xlsx_lleva_los_mismos_valores_que_el_csv(tmp_path):
    """El orden de las columnas se fija una sola vez; esto prueba que las dos salidas lo respetan."""
    origen = tmp_path / "circulos.csv"
    destino = tmp_path / "circulos.xlsx"
    medicion = circulo()

    escribir_circulos_csv(medicion, procedencia_automatica(), origen)
    escribir_circulos_xlsx(medicion, procedencia_automatica(), destino)

    texto_csv = origen.read_bytes().decode("utf-8")
    # `csv.reader`, no `split(",")`: un campo entre comillas puede llevar comas.
    # La fila 0 es el encabezado; la medición empieza en la 1.
    filas_csv = list(csv.reader(io.StringIO(texto_csv, newline="")))
    fila_csv = filas_csv[1]

    with _paquete(destino) as paquete:
        datos = [valor for _, valor, _ in _fila(paquete, 2)]

    # El XML guarda el número sin ceros de relleno (`25.5`), el CSV los lleva fijos
    # (`25.500`): se comparan los valores, no su escritura.
    del_libro = [
        f"{float(valor):.{3}f}" if tipo == "numero" and valor else valor
        for tipo, valor in zip(TIPOS_CIRCULOS, datos, strict=True)
    ]

    assert del_libro == fila_csv


def test_nombre_sugerido_acepta_la_extension_xlsx():
    assert (
        nombre_sugerido("circulos", "/ruta/img150.bmp", "20261202T100000", extension="xlsx")
        == "mediciones_circulos_img150_20261202T100000.xlsx"
    )


def test_nombre_sugerido_rechaza_una_extension_desconocida():
    with pytest.raises(ValueError):
        nombre_sugerido("circulos", "img150.bmp", "20261202T100000", extension="ods")


def test_xlsx_de_lineas_con_lista_escribe_una_fila_por_trazo(tmp_path):
    """S4 (#237): con N trazos el libro tiene una fila por trazo."""
    destino = tmp_path / "lineas_multi.xlsx"
    escribir_lineas_xlsx(
        [trazo(ancho=20.0), trazo(ancho=35.0)],
        procedencia_automatica(),
        destino,
    )

    with _paquete(destino) as paquete:
        fila2 = [valor for _, valor, _ in _fila(paquete, 2)]
        fila3 = [valor for _, valor, _ in _fila(paquete, 3)]

    assert fila2[4] == "20"
    assert fila3[4] == "35"
