#!/usr/bin/env bash
# Erzeugt das Upload-Paket für claude.ai aus skills/swiss-kalender/ (nur versionierte Dateien).
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$PLUGIN_DIR/dist"

echo "Führe Tests aus …"
python3 -m unittest discover -s "$PLUGIN_DIR/tests" -q

mkdir -p "$DIST"
rm -f "$DIST/swiss-kalender.zip"
cd "$PLUGIN_DIR/skills"
# Nur git-getrackte Dateien, damit unversionierte Reste nie ins Paket gelangen.
git ls-files -z -- swiss-kalender | xargs -0 zip -q "$DIST/swiss-kalender.zip"
echo "Erstellt: $DIST/swiss-kalender.zip"
