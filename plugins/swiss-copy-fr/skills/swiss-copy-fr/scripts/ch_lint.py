#!/usr/bin/env python3
"""ch_lint – prüft französische oder italienische Texte auf Schweizer Sprachgebrauch.

Dasselbe Script liegt identisch in swiss-copy-fr und swiss-copy-it; die Sprache ergibt sich aus
dem Skill-Ordner (swiss-copy-fr / swiss-copy-it) oder aus --sprache. Das Lexikon liegt in
../references/lexikon.csv und darf Wortgruppen enthalten («soixante-dix», «patente di guida»).

Nur Standardbibliothek, Python >= 3.9.
Exit-Codes: 0 = sauber, 1 = nur Hinweise, 2 = Fehler, 3 = Script-/Lexikon-Fehler.
"""
import argparse
import csv
import io
import re
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Pattern, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_LEXIKON = SCRIPT_DIR.parent / "references" / "lexikon.csv"
REQUIRED_COLUMNS = ("formen", "ch", "stufe", "kontext", "hinweis")
SPRACHEN = ("fr", "it")

FEHLER = "FEHLER"
HINWEIS = "HINWEIS"

# Wort, optional weitere Wörter getrennt durch Leerzeichen, Bindestrich, Apostroph oder Punkt.
FORM_RE = re.compile(r"^[^\W\d_]+(?:(?:[ \-'.]|\. )[^\W\d_]+)*\.?$")
TRENNER_RE = re.compile(r"[\s  \-‐‑]+")


def sprache_aus_ordner(script_dir: Path = SCRIPT_DIR) -> Optional[str]:
    name = script_dir.parent.name  # swiss-copy-fr / swiss-copy-it
    for s in SPRACHEN:
        if name.endswith("-" + s):
            return s
    return None


class LexikonError(Exception):
    """Lexikon fehlt oder ist ungültig."""


@dataclass(frozen=True)
class Eintrag:
    form: str
    ch: str
    stufe: int
    kontext: str
    hinweis: str


def schluessel(text: str) -> str:
    """Vergleichsform: NFC, klein, typografischer Apostroph → ', Bindestrich/Leerzeichen → ein Leerzeichen."""
    text = unicodedata.normalize("NFC", text).lower().replace("’", "'")
    return TRENNER_RE.sub(" ", text).strip()


def _feld(row: dict, name: str) -> str:
    return (row.get(name) or "").strip()


def load_lexikon(path: Path) -> Dict[str, Eintrag]:
    """Lädt das Lexikon; Schlüssel ist die Vergleichsform (siehe schluessel)."""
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
                    form = unicodedata.normalize("NFC", form).replace("’", "'")
                    if not FORM_RE.match(form):
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist kein Wort und keine Wortgruppe")
                    key = schluessel(form)
                    if key in eintraege:
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist doppelt")
                    eintraege[key] = Eintrag(form, ch, int(stufe), _feld(row, "kontext"), _feld(row, "hinweis"))
            return eintraege
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise LexikonError(f"Lexikon nicht lesbar: {e}") from e


def _form_muster(form: str) -> str:
    teile = []
    for zeichen in form:
        if zeichen in " -":
            teile.append(r"[\s  \-‐‑]+")
        elif zeichen == "'":
            teile.append("['’]")
        else:
            teile.append(re.escape(zeichen))
    # Wortgrenzen: kein Buchstabe/Ziffer davor oder danach; ein Punkt am Formende ist Teil der Form.
    muster = "".join(teile) + ("" if form.endswith(".") else "(?!\\w)")
    # Abkürzungen mit mehreren Grossbuchstaben (SpA, RIB, INPS) nur in genau dieser Schreibung,
    # damit z.B. «spa» (Wellness) nicht als «SpA» gilt.
    if sum(c.isupper() for c in form) >= 2:
        muster = "(?-i:" + muster + ")"
    return "(?<!\\w)" + muster


def lexikon_regex(lexikon: Dict[str, Eintrag]) -> Optional[Pattern]:
    if not lexikon:
        return None
    # Längste Formen zuerst, damit «quatre-vingt-dix-neuf» vor «quatre-vingt-dix» greift.
    formen = sorted({e.form for e in lexikon.values()}, key=lambda f: (-len(f), f))
    return re.compile("|".join(_form_muster(f) for f in formen), re.IGNORECASE)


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


