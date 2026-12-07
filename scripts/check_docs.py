#!/usr/bin/env python3
"""Prüft alle Markdown-Dateien des Repositorys mit de_ch_lint (nur Fehler, keine Hinweise).

Übersprungen werden Ordner mit einer Datei .de-ch-ignore (wie beim Hook) sowie .git und dist.
Zeilen- und Dateimarker (<!-- de-ch-ignore -->, de-ch-ignore-file) wertet de_ch_lint selbst aus.

Nur Standardbibliothek, Python >= 3.9. Exit-Code ist der von de_ch_lint (0 sauber, 2 Fehler, 3 Aufruffehler).
"""
import subprocess
import sys
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "plugins" / "swiss-copy-core" / "skills" / "swiss-copy-core" / "scripts" / "de_ch_lint.py"
AUSGESCHLOSSEN = {".git", "dist", "node_modules", "__pycache__"}


def ignoriert(pfad: Path) -> bool:
    for ordner in [pfad.parent, *pfad.parent.parents]:
        if (ordner / ".de-ch-ignore").exists():
            return True
        if ordner == ROOT:
            break
    return False


def dateien() -> List[Path]:
    treffer = []
    for pfad in sorted(ROOT.rglob("*.md")):
        relativ = pfad.relative_to(ROOT)
        if AUSGESCHLOSSEN.intersection(relativ.parts) or ignoriert(pfad):
            continue
        treffer.append(relativ)
    return treffer


def main() -> int:
    liste = dateien()
    if not liste:
        print("check_docs: keine Markdown-Dateien gefunden", file=sys.stderr)
        return 3
    res = subprocess.run([sys.executable, str(LINT), *map(str, liste)], cwd=ROOT)
    if res.returncode == 0:
        print(f"Doku ok: {len(liste)} Markdown-Dateien ohne Fehler")
    return res.returncode


if __name__ == "__main__":
    sys.exit(main())
