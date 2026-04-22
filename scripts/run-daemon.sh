#!/usr/bin/env bash
# Launch the speech-to-clip daemon for XDG autostart.
# Logs go to ~/.cache/speech-to-clip/daemon.log (rotated on each start).

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
LOG_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/speech-to-clip"
mkdir -p "$LOG_DIR"

# Keep a single previous log for post-mortem debugging.
if [[ -f "$LOG_DIR/daemon.log" ]]; then
    mv -f "$LOG_DIR/daemon.log" "$LOG_DIR/daemon.log.prev"
fi

cd "$PROJECT_DIR"
exec .venv/bin/python -m stt run >> "$LOG_DIR/daemon.log" 2>&1
