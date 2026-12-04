#!/usr/bin/env python3
"""
Sincroniza docs/ desde las fuentes canónicas (odd/, .kiro/, raíz).
Uso: python3 scripts/sync_docs.py [--check] [--verbose]
  --check    : solo reporta qué cambiaría, no escribe (exit 1 si hay diffs)
  --verbose  : muestra cada archivo copiado
"""
import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.resolve()
DOCS = ROOT / "docs"

EXCLUDE_DIRS = {"__pycache__", ".git", ".pytest_cache", "node_modules", ".venv", "build", "dist"}
EXCLUDE_FILES = {".originales.sha256"}  # hashes de inmutabilidad, no para docs
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".pyd"}

# (source_paths, dst_subdir, description)
SYNC_MAP = [
    # CHANGELOG.md NO se espeja a proposito: es el unico archivo que cambia en cada
    # release, asi que espejarlo hacia que el sync (commit docs(project-state))
    # alimentara a Release Please -> version nueva -> CHANGELOG nuevo -> espejo atras
    # -> sync otra vez. Ese ciclo publico 0.4.10 a 0.4.18 en dieciseis minutos.
    # El CHANGELOG de la raiz es el artefacto de release y no necesita copia.
    (["README.md", "AGENTS.md", "MEMORY.md"],
     "project-state",
     "Estado del proyecto (raíz)"),
    (["design/system.md"],
     "design",
     "Sistema de diseño"),
    (["odd/specs"],
     "specs",
     "Specs ODD absorbidos (*.md)"),
    (["odd/tasks"],
     "odd/tasks",
     "Tasks ODD"),
    # odd/prompts/ es fuente de verdad (tracked), no tiene espejo versionado
    # en docs/odd/prompts/ (ignorado por .gitignore). No se espeja.
    ([".kiro/specs"],
     "specs-source",
     "Specs Kiro originales"),
]

def should_skip(path: Path) -> bool:
    # Skip if any parent dir is excluded
    for part in path.parts:
        if part in EXCLUDE_DIRS:
            return True
    if path.name in EXCLUDE_FILES:
        return True
    if path.suffix in EXCLUDE_SUFFIXES:
        return True
    return False

def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()

def sync_entry(src_paths: list[str], dst_rel: str, desc: str, check_only: bool, verbose: bool):
    copied = skipped = 0
    diffs = []
    dst = DOCS / dst_rel
    dst.mkdir(parents=True, exist_ok=True)

    for sp in src_paths:
        sp = sp.strip()
        src = ROOT / sp
        if not src.exists():
            if verbose:
                print(f"  [WARN] No existe: {sp}")
            continue

        if src.is_file():
            if should_skip(src):
                continue
            dst_file = dst / src.name
            c, s, d = _copy_or_check(src, dst_file, check_only, verbose)
            copied += c; skipped += s; diffs.extend(d)
        elif src.is_dir():
            # `sorted` no es cosmético: `rglob` devuelve el orden del filesystem, así
            # que sin ordenar la secuencia de copias y las líneas de `--check`
            # cambian entre máquinas aunque el árbol final sea el mismo.
            for src_file in sorted(src.rglob("*")):
                if src_file.is_file() and not should_skip(src_file):
                    rel = src_file.relative_to(src)
                    dst_file = dst / rel
                    c, s, d = _copy_or_check(src_file, dst_file, check_only, verbose)
                    copied += c; skipped += s; diffs.extend(d)
    return copied, skipped, diffs

def _copy_or_check(src: Path, dst: Path, check_only: bool, verbose: bool):
    if dst.exists():
        if file_hash(src) == file_hash(dst):
            return 0, 1, []
        diffs = [f"M  {dst.relative_to(DOCS)}"]
    else:
        diffs = [f"A  {dst.relative_to(DOCS)}"]

    if not check_only:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if verbose:
            print(f"  COPY {src.relative_to(ROOT)} -> {dst.relative_to(DOCS)}")
        return 1, 0, diffs
    return 0, 0, diffs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Solo reporta, no escribe")
    ap.add_argument("--verbose", "-v", action="store_true", help="Muestra cada copia")
    args = ap.parse_args()

    total_copied = total_skipped = 0
    all_diffs = []

    for src_paths, dst_rel, desc in SYNC_MAP:
        if args.verbose:
            print(f"[{desc}] {src_paths} -> docs/{dst_rel}/")
        c, s, d = sync_entry(src_paths, dst_rel, desc, args.check, args.verbose)
        total_copied += c
        total_skipped += s
        all_diffs.extend(d)

    if args.check:
        if all_diffs:
            print("Cambios pendientes:")
            for d in all_diffs:
                print(f"  {d}")
            print(f"\nTotal: {len(all_diffs)} cambios (copiarían {total_copied}, saltarían {total_skipped})")
            return 1
        else:
            print("docs/ sincronizado ✓")
            return 0
    else:
        print(f"Sincronizado: {total_copied} copiados, {total_skipped} sin cambios")
        if args.verbose and all_diffs:
            for d in all_diffs:
                print(f"  {d}")
        return 0

if __name__ == "__main__":
    sys.exit(main())
