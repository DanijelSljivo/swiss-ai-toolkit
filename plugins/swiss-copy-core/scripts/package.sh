#!/usr/bin/env bash
# Erzeugt das Upload-Paket für claude.ai aus skills/swiss-copy-core/ (nur versionierte Dateien).
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SKILL_DIR="$PLUGIN_DIR/skills/swiss-copy-core"
DIST="$PLUGIN_DIR/dist"

echo "Prüfe Lexikon …"
python3 "$SKILL_DIR/scripts/de_ch_lint.py" --check-lexikon
echo "Führe Tests aus …"
python3 -m unittest discover -s "$PLUGIN_DIR/tests" -q

mkdir -p "$DIST"
rm -f "$DIST/swiss-copy-core.zip"
cd "$PLUGIN_DIR/skills"
# Nur git-getrackte Dateien, damit unversionierte Reste nie ins Paket gelangen.
git ls-files -z -- swiss-copy-core | xargs -0 zip -q "$DIST/swiss-copy-core.zip"
echo "Erstellt: $DIST/swiss-copy-core.zip"