# Formathinweise je Sprache: (Regex, Ersatz). Nur mit --hints.
GEMEINSAME_FORMATE: List[Tuple[str, str]] = [
    ("€", "CHF (bzw. EUR, wenn wirklich Euro gemeint sind)"),
    ("[“”„]", "«…» (Guillemets)"),
    (r"(?:\bCHF|\bFr\.)\s?\d{1,3}(?:\.\d{3})+,\d{2}\b", "CHF 1'250.50 (Schweizer Betragsformat)"),
]
FORMATE: Dict[str, List[Tuple[str, str]]] = {
    "fr": GEMEINSAME_FORMATE + [
        (r"\b1(?:ère|ere)\b", "1re"),
        (r"\b\d+(?:ème|eme|ième|è)s?\b", "2e, 3e … (Ordinalzahl)"),
        (r"\b\d{1,2}h\d{2}\b", "14 h 30 (BK) oder 14.30"),
    ],
    "it": list(GEMEINSAME_FORMATE),
}


def _kompiliere_formate(sprache: str) -> List[Tuple[Pattern, str]]:
    return [(re.compile(m), e) for m, e in FORMATE[sprache]]


def _zeilen(text: str) -> List[str]:
    return [z[:-1] if z.endswith("\r") else z for z in text.split("\n")]


TAG_RE = re.compile(r"<[A-Za-z/!?][^>]*>")


def maskiere_html(text: str) -> str:
    return TAG_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), text)


class Linter:
    def __init__(self, lexikon: Dict[str, Eintrag], sprache: str):
        self.lexikon = lexikon
        self.sprache = sprache
        self.regex = lexikon_regex(lexikon)
        self.formate = _kompiliere_formate(sprache)
        self.zeilen_marker = re.compile(rf"(?<![\w.]){sprache}-ch-ignore(?!\w|-file)")
        self.datei_marker = f"{sprache}-ch-ignore-file"

    def lint(self, text: str, hints: bool = False, html: bool = False) -> List[Fund]:
        text = unicodedata.normalize("NFC", text)
        zeilen = _zeilen(text)
        if any(self.datei_marker in z for z in zeilen[:5]):
            return []
        pruef = _zeilen(maskiere_html(text)) if html else zeilen
        funde: List[Fund] = []
        for nr, (original, zeile) in enumerate(zip(zeilen, pruef), start=1):
            if self.zeilen_marker.search(original):
                continue
            if self.regex:
                for m in self.regex.finditer(zeile):
                    e = self.lexikon.get(schluessel(m.group()))
                    if e is None:
                        continue
                    if e.stufe == 1:
                        funde.append(Fund(nr, m.start() + 1, FEHLER, m.group(), e.ch, e.kontext))
                    elif hints:
                        funde.append(Fund(nr, m.start() + 1, HINWEIS, m.group(), e.ch, e.kontext))
            if hints:
                for muster, ersatz in self.formate:
                    for m in muster.finditer(zeile):
                        funde.append(Fund(nr, m.start() + 1, HINWEIS, m.group(), ersatz, "Format"))
        funde.sort(key=lambda f: (f.zeile, f.spalte))
        return funde


def exit_code(funde: List[Fund]) -> int:
    if any(f.schwere == FEHLER for f in funde):
        return 2
    return 1 if funde else 0


class UsageError(Exception):
    """Aufruffehler (statt argparse-Exit 2, das mit 'Textfehler' kollidiert)."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="ch_lint", description="Prüft französische oder italienische Texte auf Schweizer Sprachgebrauch.",
                     allow_abbrev=False)
    parser.add_argument("dateien", nargs="*", help="Dateien; '-' liest von stdin")
    parser.add_argument("--hints", action="store_true", help="auch Hinweise ausgeben (Stufe 2, Formate)")
    parser.add_argument("--sprache", choices=SPRACHEN, help="fr oder it (Standard: aus dem Skill-Ordner)")
    parser.add_argument("--check-lexikon", action="store_true", help="nur das Lexikon validieren")
    parser.add_argument("--lexikon", type=Path, default=DEFAULT_LEXIKON, help=argparse.SUPPRESS)
    try:
        args = parser.parse_intermixed_args(argv)
        sprache = args.sprache or sprache_aus_ordner()
        if sprache is None:
            raise UsageError("Sprache unbekannt: --sprache fr oder --sprache it angeben")
    except UsageError as e:
        parser.print_usage(err)
        err.write(f"ch_lint: {e}\n")
        return 3

    try:
        lexikon = load_lexikon(args.lexikon)
    except LexikonError as e:
        err.write(f"ch_lint: {e}\n")
        return 3
    if args.check_lexikon:
        out.write(f"Lexikon ok ({sprache}): {len(lexikon)} Formen\n")
        return 0
    if not args.dateien:
        parser.print_usage(err)
        return 3

    linter = Linter(lexikon, sprache)
    alle: List[Fund] = []
    for name in args.dateien:
        try:
            text = stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            err.write(f"ch_lint: {name}: {e}\n")
            return 3
        anzeige = "stdin" if name == "-" else name
        ist_html = name != "-" and Path(name).suffix.lower() == ".html"
        funde = linter.lint(text, hints=args.hints, html=ist_html)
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
