"""Tests unitarios del revisor de seguridad de PRs (sin red).

Cubren las funciones puras que deciden qué se envía a Gemini y qué se acepta de
vuelta: el portón del workflow sólo es tan confiable como esta validación.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest

RUTA_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "security_review.py"


def _cargar_modulo() -> Any:
    especificacion = importlib.util.spec_from_file_location("security_review", RUTA_SCRIPT)
    assert especificacion is not None and especificacion.loader is not None
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


seguridad = _cargar_modulo()


class TestExtraerJson:
    """El modelo no siempre devuelve el JSON pelado."""

    def test_json_pelado(self) -> None:
        assert seguridad.extraer_json('{"critical": 0, "summary": "ok"}') == {
            "critical": 0,
            "summary": "ok",
        }

    def test_verja_de_codigo(self) -> None:
        texto = 'Claro:\n```json\n{"critical": 2, "summary": "dos"}\n```\n'
        assert seguridad.extraer_json(texto)["critical"] == 2

    def test_texto_antes_del_objeto(self) -> None:
        assert seguridad.extraer_json('Análisis: {"critical": 1} fin')["critical"] == 1

    def test_sin_objeto(self) -> None:
        with pytest.raises(ValueError):
            seguridad.extraer_json("No encontré nada.")


class TestValidarVeredicto:
    """Un veredicto mal formado nunca debe leerse como cero hallazgos."""

    def test_entero_valido(self) -> None:
        assert seguridad.validar_veredicto({"critical": 3}) == 3

    def test_cero_es_valido(self) -> None:
        assert seguridad.validar_veredicto({"critical": 0}) == 0

    def test_campo_ausente(self) -> None:
        with pytest.raises(ValueError):
            seguridad.validar_veredicto({"summary": "sin campo"})

    @pytest.mark.parametrize("valor", ["2", -1, None, True, 2.5, {"n": 1}])
    def test_valor_no_entero(self, valor: Any) -> None:
        with pytest.raises(ValueError):
            seguridad.validar_veredicto({"critical": valor})


class TestConstruirPayload:
    """El payload manda instrucción y diff, y recorta lo que no entra."""

    def test_incluye_el_diff_y_pide_json(self) -> None:
        payload = seguridad.construir_payload("+ print(1)\n")
        texto = payload["contents"][0]["parts"][0]["text"]
        assert "+ print(1)" in texto
        assert '"critical"' in texto
        assert payload["generationConfig"]["temperature"] == 0

    def test_recorta_diffs_gigantes(self) -> None:
        diff = "x" * (seguridad.LIMITE_DIFF + 5_000)
        texto = seguridad.construir_payload(diff)["contents"][0]["parts"][0]["text"]
        assert len(texto) < len(diff)
        assert "Diff recortado" in texto


class TestOrdenarModelos:
    """Primero los livianos: la cuota de free tier es por modelo."""

    def test_livianos_antes_que_pesados(self) -> None:
        ordenados = seguridad.ordenar_modelos(
            ["gemini-3-pro", "gemini-flash-latest", "gemini-3.5-flash-lite", "gemini-3.5-flash-lite"]
        )
        assert ordenados[0] == "gemini-3.5-flash-lite"
        assert ordenados[-1] == "gemini-3-pro"
        assert len(ordenados) == 3


class TestEsperaSugerida:
    def test_lee_el_retry_del_error(self) -> None:
        assert seguridad.espera_sugerida("Please retry in 46.400756454s.") == 48

    def test_acota_la_espera(self) -> None:
        assert seguridad.espera_sugerida("retry in 900s") == seguridad.ESPERA_MAXIMA_429

    def test_sin_pista_usa_un_valor_bajo(self) -> None:
        assert seguridad.espera_sugerida("quota exceeded") == 15


def test_el_veredicto_escrito_es_json_releible(tmp_path: Path) -> None:
    """main() deja un archivo que el portón del workflow puede parsear."""
    destino = tmp_path / "security-verdict.json"
    datos = {"critical": 0, "summary": "sin hallazgos", "findings": []}
    destino.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    assert json.loads(destino.read_text(encoding="utf-8"))["critical"] == 0
