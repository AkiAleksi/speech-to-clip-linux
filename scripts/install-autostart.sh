#!/usr/bin/env bash
# Generates and installs ~/.config/autostart/speech-to-clip.desktop with
# paths resolved to this clone of the repo.

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
DEST="${XDG_CONFIG_HOME:-$HOME/.config}/autostart/speech-to-clip.desktop"

mkdir -p "$(dirname "$DEST")"
sed "s|@PROJECT_DIR@|$PROJECT_DIR|g" \
    "$PROJECT_DIR/scripts/speech-to-clip.desktop.template" > "$DEST"

echo "Installed $DEST"
echo "Daemon will launch at next login. To disable: Menu → Startup Applications,"
echo "or: rm \"$DEST\""
