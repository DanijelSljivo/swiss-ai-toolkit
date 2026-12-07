#!/usr/bin/env python3
"""de_ch_lint – prüft deutsche Texte auf Schweizer Hochdeutsch.

Nur Standardbibliothek, Python >= 3.9.
Exit-Codes: 0 = sauber, 1 = nur Hinweise, 2 = Fehler, 3 = Script-/Lexikon-Fehler.
"""
import argparse
import csv
import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_LEXIKON = SCRIPT_DIR.parent / "references" / "lexikon.csv"
REQUIRED_COLUMNS = ("formen", "ch", "stufe", "kontext", "hinweis")
EINZELWORT_RE = re.compile(r"^[^\W\d_]+$")

FEHLER = "FEHLER"
HINWEIS = "HINWEIS"


class LexikonError(Exception):
    """Lexikon fehlt oder ist ungültig."""


@dataclass(frozen=True)
class Eintrag:
    form: str
    ch: str
    stufe: int
    kontext: str
    hinweis: str


def _feld(row: dict, name: str) -> str:
    return (row.get(name) or "").strip()


def load_lexikon(path: Path) -> Dict[str, Eintrag]:
    """Lädt das Lexikon; Schlüssel ist die kleingeschriebene Wortform."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            header = reader.fieldnames or []
            fehlend = [c for c in REQUIRED_COLUMNS if c not in header]
            if fehlend:
                raise LexikonError(f"Spalten fehlen: {', '.join(fehlend)}")
            eintraege: Dict[str, Eintrag] = {}
            for nr, row in enumerate(reader, start=2):
                ch = _feld(row, "ch")
                stufe = _feld(row, "stufe")
                formen = [x.strip() for x in _feld(row, "formen").split("|") if x.strip()]
                if not formen:
                    raise LexikonError(f"Zeile {nr}: 'formen' ist leer")
                if not ch:
                    raise LexikonError(f"Zeile {nr}: 'ch' ist leer")
                if stufe not in ("1", "2"):
                    raise LexikonError(f"Zeile {nr}: 'stufe' muss 1 oder 2 sein")
                for form in formen:
                    form = unicodedata.normalize("NFC", form)
                    if "ß" in form or "ẞ" in form:
                        raise LexikonError(f"Zeile {nr}: Form '{form}' enthält ß")
                    if not EINZELWORT_RE.match(form):
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist kein einzelnes Wort")
                    key = form.lower()
                    if key in eintraege:
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist doppelt")
                    eintraege[key] = Eintrag(form, ch, int(stufe), _feld(row, "kontext"), _feld(row, "hinweis"))
            return eintraege
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise LexikonError(f"Lexikon nicht lesbar: {e}") from e


IGNORE_LINE_RE = re.compile(r"(?<![\w.])de-ch-ignore(?!\w|-file)")
IGNORE_FILE = "de-ch-ignore-file"
WORT_RE = re.compile(r"\w+")
BEZEICHNER_RE = re.compile(r"[\d_]")
TAG_RE = re.compile(r"<[A-Za-z/!?][^>]*>")
FORMAT_BETRAG_ERSATZ = (
    "Schweizer Format: Apostroph als Tausendertrenner, Punkt als Dezimaltrenner (z.B. CHF 1'250.50)"
)
BETRAG_RE = re.compile(
    r"(?:\bCHF|\bFr\.)\s?\d[\d.']*,(?:\d{2}(?!\d)|[–-])"
    r"|\d[\d.']*,(?:\d{2}(?!\d)|[–-])\s?(?:CHF|Fr\.)"
)


@dataclass(frozen=True)
class Fund:
    zeile: int
    spalte: int
    schwere: str
    gefunden: str
    ersatz: str
    kontext: str = ""

    def format(self, name: str) -> str:
        extra = f" ({self.kontext})" if self.kontext else ""
        return f"{name}:{self.zeile}:{self.spalte}  {self.schwere}  {self.gefunden} → {self.ersatz}{extra}"


def _eszett_ersatz(wort: str) -> str:
    """'SS', wenn alle übrigen Buchstaben gross sind, sonst 'ss'."""
    rest = [c for c in wort if c.isalpha() and c not in "ßẞ"]
    ss = "SS" if rest and all(c.isupper() for c in rest) else "ss"
    return wort.replace("ß", ss).replace("ẞ", ss)


def _wort_funde(nr: int, zeile: str, lexikon: Dict[str, Eintrag], hints: bool) -> List[Fund]:
    funde: List[Fund] = []
    for m in WORT_RE.finditer(zeile):
        wort = m.group()
        spalte = m.start() + 1
        if "ß" in wort or "ẞ" in wort:
            ersatz = _eszett_ersatz(wort)
            funde.append(Fund(nr, spalte, FEHLER, wort, ersatz, "ss statt ß"))
        if BEZEICHNER_RE.search(wort):
            continue  # Bezeichner/Dateinamen: keine Lexikon-Treffer
        eintrag = lexikon.get(wort.lower())
        if eintrag is None:
            continue
        if eintrag.stufe == 1:
            funde.append(Fund(nr, spalte, FEHLER, wort, eintrag.ch, eintrag.kontext))
        elif hints:
            funde.append(Fund(nr, spalte, HINWEIS, wort, eintrag.ch, eintrag.kontext))
    return funde


def _format_funde(nr: int, zeile: str) -> List[Fund]:
    funde: List[Fund] = []
    for m in BETRAG_RE.finditer(zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, m.group(), FORMAT_BETRAG_ERSATZ, "Format"))
    for m in re.finditer("€", zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, "€", "CHF bzw. EUR", "Format"))
    for m in re.finditer("„", zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, "„", "«…»", "Format"))
    return funde


def maskiere_html(text: str) -> str:
    """Ersetzt den Inhalt von <...> durch Leerzeichen; Zeilenumbrüche bleiben, Positionen stimmen."""
    return TAG_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


def _zeilen(text: str) -> List[str]:
    """Trennt nur an '\n'; ein '\r' am Zeilenende (CRLF) wird entfernt."""
    return [z[:-1] if z.endswith("\r") else z for z in text.split("\n")]


def lint_text(text: str, lexikon: Dict[str, Eintrag], hints: bool = False, html: bool = False) -> List[Fund]:
    """Prüft einen Text. Hinweise (Stufe 2, Formate) nur mit hints=True; html=True maskiert Tags."""
    text = unicodedata.normalize("NFC", text)
    zeilen = _zeilen(text)
    if any(IGNORE_FILE in z for z in zeilen[:5]):
        return []
    # Marker werden im Original gesucht (z. B. in HTML-Kommentaren), geprüft wird der maskierte Text.
    pruef_zeilen = _zeilen(maskiere_html(text)) if html else zeilen
    funde: List[Fund] = []
    for nr, (original, zeile) in enumerate(zip(zeilen, pruef_zeilen), start=1):
        if IGNORE_LINE_RE.search(original):
            continue
        funde.extend(_wort_funde(nr, zeile, lexikon, hints))
        if hints:
            funde.extend(_format_funde(nr, zeile))
    funde.sort(key=lambda f: (f.zeile, f.spalte))
    return funde


def exit_code(funde: List[Fund]) -> int:
    if any(f.schwere == FEHLER for f in funde):
        return 2
    return 1 if funde else 0


HOOK_EXTENSIONS = {".md", ".txt", ".html", ".eml"}
MAX_HOOK_BYTES = 1_000_000
IGNORE_DIR_MARKER = ".de-ch-ignore"
HOOK_KOPF = "Swiss Copy Core: Text verletzt Schweizer Hochdeutsch. Bitte korrigieren. "
HOOK_KOPF_MARKER = (
    HOOK_KOPF + "Bestätigte Eigennamen und wörtliche Zitate mit <!-- de-ch-ignore --> am Zeilenende markieren.\n"
)
HOOK_KOPF_OHNE_MARKER = (
    HOOK_KOPF + "Bestätigte Eigennamen und wörtliche Zitate bleiben unverändert, kein Marker "
    "(wäre sichtbarer Text): kurz festhalten, dass es ein Eigenname oder Zitat ist.\n"
)


def ignoriert_durch_marker(path: Path) -> bool:
    path = path.resolve()
    for ordner in [path.parent, *path.parent.parents]:
        if (ordner / IGNORE_DIR_MARKER).exists():
            return True
    return False


def run_hook(stdin, lexikon_path: Path, err) -> int:
    """Claude-Code-PostToolUse-Hook. Meldet (Exit 2) nur bei Textfehlern, nie bei eigenen Defekten.

    `stdin` ist ein Stream oder bereits der JSON-Text; gelesen wird innerhalb des try."""
    try:
        daten = json.loads(stdin.read() if hasattr(stdin, "read") else stdin)
        file_path = (daten.get("tool_input") or {}).get("file_path")
        if not file_path:
            return 0
        path = Path(file_path)
        if not path.is_absolute() and daten.get("cwd"):
            path = Path(daten["cwd"]) / path
        if path.suffix.lower() not in HOOK_EXTENSIONS or not path.is_file():
            return 0
        if ignoriert_durch_marker(path):
            return 0
        if path.stat().st_size > MAX_HOOK_BYTES:
            err.write(f"de_ch_lint: {path.name} ist grösser als 1 MB und wurde nicht geprüft.\n")
            return 0
        lexikon = load_lexikon(lexikon_path)
        text = path.read_text(encoding="utf-8-sig")
        alle = lint_text(text, lexikon, html=path.suffix.lower() == ".html")
        funde = [f for f in alle if f.schwere == FEHLER]
        if not funde:
            return 0
        err.write(HOOK_KOPF_MARKER if path.suffix.lower() in (".md", ".html") else HOOK_KOPF_OHNE_MARKER)
        for f in funde:
            err.write(f.format(str(path)) + "\n")
        return 2
    except Exception as e:  # Hook darf nie wegen eigener Defekte melden
        err.write(f"de_ch_lint: Warnung, Prüfung übersprungen ({e.__class__.__name__}: {e})\n")
        return 0


class UsageError(Exception):
    """Aufruffehler (statt argparse-Exit 2, das mit 'Textfehler' kollidiert)."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="de_ch_lint", description="Prüft Texte auf Schweizer Hochdeutsch.", allow_abbrev=False)
    parser.add_argument("dateien", nargs="*", help="Dateien; '-' liest von stdin")
    parser.add_argument("--hints", action="store_true", help="auch Hinweise ausgeben (Stufe 2, Formate)")
    parser.add_argument("--hook", action="store_true", help="Claude-Code-Hook-Modus (JSON auf stdin)")
    parser.add_argument("--check-lexikon", action="store_true", help="nur das Lexikon validieren")
    parser.add_argument("--lexikon", type=Path, default=DEFAULT_LEXIKON, help=argparse.SUPPRESS)
    try:
        args = parser.parse_intermixed_args(argv)
    except UsageError as e:
        if "--hook" in (sys.argv[1:] if argv is None else argv):
            err.write(f"de_ch_lint: Warnung, Prüfung übersprungen ({e.__class__.__name__}: {e})\n")
            return 0
        parser.print_usage(err)
        err.write(f"de_ch_lint: {e}\n")
        return 3
    if args.hook:
        return run_hook(stdin, args.lexikon, err)

    try:
        lexikon = load_lexikon(args.lexikon)
    except LexikonError as e:
        err.write(f"de_ch_lint: {e}\n")
        return 3
    if args.check_lexikon:
        out.write(f"Lexikon ok: {len(lexikon)} Formen\n")
        return 0
    if not args.dateien:
        parser.print_usage(err)
        return 3

    alle: List[Fund] = []
    for name in args.dateien:
        try:
            text = stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            err.write(f"de_ch_lint: {name}: {e}\n")
            return 3
        anzeige = "stdin" if name == "-" else name
        ist_html = name != "-" and Path(name).suffix.lower() == ".html"
        funde = lint_text(text, lexikon, hints=args.hints, html=ist_html)
        for f in funde:
            out.write(f.format(anzeige) + "\n")
        alle.extend(funde)
    return exit_code(alle)


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    if sys.stdin is None:
        _eingabe = io.StringIO("")
    else:
        _eingabe = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    sys.exit(main(stdin=_eingabe))
