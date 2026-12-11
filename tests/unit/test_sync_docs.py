"""Contrato de `scripts/sync_docs.py`: los espejos de `docs/`.

Cada test corre el script real como proceso, en un árbol temporal: la raíz se
deriva de `__file__`, así que copiar el script dentro de `tmp_path/scripts/`
hace que todo el mapeo apunte al árbol temporal y no al repo.
"""

import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "sync_docs.py"


def _arbol(tmp_path: Path, espejo: str = "hola\n") -> Path:
    """Árbol mínimo: una fuente (`README.md`) y su espejo ya escrito."""
    (tmp_path / "scripts").mkdir()
    shutil.copy2(SCRIPT, tmp_path / "scripts" / "sync_docs.py")
    (tmp_path / "README.md").write_text("hola\n", encoding="utf-8")
    destino = tmp_path / "docs" / "project-state"
    destino.mkdir(parents=True)
    (destino / "README.md").write_text(espejo, encoding="utf-8")
    return tmp_path


def _correr(raiz: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "scripts/sync_docs.py", *args],
        cwd=raiz,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_check_verde_cuando_el_espejo_coincide(tmp_path):
    proc = _correr(_arbol(tmp_path), "--check")

    assert proc.returncode == 0
    assert proc.stdout == "docs/ sincronizado ✓\n"
    assert proc.stderr == ""


def test_check_falla_y_reporta_el_desfase(tmp_path):
    proc = _correr(_arbol(tmp_path, espejo="otro\n"), "--check")

    assert proc.returncode == 1
    assert proc.stdout == (
        "Cambios pendientes:\n"
        "  M  project-state/README.md\n"
        "\n"
        "Total: 1 cambios (copiarían 0, saltarían 0)\n"
    )
    assert proc.stderr == ""


def test_check_no_escribe_nada(tmp_path):
    raiz = _arbol(tmp_path, espejo="otro\n")

    _correr(raiz, "--check")

    assert (raiz / "docs" / "project-state" / "README.md").read_text(encoding="utf-8") == "otro\n"


def test_sin_check_copia_y_deja_el_espejo_identico(tmp_path):
    raiz = _arbol(tmp_path, espejo="otro\n")

    proc = _correr(raiz)

    assert proc.returncode == 0
    assert proc.stdout == "Sincronizado: 1 copiados, 0 sin cambios\n"
    assert proc.stderr == ""
    assert (raiz / "docs" / "project-state" / "README.md").read_text(encoding="utf-8") == "hola\n"


def test_no_borra_lo_que_solo_existe_en_el_espejo(tmp_path):
    raiz = _arbol(tmp_path)
    sobrante = raiz / "docs" / "project-state" / "sobrante.md"
    sobrante.write_text("no está en la raíz\n", encoding="utf-8")

    proc = _correr(raiz)

    assert proc.returncode == 0
    assert sobrante.exists()


def test_reporte_de_una_carpeta_sale_en_orden_alfabetico(tmp_path):
    raiz = _arbol(tmp_path)
    origen = raiz / "odd" / "specs"
    origen.mkdir(parents=True)
    for nombre in ("zeta.md", "alfa.md", "media.md"):
        (origen / nombre).write_text(nombre, encoding="utf-8")

    proc = _correr(raiz, "--check")

    assert proc.returncode == 1
    reportadas = [linea.strip() for linea in proc.stdout.splitlines() if linea.startswith("  A  ")]
    assert reportadas == [
        "A  specs/alfa.md",
        "A  specs/media.md",
        "A  specs/zeta.md",
    ]


def test_las_tasks_van_a_docs_tasks_y_no_a_docs_odd(tmp_path):
    """El espejo se organiza por tipo: `odd/tasks` → `docs/tasks/`.

    Un `docs/odd/tasks/` mezclaría dos criterios en el mismo árbol (el tipo y la
    carpeta de origen) y es lo que había antes de esta convención.
    """
    raiz = _arbol(tmp_path)
    origen = raiz / "odd" / "tasks"
    origen.mkdir(parents=True)
    (origen / "alfa.md").write_text("alfa\n", encoding="utf-8")

    proc = _correr(raiz, "--check")

    assert proc.returncode == 1
    assert "  A  tasks/alfa.md" in proc.stdout
    assert "odd/tasks" not in proc.stdout
