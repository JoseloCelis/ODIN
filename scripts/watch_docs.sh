#!/bin/bash
# watch_docs.sh - Watcher en vivo para docs/ durante desarrollo
# Requiere: inotify-tools (apt install inotify-tools) o fswatch (brew install fswatch)
# Uso: ./scripts/watch_docs.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WATCH_PATHS=(
    "$ROOT/README.md"
    "$ROOT/CHANGELOG.md"
    "$ROOT/AGENTS.md"
    "$ROOT/MEMORY.md"
    "$ROOT/design/system.md"
    "$ROOT/odd/specs"
    "$ROOT/odd/tasks"
    "$ROOT/odd/prompts"
    "$ROOT/.kiro/specs"
)

echo "=== Watcher docs/ activo ==="
echo "Vigilando: ${WATCH_PATHS[*]}"
echo "Presiona Ctrl+C para salir"
echo

# Detectar herramienta disponible
if command -v inotifywait >/dev/null 2>&1; then
    TOOL="inotifywait"
    CMD=(inotifywait -q -m -r -e modify,create,delete,move --format "%w%f %e" "${WATCH_PATHS[@]}")
elif command -v fswatch >/dev/null 2>&1; then
    TOOL="fswatch"
    CMD=(fswatch -r "${WATCH_PATHS[@]}")
else
    echo "ERROR: Instala inotify-tools (Linux) o fswatch (macOS)"
    exit 1
fi

echo "Usando: $TOOL"
echo

# Debounce simple: agrupar eventos en 500ms
last_sync=0
"${CMD[@]}" | while read -r line; do
    now=$(date +%s%3N)
    if (( now - last_sync > 500 )); then
        echo "[$(date '+%H:%M:%S')] Cambio detectado -> sync"
        python3 "$ROOT/scripts/sync_docs.py" >/dev/null
        last_sync=$now
    fi
done
