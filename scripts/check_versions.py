#!/usr/bin/env python3
"""Prüft, ob die Versionen im Repository zusammenpassen.

- Jedes Plugin in .claude-plugin/marketplace.json hat ein plugin.json mit gleichem Namen und gleicher Version.
- metadata.version im Marketplace entspricht der obersten Version im CHANGELOG.md.
- Mit --tag vX.Y.Z: Der Tag entspricht metadata.version.
- Mit --notes DATEI: Der CHANGELOG-Abschnitt dieser Version wird in DATEI geschrieben (Release-Notes).

Nur Standardbibliothek, Python >= 3.9. Exit 0 = ok, 1 = Abweichung, 3 = Aufruf- oder Dateifehler.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
CHANGELOG = ROOT / "CHANGELOG.md"
SEMVER = r"\d+\.\d+\.\d+"
UEBERSCHRIFT_RE = re.compile(rf"^## ({SEMVER})\b")


def lies_json(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def changelog_abschnitte(text: str) -> List[Tuple[str, str]]:
    """Liefert (Version, Abschnittstext) für jede Überschrift «## X.Y.Z …», in Dateireihenfolge."""
    abschnitte: List[Tuple[str, List[str]]] = []
    aktuell: Optional[Tuple[str, List[str]]] = None
    for zeile in text.splitlines():
        if zeile.startswith("## "):
            m = UEBERSCHRIFT_RE.match(zeile)
            aktuell = (m.group(1), []) if m else None
            if aktuell:
                abschnitte.append(aktuell)
            continue
        if aktuell:
            aktuell[1].append(zeile)
    return [(v, "\n".join(z).strip() + "\n") for v, z in abschnitte]


def pruefe(tag: Optional[str]) -> Tuple[List[str], str, List[Tuple[str, str]]]:
    fehler: List[str] = []
    markt = lies_json(MARKETPLACE)
    markt_version = (markt.get("metadata") or {}).get("version", "")
    if not re.fullmatch(SEMVER, markt_version):
        fehler.append(f"marketplace.json: metadata.version «{markt_version}» ist keine Version X.Y.Z")

    for eintrag in markt.get("plugins", []):
        name = eintrag.get("name", "?")
        quelle = ROOT / eintrag.get("source", "")
        manifest = quelle / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            fehler.append(f"{name}: {manifest.relative_to(ROOT)} fehlt")
            continue
        plugin = lies_json(manifest)
        if plugin.get("name") != name:
            fehler.append(f"{name}: plugin.json heisst «{plugin.get('name')}»")
        if plugin.get("version") != eintrag.get("version"):
            fehler.append(
                f"{name}: Version in plugin.json ({plugin.get('version')}) "
                f"≠ marketplace.json ({eintrag.get('version')})"
            )
        if plugin.get("description") != eintrag.get("description"):
            fehler.append(f"{name}: Beschreibung in plugin.json und marketplace.json unterschiedlich")

    plugin_ordner = {p.name for p in (ROOT / "plugins").iterdir() if (p / ".claude-plugin" / "plugin.json").is_file()}
    gelistet = {e.get("name") for e in markt.get("plugins", [])}
    for fehlt in sorted(plugin_ordner - gelistet):
        fehler.append(f"plugins/{fehlt} ist nicht in marketplace.json eingetragen")

    abschnitte = changelog_abschnitte(CHANGELOG.read_text(encoding="utf-8"))
    if not abschnitte:
        fehler.append("CHANGELOG.md: keine Überschrift «## X.Y.Z …» gefunden")
    elif abschnitte[0][0] != markt_version:
        fehler.append(
            f"CHANGELOG.md: oberste Version {abschnitte[0][0]} ≠ marketplace.json metadata.version {markt_version}"
        )

    if tag is not None and tag.lstrip("v") != markt_version:
        fehler.append(f"Tag {tag} passt nicht zu marketplace.json metadata.version {markt_version}")
    return fehler, markt_version, abschnitte


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tag", help="Git-Tag, z.B. v0.2.0; muss zu metadata.version passen")
    parser.add_argument("--notes", type=Path, help="CHANGELOG-Abschnitt der Version in diese Datei schreiben")
    args = parser.parse_args(argv)
    try:
        fehler, version, abschnitte = pruefe(args.tag)
    except (OSError, ValueError) as e:
        print(f"check_versions: {e}", file=sys.stderr)
        return 3
    for f in fehler:
        print(f"FEHLER  {f}", file=sys.stderr)
    if fehler:
        return 1
    if args.notes:
        text = next(t for v, t in abschnitte if v == version)
        args.notes.write_text(text, encoding="utf-8")
    print(f"Versionen ok: {version}")
    return 0


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
