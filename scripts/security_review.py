"""Revisión de seguridad de un diff con Gemini, en una sola llamada.

El CLI agéntico de Gemini (`run-gemini-cli`) no sirve para un check requerido
con una clave de free tier: envía esquemas de herramientas en cada turno y
agota la cuota de 250 000 tokens de entrada por minuto con un diff de dos
archivos (runs 46796102463 y 46796651930, HTTP 429). Este script manda el diff
una vez, pide un veredicto JSON y lo deja en `security-verdict.json`.

Salida: escribe el veredicto y termina con 0, o falla con 1 sin escribir nada
(fail-closed) para que el portón del workflow no pueda pasar sin veredicto.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
LIMITE_DIFF = 120_000
ESPERA_MAXIMA_429 = 70
MAXIMO_MODELOS = 6

INSTRUCCION = (
    "Sos un revisor de seguridad. Analizá el diff de este pull request y respondé "
    "sólo con JSON válido, sin markdown ni texto adicional, con esta forma: "
    '{"critical": <entero>, "summary": "<una línea>", "findings": ["<hallazgo>"]}. '
    "Contá en critical únicamente los hallazgos de severidad crítica: inyección de "
    "código, credenciales o secretos expuestos, bypass de autenticación o de "
    "permisos. Si no hay hallazgos críticos, critical debe ser 0. Escribí summary y "
    "findings en español."
)


def construir_payload(diff: str) -> dict[str, object]:
    """Arma el cuerpo de `generateContent` con el diff recortado."""
    recortado = diff[:LIMITE_DIFF]
    aviso = (
        ""
        if len(diff) <= LIMITE_DIFF
        else f"\n\n[Diff recortado: se revisaron los primeros {LIMITE_DIFF} caracteres de {len(diff)}.]"
    )
    return {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": f"{INSTRUCCION}\n\nDiff:\n{recortado}{aviso}"}],
            }
        ],
        "generationConfig": {"temperature": 0},
    }


def extraer_json(texto: str) -> dict[str, object]:
    """Extrae el primer objeto JSON del texto, tolerando verjas de código.

    Un modelo puede envolver la respuesta en ```json … ``` o agregar una frase:
    se busca el primer objeto que `json.loads` acepte completo.
    """
    for inicio in (indice for indice, caracter in enumerate(texto) if caracter == "{"):
        try:
            datos, _ = json.JSONDecoder().raw_decode(texto[inicio:])
        except json.JSONDecodeError:
            continue
        if isinstance(datos, dict):
            return datos
    raise ValueError("La respuesta no contiene un objeto JSON válido.")


def validar_veredicto(datos: dict[str, object]) -> int:
    """Devuelve la cantidad de hallazgos críticos; rechaza lo que no sea entero."""
    if "critical" not in datos:
        raise ValueError("El veredicto no tiene el campo 'critical'.")
    valor = datos["critical"]
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ValueError(f"El campo 'critical' no es un entero no negativo: {valor!r}.")
    return valor


def espera_sugerida(cuerpo_error: str) -> int:
    """Lee el «retry in Ns» de un 429 y devuelve una espera acotada."""
    coincidencia = re.search(r"retry in (\d+(?:\.\d+)?)s", cuerpo_error, re.IGNORECASE)
    if not coincidencia:
        return 15
    return min(int(float(coincidencia.group(1))) + 2, ESPERA_MAXIMA_429)


def ordenar_modelos(nombres: list[str]) -> list[str]:
    """Ordena los modelos disponibles para probar primero los más livianos.

    La cuota de free tier es por modelo, así que recorrer varios no sólo cubre
    caídas puntuales: cada uno tiene su propio balde de tokens por minuto.
    """
    def prioridad(nombre: str) -> tuple[int, str]:
        if "flash-lite" in nombre:
            return (0, nombre)
        if "flash" in nombre:
            return (1, nombre)
        return (2, nombre)

    return sorted(set(nombres), key=prioridad)


def listar_modelos(api_key: str, timeout: int = 30) -> list[str]:
    """Devuelve los modelos que la clave puede usar para `generateContent`.

    Se pregunta a la API en vez de adivinar nombres: una clave de free tier no
    tiene los mismos modelos que una de pago, y un nombre inventado devuelve 404
    que el portón leería como caída del revisor.
    """
    peticion = urllib.request.Request(f"{URL_BASE}?key={api_key}")
    with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
        datos = json.loads(respuesta.read().decode("utf-8"))
    nombres: list[str] = []
    for modelo in datos.get("models", []):
        metodos = modelo.get("supportedGenerationMethods") or []
        if "generateContent" in metodos:
            nombres.append(str(modelo.get("name", "")).removeprefix("models/"))
    return ordenar_modelos([nombre for nombre in nombres if nombre])


def consultar(modelo: str, payload: dict[str, object], api_key: str, timeout: int = 120) -> tuple[int, str]:
    """Hace una llamada a `generateContent` y devuelve (código HTTP, texto)."""
    cuerpo = json.dumps(payload).encode("utf-8")
    peticion = urllib.request.Request(
        f"{URL_BASE}/{modelo}:generateContent?key={api_key}",
        data=cuerpo,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            datos = json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError) as error:
        return 0, str(error)
    try:
        return 200, datos["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return 200, ""


def revisar(diff: str, api_key: str, modelos: list[str]) -> dict[str, object]:
    """Recorre los modelos en orden y devuelve el primer veredicto válido."""
    payload = construir_payload(diff)
    errores: list[str] = []
    for modelo in modelos:
        esperado_429 = False
        for _ in range(2):
            codigo, texto = consultar(modelo, payload, api_key)
            if codigo == 429 and not esperado_429:
                espera = espera_sugerida(texto)
                print(f"{modelo}: 429, reintento en {espera}s", flush=True)
                time.sleep(espera)
                esperado_429 = True
                continue
            if codigo != 200:
                print(f"{modelo}: HTTP {codigo}, siguiente modelo", flush=True)
                errores.append(f"{modelo}: HTTP {codigo} {texto[:160]}")
                break
            try:
                veredicto = extraer_json(texto)
                validar_veredicto(veredicto)
            except ValueError as error:
                print(f"{modelo}: respuesta inservible ({error}), siguiente modelo", flush=True)
                errores.append(f"{modelo}: {error}")
                break
            print(f"{modelo}: veredicto obtenido", flush=True)
            return veredicto
    raise RuntimeError("Ningún modelo devolvió un veredicto válido. " + " | ".join(errores))


def elegir_modelos(api_key: str) -> list[str]:
    """Usa la lista que pida el workflow o, si no hay, la que publique la API."""
    pedidos = [m.strip() for m in os.environ.get("MODELOS", "").split(",") if m.strip()]
    if pedidos:
        return pedidos[:MAXIMO_MODELOS]
    try:
        descubiertos = listar_modelos(api_key)
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as error:
        raise RuntimeError(f"No se pudo listar los modelos disponibles: {error}") from error
    if not descubiertos:
        raise RuntimeError("La clave no expone ningún modelo con generateContent.")
    return descubiertos[:MAXIMO_MODELOS]


def main(argv: list[str]) -> int:
    ruta = argv[1] if len(argv) > 1 else "pr.diff"
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("::error::Falta GEMINI_API_KEY.", file=sys.stderr)
        return 1
    try:
        with open(ruta, encoding="utf-8", errors="replace") as archivo:
            diff = archivo.read()
    except OSError as error:
        print(f"::error::No se pudo leer {ruta}: {error}", file=sys.stderr)
        return 1
    if not diff.strip():
        print("::error::El diff está vacío: no hay nada que revisar.", file=sys.stderr)
        return 1

    modelos = elegir_modelos(api_key)
    print("Modelos a probar: " + ", ".join(modelos), flush=True)
    try:
        veredicto = revisar(diff, api_key, modelos)
    except (RuntimeError, ValueError) as error:
        print(f"::error::{error}", file=sys.stderr)
        return 1

    with open("security-verdict.json", "w", encoding="utf-8") as archivo:
        json.dump(veredicto, archivo, ensure_ascii=False)
    print(f"Hallazgos críticos: {veredicto['critical']}")
    print(f"Resumen: {veredicto.get('summary', '')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
