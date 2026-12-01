# Swiss Copy Core – Umsetzungsplan

> Historischer Umsetzungsplan. Bewusste Abweichungen sind in CHANGELOG.md dokumentiert.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Ziel:** Claude Skill + Lint-Script + Claude-Code-Hook, die Texte in Schweizer Hochdeutsch schreiben und prüfen (Spec: `docs/specs/2026-12-01-swiss-copy-core-design.md`).

**Architektur:** Ein Plugin `swiss-copy-core` im Marketplace-Repo `swiss-ai-toolkit`. Der Skill-Ordner enthält `SKILL.md`, Referenzdateien und das Lint-Script `de_ch_lint.py`. Das Script (nur Standardbibliothek) wird vom Hook, vom Review-Modus und in claude.ai genutzt.

**Tech-Stack:** Python ≥ 3.9 (nur Standardbibliothek, `unittest`), Claude-Code-Plugin-Format (`marketplace.json`, `plugin.json`, `hooks/hooks.json`), Bash für das Packaging.

**Konventionen**
- Repo-Wurzel: `~/Projects/swiss-ai-toolkit` (alle Pfade relativ dazu).
- Testbefehl: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
- Jede Commit-Message endet mit der Zeile `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` (zweites `-m`).
- Schweizer Schreibweise in allen Texten. Zeilen, die absichtlich falsche Formen zeigen (Beispiele), tragen `<!-- de-ch-ignore -->`.
- Abweichung zur Spec: Es gibt keinen Ordner `tests/fixtures/`. Die Tests erzeugen ihre Dateien in Temp-Ordnern.

## Dateistruktur

| Datei | Verantwortung |
|---|---|
| `.claude-plugin/marketplace.json` | Marketplace-Definition, listet das Plugin |
| `.gitignore` | `.DS_Store`, `__pycache__/`, `*.pyc`, `dist/` |
| `LICENSE` | MIT |
| `README.md` | Doku Deutsch + Englisch |
| `CONTRIBUTING.md` | Lexikon-Beiträge, Stufen, Tests |
| `CHANGELOG.md` | Versionen |
| `plugins/swiss-copy-core/.claude-plugin/plugin.json` | Plugin-Metadaten |
| `plugins/swiss-copy-core/hooks/hooks.json` | PostToolUse-Hook |
| `plugins/swiss-copy-core/scripts/package.sh` | zip für claude.ai |
| `plugins/swiss-copy-core/skills/swiss-copy-core/SKILL.md` | Kernregeln, Modi, Verweise |
| `…/references/lexikon.csv` | Teutonismen (Stufe 1) und Helvetismen (Stufe 2) |
| `…/references/formate.md` | Zahlen, Geld, Datum, Telefon, Adresse, Anführungszeichen |
| `…/references/tonalitaet.md` | 5 Presets |
| `…/references/korrespondenz.md` | Briefnorm + 10 Bausteine |
| `…/references/review.md` | Review-Ablauf und Ausgabeformat |
| `…/scripts/de_ch_lint.py` | Lexikon laden, Text prüfen, CLI, Hook |
| `plugins/swiss-copy-core/tests/test_lint.py` | Unit-Tests |
| `plugins/swiss-copy-core/tests/evals.md` | 10 manuelle Skill-Evals |

`…` = `plugins/swiss-copy-core/skills/swiss-copy-core`

---

### Task 0: Git-Identität und Spec-Commit

- [ ] **Schritt 1: Identität nur für dieses Repo setzen**

```bash
cd ~/Projects/swiss-ai-toolkit
git config user.name "Danijel Sljivo"
git config user.email "<private E-Mail-Adresse>"
git config user.name && git config user.email
```
Erwartet: die beiden eingegebenen Werte.

- [ ] **Schritt 2: Spec und Plan committen**

```bash
git add docs/
git commit -m "docs: Spec und Umsetzungsplan Swiss Copy Core" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 1: Plugin-Gerüst

**Dateien:** Create `.gitignore`, `LICENSE`, `.claude-plugin/marketplace.json`, `plugins/swiss-copy-core/.claude-plugin/plugin.json`

- [ ] **Schritt 1: `.gitignore`**

```
.DS_Store
__pycache__/
*.pyc
dist/
```

- [ ] **Schritt 2: `LICENSE`** (MIT, Inhaber = `Danijel Sljivo`)

```
MIT License

Copyright (c) 2026 Danijel Sljivo

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Schritt 3: `.claude-plugin/marketplace.json`**

```json
{
  "name": "swiss-ai-toolkit",
  "owner": { "name": "Danijel Sljivo" },
  "metadata": {
    "description": "Claude Skills, Hooks und MCP-Server für die Schweiz",
    "version": "0.1.0"
  },
  "plugins": [
    {
      "name": "swiss-copy-core",
      "source": "./plugins/swiss-copy-core",
      "description": "Schweizer Hochdeutsch schreiben und prüfen: ss, Schweizer Wortwahl, Formate, Tonalität, Korrespondenz",
      "version": "0.1.0"
    }
  ]
}
```

- [ ] **Schritt 4: `plugins/swiss-copy-core/.claude-plugin/plugin.json`**

```json
{
  "name": "swiss-copy-core",
  "version": "0.1.0",
  "description": "Schweizer Hochdeutsch schreiben und prüfen: ss, Schweizer Wortwahl, Formate, Tonalität, Korrespondenz",
  "author": { "name": "Danijel Sljivo" },
  "license": "MIT",
  "keywords": ["schweiz", "de-ch", "swiss-german", "copywriting", "lint"]
}
```

- [ ] **Schritt 5: JSON validieren**

```bash
python3 -m json.tool .claude-plugin/marketplace.json >/dev/null && python3 -m json.tool plugins/swiss-copy-core/.claude-plugin/plugin.json >/dev/null && echo ok
```
Erwartet: `ok`

- [ ] **Schritt 6: Commit**

```bash
git add .gitignore LICENSE .claude-plugin plugins/swiss-copy-core/.claude-plugin
git commit -m "chore: Marketplace- und Plugin-Gerüst" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Lexikon laden

**Dateien:** Create `…/scripts/de_ch_lint.py`, `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Testdatei mit Hilfsklassen und Lexikon-Tests anlegen**

`plugins/swiss-copy-core/tests/test_lint.py`:
```python
import csv
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "swiss-copy-core"
SCRIPT = SKILL / "scripts" / "de_ch_lint.py"
LEXIKON = SKILL / "references" / "lexikon.csv"

_spec = importlib.util.spec_from_file_location("de_ch_lint", SCRIPT)
lint = importlib.util.module_from_spec(_spec)
sys.modules["de_ch_lint"] = lint
_spec.loader.exec_module(lint)

TEST_LEXIKON = (
    "formen,ch,stufe,kontext,hinweis\n"
    "Sahne|Sahnen,Rahm,1,Küche,\n"
    "parken|parkt|parkte|geparkt,parkieren,1,Verkehr,Parkplatz bleibt korrekt\n"
    "Fahrrad|Fahrrads|Fahrräder|Fahrrädern,Velo,2,Verkehr,\n"
)


class TempDirTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def schreibe(self, name, inhalt):
        pfad = self.tmp / name
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")
        return pfad

    def lexikon_datei(self, inhalt=TEST_LEXIKON):
        return self.schreibe("lexikon.csv", inhalt)


KOPF = "formen,ch,stufe,kontext,hinweis\n"


class LexikonTests(TempDirTestCase):
    def test_laedt_alle_formen_klein_geschrieben(self):
        lex = lint.load_lexikon(self.lexikon_datei())
        self.assertEqual(len(lex), 10)
        self.assertEqual(lex["geparkt"].ch, "parkieren")
        self.assertEqual(lex["sahne"].stufe, 1)
        self.assertEqual(lex["fahrrad"].stufe, 2)

    def test_fehlende_spalten(self):
        pfad = self.lexikon_datei("formen,ch,stufe\nSahne,Rahm,1\n")
        with self.assertRaisesRegex(lint.LexikonError, "Spalten fehlen: kontext, hinweis"):
            lint.load_lexikon(pfad)

    def test_doppelte_form(self):
        pfad = self.lexikon_datei(TEST_LEXIKON + "sahne,Nidel,2,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "doppelt"):
            lint.load_lexikon(pfad)

    def test_ungueltige_stufe(self):
        pfad = self.lexikon_datei(KOPF + "Sahne,Rahm,3,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "'stufe' muss 1 oder 2 sein"):
            lint.load_lexikon(pfad)

    def test_form_muss_einzelnes_wort_sein(self):
        pfad = self.lexikon_datei(KOPF + "Guten Tag,Grüezi,2,Alltag,\n")
        with self.assertRaisesRegex(lint.LexikonError, "kein einzelnes Wort"):
            lint.load_lexikon(pfad)

    def test_leeres_ch(self):
        pfad = self.lexikon_datei(KOPF + "Sahne,,1,Küche,\n")
        with self.assertRaisesRegex(lint.LexikonError, "'ch' ist leer"):
            lint.load_lexikon(pfad)

    def test_fehlende_datei(self):
        with self.assertRaisesRegex(lint.LexikonError, "nicht lesbar"):
            lint.load_lexikon(self.tmp / "fehlt.csv")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Schritt 2: Test laufen lassen, er muss scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: FEHLER, weil `de_ch_lint.py` nicht existiert (`FileNotFoundError`).

- [ ] **Schritt 3: Script mit Lexikon-Loader anlegen**

`…/scripts/de_ch_lint.py`:
```python
#!/usr/bin/env python3
"""de_ch_lint – prüft deutsche Texte auf Schweizer Hochdeutsch.

Nur Standardbibliothek, Python >= 3.9.
Exit-Codes: 0 = sauber, 1 = nur Hinweise, 2 = Fehler, 3 = Script-/Lexikon-Fehler.
"""
import argparse
import csv
import json
import re
import sys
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
        with open(path, encoding="utf-8", newline="") as f:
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
                    if not EINZELWORT_RE.match(form):
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist kein einzelnes Wort")
                    key = form.lower()
                    if key in eintraege:
                        raise LexikonError(f"Zeile {nr}: Form '{form}' ist doppelt")
                    eintraege[key] = Eintrag(form, ch, int(stufe), _feld(row, "kontext"), _feld(row, "hinweis"))
            return eintraege
    except OSError as e:
        raise LexikonError(f"Lexikon nicht lesbar: {e}") from e
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 7 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py plugins/swiss-copy-core/tests/test_lint.py
git commit -m "feat(lint): Lexikon laden und validieren" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Text prüfen (ß, Lexikon, Ausnahmen)

**Dateien:** Modify `…/scripts/de_ch_lint.py`, `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Tests ergänzen** (vor `if __name__ == "__main__":` einfügen)

```python
class LintTextTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.lex = lint.load_lexikon(self.lexikon_datei())

    def test_eszett_ist_fehler(self):
        funde = lint.lint_text("Die Straße ist gross.", self.lex)
        self.assertEqual(len(funde), 1)
        f = funde[0]
        self.assertEqual(
            (f.zeile, f.spalte, f.schwere, f.gefunden, f.ersatz),
            (1, 5, "FEHLER", "Straße", "Strasse"),
        )

    def test_grosses_eszett(self):
        funde = lint.lint_text("STRAẞE", self.lex)
        self.assertEqual(funde[0].ersatz, "STRASSE")

    def test_stufe1_alle_formen_und_grossschreibung(self):
        funde = lint.lint_text("Er parkte.\nSahne dazu.\nGEPARKT", self.lex)
        self.assertEqual(
            [(f.zeile, f.gefunden, f.ersatz) for f in funde],
            [(1, "parkte", "parkieren"), (2, "Sahne", "Rahm"), (3, "GEPARKT", "parkieren")],
        )
        self.assertTrue(all(f.schwere == "FEHLER" for f in funde))

    def test_keine_treffer_in_wortteilen(self):
        self.assertEqual(lint.lint_text("Sahnetorte und Parkplatz", self.lex), [])

    def test_stufe2_nur_mit_hints(self):
        text = "Mit dem Fahrrad."
        self.assertEqual(lint.lint_text(text, self.lex), [])
        funde = lint.lint_text(text, self.lex, hints=True)
        self.assertEqual([(f.schwere, f.ersatz) for f in funde], [("HINWEIS", "Velo")])

    def test_zeile_ignorieren(self):
        text = "Hotel Weißes Rössl <!-- de-ch-ignore -->\nDie Straße"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [2])

    def test_datei_ignorieren(self):
        text = "<!-- de-ch-ignore-file -->\nDie Straße"
        self.assertEqual(lint.lint_text(text, self.lex), [])

    def test_datei_marker_nur_in_ersten_fuenf_zeilen(self):
        text = "a\nb\nc\nd\ne\nde-ch-ignore-file\nDie Straße"
        self.assertEqual([f.zeile for f in lint.lint_text(text, self.lex)], [7])

    def test_fund_format(self):
        f = lint.Fund(3, 7, "FEHLER", "Sahne", "Rahm", "Küche")
        self.assertEqual(f.format("brief.md"), "brief.md:3:7  FEHLER  Sahne → Rahm (Küche)")
        f2 = lint.Fund(1, 1, "HINWEIS", "„", "«…»")
        self.assertEqual(f2.format("x"), "x:1:1  HINWEIS  „ → «…»")
```

- [ ] **Schritt 2: Tests laufen lassen, sie müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: `AttributeError: module 'de_ch_lint' has no attribute 'lint_text'` (bzw. `Fund`).

- [ ] **Schritt 3: Implementierung** (unter `load_lexikon` anfügen)

```python
IGNORE_LINE = "de-ch-ignore"
IGNORE_FILE = "de-ch-ignore-file"
WORT_RE = re.compile(r"[^\W\d_]+")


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


def _wort_funde(nr: int, zeile: str, lexikon: Dict[str, Eintrag], hints: bool) -> List[Fund]:
    funde: List[Fund] = []
    for m in WORT_RE.finditer(zeile):
        wort = m.group()
        spalte = m.start() + 1
        if "ß" in wort or "ẞ" in wort:
            ersatz = wort.replace("ß", "ss").replace("ẞ", "SS")
            funde.append(Fund(nr, spalte, FEHLER, wort, ersatz, "ss statt ß"))
        eintrag = lexikon.get(wort.lower())
        if eintrag is None:
            continue
        if eintrag.stufe == 1:
            funde.append(Fund(nr, spalte, FEHLER, wort, eintrag.ch, eintrag.kontext))
        elif hints:
            funde.append(Fund(nr, spalte, HINWEIS, wort, eintrag.ch, eintrag.kontext))
    return funde


def lint_text(text: str, lexikon: Dict[str, Eintrag], hints: bool = False) -> List[Fund]:
    """Prüft einen Text. Hinweise (Stufe 2, Formate) nur mit hints=True."""
    zeilen = text.splitlines()
    if any(IGNORE_FILE in z for z in zeilen[:5]):
        return []
    funde: List[Fund] = []
    for nr, zeile in enumerate(zeilen, start=1):
        if IGNORE_LINE in zeile:
            continue
        funde.extend(_wort_funde(nr, zeile, lexikon, hints))
    funde.sort(key=lambda f: (f.zeile, f.spalte))
    return funde
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 16 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core
git commit -m "feat(lint): Eszett, Lexikon-Stufen und Ignore-Marker" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Format-Hinweise und Exit-Codes

**Dateien:** Modify `…/scripts/de_ch_lint.py`, `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Tests ergänzen** (vor `if __name__ == "__main__":`)

```python
class FormatTests(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.lex = lint.load_lexikon(self.lexikon_datei())

    def hinweise(self, text):
        return [(f.gefunden, f.schwere) for f in lint.lint_text(text, self.lex, hints=True)]

    def test_betrag_mit_dezimalkomma(self):
        self.assertEqual(self.hinweise("Total 1.250,50 CHF"), [("1.250,50 CHF", "HINWEIS")])
        self.assertEqual(self.hinweise("Preis: Fr. 50,–"), [("Fr. 50,–", "HINWEIS")])
        self.assertEqual(self.hinweise("CHF 1'250.50"), [])

    def test_euro_zeichen(self):
        self.assertEqual(self.hinweise("Kostet 20 €"), [("€", "HINWEIS")])

    def test_deutsche_anfuehrungszeichen(self):
        self.assertEqual(self.hinweise("Er sagte „Hallo“."), [("„", "HINWEIS")])

    def test_formate_ohne_hints_still(self):
        self.assertEqual(lint.lint_text("1.250,50 CHF und 20 € „x“", self.lex), [])


class ExitCodeTests(unittest.TestCase):
    def test_codes(self):
        F = lint.Fund
        self.assertEqual(lint.exit_code([]), 0)
        self.assertEqual(lint.exit_code([F(1, 1, "HINWEIS", "a", "b")]), 1)
        self.assertEqual(lint.exit_code([F(1, 1, "HINWEIS", "a", "b"), F(1, 2, "FEHLER", "c", "d")]), 2)
```

- [ ] **Schritt 2: Tests laufen lassen, sie müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: `test_betrag_mit_dezimalkomma`, `test_euro_zeichen` und `test_deutsche_anfuehrungszeichen` scheitern (leere Liste), `test_codes` mit `AttributeError: … 'exit_code'`.

- [ ] **Schritt 3: Implementierung**

Unter `WORT_RE` einfügen:
```python
BETRAG_RE = re.compile(
    r"(?:\bCHF|\bFr\.)\s?\d[\d.']*,(?:\d{2}|[–-])"
    r"|\d[\d.']*,(?:\d{2}|[–-])\s?(?:CHF|Fr\.)"
)
```

Unter `_wort_funde` einfügen:
```python
def _format_funde(nr: int, zeile: str) -> List[Fund]:
    funde: List[Fund] = []
    for m in BETRAG_RE.finditer(zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, m.group(), "CHF 1'250.50 (Apostroph, Dezimalpunkt)", "Format"))
    for m in re.finditer("€", zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, "€", "CHF", "Format"))
    for m in re.finditer("„", zeile):
        funde.append(Fund(nr, m.start() + 1, HINWEIS, "„", "«…»", "Format"))
    return funde
```

In `lint_text` die Schleife ersetzen durch:
```python
    for nr, zeile in enumerate(zeilen, start=1):
        if IGNORE_LINE in zeile:
            continue
        funde.extend(_wort_funde(nr, zeile, lexikon, hints))
        if hints:
            funde.extend(_format_funde(nr, zeile))
```

Am Dateiende anfügen:
```python
def exit_code(funde: List[Fund]) -> int:
    if any(f.schwere == FEHLER for f in funde):
        return 2
    return 1 if funde else 0
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 21 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core
git commit -m "feat(lint): Format-Hinweise und Exit-Codes" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Kommandozeile

**Dateien:** Modify `…/scripts/de_ch_lint.py`, `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Tests ergänzen** (vor `if __name__ == "__main__":`)

```python
class CliTests(TempDirTestCase):
    def run_main(self, argv, stdin_text=""):
        out, err = io.StringIO(), io.StringIO()
        code = lint.main(argv, stdin=io.StringIO(stdin_text), out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def test_datei_mit_fehler(self):
        lex = self.lexikon_datei()
        datei = self.schreibe("brief.md", "Mit Sahne.\n")
        code, out, _ = self.run_main(["--lexikon", str(lex), str(datei)])
        self.assertEqual(code, 2)
        self.assertEqual(out.strip(), f"{datei}:1:5  FEHLER  Sahne → Rahm (Küche)")

    def test_stdin_mit_hints(self):
        lex = self.lexikon_datei()
        code, out, _ = self.run_main(["--lexikon", str(lex), "--hints", "-"], "Mit dem Fahrrad.")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "stdin:1:9  HINWEIS  Fahrrad → Velo (Verkehr)")

    def test_sauberer_text(self):
        lex = self.lexikon_datei()
        datei = self.schreibe("ok.md", "Mit Rahm parkieren.\n")
        code, out, _ = self.run_main(["--lexikon", str(lex), str(datei)])
        self.assertEqual((code, out), (0, ""))

    def test_check_lexikon(self):
        code, out, _ = self.run_main(["--lexikon", str(self.lexikon_datei()), "--check-lexikon"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "Lexikon ok: 10 Formen")

    def test_defektes_lexikon(self):
        lex = self.lexikon_datei("formen,ch\n")
        code, _, err = self.run_main(["--lexikon", str(lex), "--check-lexikon"])
        self.assertEqual(code, 3)
        self.assertIn("Spalten fehlen", err)

    def test_ohne_dateien(self):
        code, _, _ = self.run_main(["--lexikon", str(self.lexikon_datei())])
        self.assertEqual(code, 3)

    def test_unlesbare_datei(self):
        code, _, err = self.run_main(["--lexikon", str(self.lexikon_datei()), str(self.tmp / "fehlt.md")])
        self.assertEqual(code, 3)
        self.assertIn("fehlt.md", err)
```

- [ ] **Schritt 2: Tests laufen lassen, sie müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: `AttributeError: module 'de_ch_lint' has no attribute 'main'`.

- [ ] **Schritt 3: Implementierung** (am Dateiende anfügen)

```python
def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = argparse.ArgumentParser(prog="de_ch_lint", description="Prüft Texte auf Schweizer Hochdeutsch.")
    parser.add_argument("dateien", nargs="*", help="Dateien; '-' liest von stdin")
    parser.add_argument("--hints", action="store_true", help="auch Hinweise ausgeben (Stufe 2, Formate)")
    parser.add_argument("--hook", action="store_true", help="Claude-Code-Hook-Modus (JSON auf stdin)")
    parser.add_argument("--check-lexikon", action="store_true", help="nur das Lexikon validieren")
    parser.add_argument("--lexikon", type=Path, default=DEFAULT_LEXIKON, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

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
            text = stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            err.write(f"de_ch_lint: {name}: {e}\n")
            return 3
        anzeige = "stdin" if name == "-" else name
        funde = lint_text(text, lexikon, hints=args.hints)
        for f in funde:
            out.write(f.format(anzeige) + "\n")
        alle.extend(funde)
    return exit_code(alle)


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 28 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core
git commit -m "feat(lint): Kommandozeile mit Dateien, stdin und Lexikon-Check" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Hook-Modus

**Dateien:** Modify `…/scripts/de_ch_lint.py`, `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Tests ergänzen** (vor `if __name__ == "__main__":`)

```python
class HookTests(TempDirTestCase):
    def hook(self, daten, lexikon=None):
        err = io.StringIO()
        lexikon = lexikon or self.lexikon_datei()
        roh = daten if isinstance(daten, str) else json.dumps(daten)
        code = lint.run_hook(roh, lexikon, err)
        return code, err.getvalue()

    def event(self, pfad, tool="Write"):
        return {
            "hook_event_name": "PostToolUse",
            "tool_name": tool,
            "cwd": str(self.tmp),
            "tool_input": {"file_path": str(pfad)},
        }

    def test_fehler_ergibt_exit_2(self):
        datei = self.schreibe("text.md", "Die Straße und Sahne.\nMit dem Fahrrad.\n")
        code, err = self.hook(self.event(datei))
        self.assertEqual(code, 2)
        self.assertIn("Straße → Strasse", err)
        self.assertIn("Sahne → Rahm", err)
        self.assertNotIn("Fahrrad", err)

    def test_edit_event(self):
        datei = self.schreibe("text.txt", "Sahne")
        code, _ = self.hook(self.event(datei, tool="Edit"))
        self.assertEqual(code, 2)

    def test_relativer_pfad_mit_cwd(self):
        self.schreibe("sub/a.txt", "Sahne")
        code, _ = self.hook(self.event("sub/a.txt"))
        self.assertEqual(code, 2)

    def test_nicht_textdatei_wird_uebersprungen(self):
        datei = self.schreibe("code.py", "x = 'Straße'")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_marker_in_uebergeordnetem_ordner(self):
        self.schreibe(".de-ch-ignore", "")
        datei = self.schreibe("de/text.md", "Die Straße")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_sauberer_text(self):
        datei = self.schreibe("ok.md", "Die Strasse")
        self.assertEqual(self.hook(self.event(datei)), (0, ""))

    def test_defektes_lexikon_blockiert_nie(self):
        lex = self.lexikon_datei("kaputt\n")
        datei = self.schreibe("text.md", "Die Straße")
        code, err = self.hook(self.event(datei), lexikon=lex)
        self.assertEqual(code, 0)
        self.assertIn("Warnung", err)

    def test_kaputtes_json_blockiert_nie(self):
        code, err = self.hook("{kein json")
        self.assertEqual(code, 0)
        self.assertIn("Warnung", err)

    def test_grosse_datei(self):
        datei = self.schreibe("gross.md", "a" * (lint.MAX_HOOK_BYTES + 1))
        code, err = self.hook(self.event(datei))
        self.assertEqual(code, 0)
        self.assertIn("grösser als 1 MB", err)

    def test_fehlender_file_path(self):
        self.assertEqual(self.hook({"tool_input": {}}), (0, ""))

    def test_cli_hook_modus(self):
        datei = self.schreibe("text.md", "Sahne")
        out, err = io.StringIO(), io.StringIO()
        code = lint.main(
            ["--hook", "--lexikon", str(self.lexikon_datei())],
            stdin=io.StringIO(json.dumps(self.event(datei))), out=out, err=err,
        )
        self.assertEqual(code, 2)
        self.assertIn("Sahne → Rahm", err.getvalue())
```

- [ ] **Schritt 2: Tests laufen lassen, sie müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: `AttributeError: … 'run_hook'` bzw. `'MAX_HOOK_BYTES'`. `test_cli_hook_modus` scheitert mit Exit 3 (keine Dateien).

- [ ] **Schritt 3: Implementierung**

Unter `BETRAG_RE` einfügen:
```python
HOOK_EXTENSIONS = {".md", ".txt", ".html", ".eml"}
MAX_HOOK_BYTES = 1_000_000
IGNORE_DIR_MARKER = ".de-ch-ignore"
HOOK_KOPF = (
    "Swiss Copy Core: Text verletzt Schweizer Hochdeutsch. Bitte korrigieren. "
    "Eigennamen und wörtliche Zitate mit 'de-ch-ignore' markieren.\n"
)
```

Vor `main` einfügen:
```python
def ignoriert_durch_marker(path: Path) -> bool:
    for ordner in [path.parent, *path.parent.parents]:
        if (ordner / IGNORE_DIR_MARKER).exists():
            return True
    return False


def run_hook(stdin_text: str, lexikon_path: Path, err) -> int:
    """Claude-Code-PostToolUse-Hook. Blockiert (Exit 2) nur bei Textfehlern, nie bei eigenen Defekten."""
    try:
        daten = json.loads(stdin_text)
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
        funde = [f for f in lint_text(path.read_text(encoding="utf-8"), lexikon) if f.schwere == FEHLER]
        if not funde:
            return 0
        err.write(HOOK_KOPF)
        for f in funde:
            err.write(f.format(str(path)) + "\n")
        return 2
    except Exception as e:  # Hook darf nie wegen eigener Defekte blockieren
        err.write(f"de_ch_lint: Warnung, Prüfung übersprungen ({e.__class__.__name__}: {e})\n")
        return 0
```

In `main` direkt nach `args = parser.parse_args(argv)` einfügen:
```python
    if args.hook:
        return run_hook(stdin.read(), args.lexikon, err)
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 39 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core
git commit -m "feat(lint): Hook-Modus mit Opt-out und Fehlertoleranz" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Lexikon v1

**Dateien:** Create `…/references/lexikon.csv`; Modify `plugins/swiss-copy-core/tests/test_lint.py`

- [ ] **Schritt 1: Test für das echte Lexikon ergänzen** (vor `if __name__ == "__main__":`)

```python
class EchtesLexikonTests(unittest.TestCase):
    def test_gueltig_und_mindestens_150_eintraege(self):
        lex = lint.load_lexikon(LEXIKON)
        with open(LEXIKON, encoding="utf-8", newline="") as f:
            zeilen = sum(1 for _ in csv.DictReader(f))
        self.assertGreaterEqual(zeilen, 150)
        self.assertEqual(lex["sahne"].ch, "Rahm")
        self.assertEqual(lex["parken"].ch, "parkieren")
        self.assertEqual(lex["grillen"].ch, "grillieren")

    def test_ersatz_ist_nie_selbst_eine_form(self):
        lex = lint.load_lexikon(LEXIKON)
        for eintrag in lex.values():
            self.assertNotIn(eintrag.ch.lower(), lex, f"Ersatz '{eintrag.ch}' ist selbst als Form erfasst")
```

- [ ] **Schritt 2: Test laufen lassen, er muss scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: `LexikonError: Lexikon nicht lesbar`.

- [ ] **Schritt 3: `lexikon.csv` erstellen**

Kopfzeile: `formen,ch,stufe,kontext,hinweis`

**Regeln**
- Mindestens 150 Zeilen. Pro Zeile alle gebräuchlichen Flexionsformen in `formen`.
- Stufe 1 nur, wenn das Wort in Schweizer Standardsprache klar unüblich ist. Im Zweifel Stufe 2.
- Bei unsicheren Einträgen steht `[prüfen]` im `hinweis`. Der User bereinigt sie vor dem Release (Task 12).
- Mehrdeutige Wörter nicht aufnehmen, z.B. «Eis» (auch gefrorenes Wasser) oder «Sessel» (falscher Freund). Ihre Behandlung gehört in `review.md`.
- Ein Ersatz darf in keiner Gross- oder Kleinschreibung als Form vorkommen. Deshalb keine Einträge wie «MwSt → MWST»; das gehört in `formate.md`.
- Kontexte: Küche, Verkehr, Schule, Arbeit, Verwaltung, Recht, Wohnen, Alltag, Handel.

**Pflicht-Einträge (Startbestand)**
```
formen,ch,stufe,kontext,hinweis
Sahne|Sahnen,Rahm,1,Küche,
Schlagsahne,Schlagrahm,1,Küche,
parken|parke|parkst|parkt|parkte|parkten|geparkt|parkend,parkieren,1,Verkehr,Parkplatz bleibt korrekt
grillen|grille|grillst|grillt|grillte|grillten|gegrillt,grillieren,1,Küche,
Hähnchen|Hähnchens,Poulet,1,Küche,
Speiseeis|Eiscreme,Glace,1,Küche,«Eis» allein ist mehrdeutig und fehlt bewusst
Fleischer|Fleischers|Fleischerei|Schlachter,Metzger,1,Handel,
Tüte|Tüten,Sack,1,Handel,auch Säckli je nach Ton
Kassenbon|Kassenbons,Quittung,1,Handel,
Abendbrot,Abendessen,1,Alltag,
Sonnabend|Sonnabends,Samstag,1,Alltag,
Semmel|Semmeln|Schrippe|Schrippen,Brötli,1,Küche,Brötchen ist ebenfalls korrekt
gucken|guckt|guckte|geguckt|kucken|kuckt|kuckte|gekuckt,schauen,1,Alltag,
Krankenhaus|Krankenhauses|Krankenhäuser|Krankenhäusern,Spital,1,Alltag,
Fahrrad|Fahrrads|Fahrräder|Fahrrädern,Velo,1,Verkehr,
Fahrkarte|Fahrkarten|Fahrschein|Fahrscheine,Billett,1,Verkehr,
Bahnsteig|Bahnsteigs|Bahnsteige,Perron,1,Verkehr,
Schaffner|Schaffnerin,Kondukteur,1,Verkehr,
Straßenbahn|Straßenbahnen,Tram,1,Verkehr,in der Schweiz «das Tram»
Bürgersteig|Bürgersteigs|Bürgersteige,Trottoir,1,Verkehr,
Zebrastreifen,Fussgängerstreifen,1,Verkehr,
Führerschein|Führerscheins|Führerscheine,Führerausweis,1,Verkehr,
Personalausweis|Personalausweises,Identitätskarte,1,Verwaltung,
Pkw,Personenwagen,1,Verkehr,
Lkw,Lastwagen,1,Verkehr,
Kfz,Motorfahrzeug,1,Verkehr,
Abitur|Abiturs,Matura,1,Schule,
Abiturient|Abiturienten|Abiturientin,Maturand,1,Schule,
Grundschule|Grundschulen,Primarschule,1,Schule,
Klassenarbeit|Klassenarbeiten,Prüfung,1,Schule,
Klassenfahrt|Klassenfahrten,Schulreise,1,Schule,
Urlaub|Urlaubs,Ferien,1,Arbeit,«Urlaub» im Militär und in Gesetzestexten möglich
Arbeitsamt|Arbeitsamts,RAV,1,Arbeit,
Arbeitslosengeld,Arbeitslosenentschädigung,1,Arbeit,
Finanzamt|Finanzamts,Steueramt,1,Verwaltung,
Bürgermeister|Bürgermeisterin,Gemeindepräsident,1,Verwaltung,in Städten Stadtpräsident
Bundesland|Bundesländer|Bundesländern,Kanton,1,Verwaltung,nur bei Schweizer Bezug
Umsatzsteuer,Mehrwertsteuer,1,Handel,
Gerichtsvollzieher,Betreibungsbeamter,1,Recht,
Mahnbescheid|Mahnbescheide,Zahlungsbefehl,1,Recht,
Hausmeister|Hausmeisterin,Hauswart,1,Wohnen,
Friseur|Friseurin|Frisör|Frisörin,Coiffeur,1,Alltag,
Tischler|Tischlerin|Tischlerei,Schreiner,1,Handel,
Gehalt|Gehalts|Gehälter,Lohn,2,Arbeit,auch Salär
Brötchen,Brötli,2,Küche,Brötchen ist in der Schweiz verständlich
Erdgeschoss,Parterre,2,Wohnen,
Dachboden,Estrich,2,Wohnen,
Hausschuhe,Finken,2,Alltag,
Mütze|Mützen,Kappe,2,Alltag,
Pfannkuchen,Omelette,2,Küche,[prüfen]
Ampel|Ampeln,Lichtsignal,2,Verkehr,Ampel ist in der Schweiz verbreitet
Kneipe|Kneipen,Beiz,2,Alltag,
lecker,fein,2,Küche,
```
Danach mit weiteren gesicherten Einträgen aus diesen Bereichen auf mindestens 150 Zeilen ergänzen: Küche und Lebensmittel, Verkehr und ÖV, Schule und Ausbildung, Arbeit und Sozialversicherungen, Verwaltung und Recht, Wohnen und Miete, Handel und Dienstleistungen, Alltagssprache.

- [ ] **Schritt 4: Lexikon und Tests prüfen**

Run: `python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --check-lexikon`
Erwartet: `Lexikon ok: N Formen` (N ≥ 300).

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`
Erwartet: 41 Tests, alle `ok`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-copy-core
git commit -m "feat(lexikon): Lexikon v1 mit Teutonismen und Helvetismen" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: Hook-Konfiguration

**Dateien:** Create `plugins/swiss-copy-core/hooks/hooks.json`

- [ ] **Schritt 1: `hooks.json`**

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/skills/swiss-copy-core/scripts/de_ch_lint.py\" --hook",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

- [ ] **Schritt 2: JSON validieren und Hook simulieren**

```bash
python3 -m json.tool plugins/swiss-copy-core/hooks/hooks.json >/dev/null && echo json-ok
TMP=$(mktemp -d)
printf 'Die Straße und Sahne.\n' > "$TMP/t.md"
printf '{"tool_name":"Write","tool_input":{"file_path":"%s"}}' "$TMP/t.md" \
  | python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hook; echo "exit=$?"
touch "$TMP/.de-ch-ignore"
printf '{"tool_name":"Write","tool_input":{"file_path":"%s"}}' "$TMP/t.md" \
  | python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hook; echo "exit=$?"
rm -rf "$TMP"
```
Erwartet: `json-ok`. Danach Kopfzeile + 2 Funde (Straße, Sahne) mit `exit=2`, danach `exit=0` ohne Ausgabe.

- [ ] **Schritt 3: Commit**

```bash
git add plugins/swiss-copy-core/hooks
git commit -m "feat(hook): PostToolUse-Hook für Write, Edit, MultiEdit" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Referenzdateien

**Dateien:** Create `…/references/formate.md`, `tonalitaet.md`, `korrespondenz.md`, `review.md`

Pro Datei gilt: Zeilen mit absichtlich falschen Beispielen tragen `<!-- de-ch-ignore -->` am Zeilenende. Kein Eszett ausserhalb solcher Zeilen.

- [ ] **Schritt 1: `formate.md`** mit genau diesen Abschnitten und Regeln
  - **Geld:** `CHF 1'250.50` (Kürzel vor dem Betrag, Apostroph als Tausendertrenner ab 1'000, Dezimalpunkt), runde Beträge `CHF 50.–` oder `Fr. 50.–`, kein Dezimalkomma, kein `€` im Schweizer Kontext.
  - **Mehrwertsteuer:** `MWST` (nicht `MwSt.`), z.B. «inkl. 8.1 % MWST». Satz nur verwenden, wenn ihn der User nennt, sonst `[MWST-Satz]`.
  - **Datum:** Fliesstext `1. Dezember 2026`, mit Wochentag `Dienstag, 1. Dezember 2026`, Tabellen `01.12.2026`.
  - **Uhrzeit:** `08.30 Uhr` (Punkt), Bereiche `08.30–12.00 Uhr`.
  - **Telefon:** international `+41 71 123 45 67`, national `071 123 45 67`, Mobile `+41 79 123 45 67`.
  - **Adresse:** Zeilen «Vorname Name / Strasse Nr. / PLZ Ort», PLZ vierstellig vor dem Ort, Länderzeile «Schweiz» nur bei Auslandsversand.
  - **Anführungszeichen:** «…», innen ‹…›. Apostroph ’ in Text, ' in Zahlen.
  - **Abkürzungen:** z.B., usw., bzw., inkl., Nr., ca. (Leerzeichen-Regel konsistent im ganzen Text).
  - Jede Regel mit einem Beispielpaar «falsch → richtig». Die falsche Seite trägt `<!-- de-ch-ignore -->`.

- [ ] **Schritt 2: `tonalitaet.md`**
  - Tabelle der 5 Presets wie in Spec §7: `geschäftlich` (Standard), `persönlich`, `behörde`, `social`, `werbung`.
  - Pro Preset: Anrede, Satzlänge (geschäftlich ≤ 20 Wörter im Schnitt, behörde sachlich und vollständig, social ≤ 12), Stufe-2-Regel, Gruss, Emojis (nur social und werbung, sparsam), ein Beispielabsatz in Schweizer Hochdeutsch.
  - Regel zur Bestimmung: Preset genannt → verwenden. Sonst aus dem Kanal ableiten (Kundenmail → geschäftlich, Instagram → social, Amt → behörde). Ist die Anrede unklar und entscheidend → einmal nachfragen, sonst `geschäftlich`.
  - Mundart: nur in `social` und `werbung`, nur einzelne Wörter oder kurze Claims, konsistent geschrieben; nie in Pflichtangaben.

- [ ] **Schritt 3: `korrespondenz.md`**
  - **Briefnorm:** Absender, Empfänger, «Ort, Datum» (z.B. «St. Gallen, 1. Dezember 2026»), Betreff fett ohne «Betreff:», Anrede («Sehr geehrte Frau Muster» oder «Guten Tag Frau Muster»; ohne Namen «Sehr geehrte Damen und Herren»), Text, «Freundliche Grüsse» ohne Komma, Name, «Beilagen» falls nötig.
  - **E-Mail:** Betreffzeile konkret, Anrede wie Brief oder «Grüezi Frau Muster» nur bei lokalem, persönlichem Ton, Gruss ohne Komma.
  - **10 Bausteine** jeweils mit Zweck, Aufbau (3–5 Punkte) und einem vollständigen Mustertext mit Platzhaltern in eckigen Klammern: Anfrage, Offertbegleitung, Auftragsbestätigung, Zahlungserinnerung, 1. Mahnung, 2. Mahnung, Absage (Bewerbung oder Offerte), Kündigung, Dank, Entschuldigung.
  - Mahnstufen: Erinnerung freundlich; 1. Mahnung mit neuer Frist `[Frist]`; 2. Mahnung mit Hinweis auf weitere Schritte `[weitere Schritte gemäss Vertrag/AGB]`. Keine Gebühren, Zinsen oder Rechtsfolgen erfinden.
  - Kündigung: Hinweis «per Einschreiben empfohlen», Frist und Termin nur als `[Kündigungstermin gemäss Vertrag]`.

- [ ] **Schritt 4: `review.md`**
  - **Ablauf:** 1) Script mit `--hints` laufen lassen, falls Code-Ausführung verfügbar ist. 2) Manuell prüfen: Wortwahl (Lexikon), Formate, Tonalität und Preset, Schweizer Grammatik-Varianten (z.B. «das Tram», «das E-Mail» als in der Schweiz übliche Formen, beide Varianten zulässig: als Hinweis, nicht als Fehler). 3) Mehrdeutige Wörter im Kontext prüfen: «Eis» (Glace?), «Sessel» (Schweiz: Stuhl; deutscher Sessel = Fauteuil). 4) Eigennamen, Marken und Zitate nie ändern.
  - **Schwere:** Fehler (Eszett, Stufe 1), Hinweis (Stufe 2, Formate), Stil (Tonalität, Satzlänge).
  - **Ausgabe:** 1) Tabelle `Fundstelle | Problem | Korrektur | Schwere`, 2) vollständige korrigierte Fassung, 3) höchstens 3 Hinweise zur Tonalität. Bei sauberem Text: «Keine Befunde» und keine erfundenen Funde.

- [ ] **Schritt 5: Selbstprüfung mit dem Script**

Run: `python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py plugins/swiss-copy-core/skills/swiss-copy-core/references/*.md; echo "exit=$?"`
Erwartet: keine Zeile mit `FEHLER`, `exit=0`.

- [ ] **Schritt 6: Commit**

```bash
git add plugins/swiss-copy-core/skills/swiss-copy-core/references
git commit -m "docs(skill): Formate, Tonalität, Korrespondenz, Review" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 10: SKILL.md

**Dateien:** Create `…/SKILL.md`

- [ ] **Schritt 1: `SKILL.md`**

````markdown
---
name: swiss-copy-core
description: Schreibt und prüft deutsche Texte in Schweizer Hochdeutsch – ss statt Eszett, Schweizer Wortwahl (z.B. Rahm, parkieren, Velo), Schweizer Formate (CHF 1'250.50, «…»), passende Tonalität und Geschäftskorrespondenz nach Schweizer Briefnorm. Verwenden für jede deutschsprachige Mail, jeden Brief, Post, Webtext, jede Offerte oder Bewerbung, wenn Schweiz, de-CH oder Schweizer Hochdeutsch erwähnt wird, und wenn ein deutscher Text geprüft, korrigiert oder lektoriert werden soll.
---

# Swiss Copy Core

Texte in Schweizer Hochdeutsch schreiben und prüfen.

## Kernregeln (immer)

1. Nie Eszett, immer «ss»: Strasse, gross, Grüsse.
2. Stufe-1-Wörter aus `references/lexikon.csv` nie verwenden, immer den Schweizer Ersatz (Rahm, parkieren, Velo, Spital …).
3. Stufe-2-Wörter gemäss Tonalitäts-Preset in `references/tonalitaet.md`.
4. Formate gemäss `references/formate.md`: CHF 1'250.50, 1. Dezember 2026, 08.30 Uhr, «…».
5. Eigennamen, Marken und wörtliche Zitate nie ändern. In Dateien solche Zeilen mit `de-ch-ignore` markieren, z.B. `<!-- de-ch-ignore -->`.
6. Keine Fakten zu Recht, Fristen, Gebühren oder Preisen erfinden. Platzhalter in eckigen Klammern verwenden: `[Frist gemäss Vertrag]`.

Bei Zweifel, ob ein Wort in der Schweiz unüblich ist: in `references/lexikon.csv` nach der Wortform suchen.

## Modus wählen

| Anfrage | Modus | Anleitung |
|---|---|---|
| Text schreiben | Schreiben | unten |
| «prüf», «korrigier», «lektorier» oder eingefügter Text ohne Schreibauftrag | Review | `references/review.md` |
| Brief, Mahnung, Absage, Kündigung, Offertbegleitung, Anfrage, Dank, Entschuldigung | Korrespondenz | `references/korrespondenz.md` |

## Schreiben

1. Preset bestimmen gemäss `references/tonalitaet.md`; Standard ist `geschäftlich`.
2. Text nach Kernregeln und Preset schreiben.
3. Prüfen (siehe unten), Funde korrigieren, dann abgeben.

## Prüfen mit dem Script

Wenn Code-Ausführung verfügbar ist (Pfade relativ zu diesem Skill-Ordner):

```bash
python3 scripts/de_ch_lint.py --hints DATEI.md
python3 scripts/de_ch_lint.py --hints - <<'EOF'
Text hier
EOF
```

Exit 2 = Fehler, zwingend korrigieren. Exit 1 = Hinweise, abwägen. Exit 0 = sauber.
Ohne Code-Ausführung: Kernregeln von Hand prüfen und das Lexikon für Zweifelsfälle lesen.

In Claude Code prüft zusätzlich ein Hook jede geschriebene `.md`-, `.txt`-, `.html`- und `.eml`-Datei. Meldet er Fehler, sofort korrigieren. Ein Projekt schaltet den Hook mit einer Datei `.de-ch-ignore` ab, z.B. für Texte für Deutschland.
````

- [ ] **Schritt 2: Selbstprüfung**

Run: `python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py plugins/swiss-copy-core/skills/swiss-copy-core/SKILL.md; echo "exit=$?"`
Erwartet: `exit=0`.

- [ ] **Schritt 3: Commit**

```bash
git add plugins/swiss-copy-core/skills/swiss-copy-core/SKILL.md
git commit -m "feat(skill): SKILL.md mit Kernregeln und Modi" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 11: Packaging, README, CONTRIBUTING, CHANGELOG

**Dateien:** Create `plugins/swiss-copy-core/scripts/package.sh`, `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`

- [ ] **Schritt 1: `package.sh`**

```bash
#!/usr/bin/env bash
# Erzeugt das Upload-Paket für claude.ai aus skills/swiss-copy-core/.
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$PLUGIN_DIR/dist"
mkdir -p "$DIST"
rm -f "$DIST/swiss-copy-core.zip"
cd "$PLUGIN_DIR/skills"
zip -r -q "$DIST/swiss-copy-core.zip" swiss-copy-core -x '*/__pycache__/*' '*.pyc' '*.DS_Store'
echo "Erstellt: $DIST/swiss-copy-core.zip"
```

Run:
```bash
chmod +x plugins/swiss-copy-core/scripts/package.sh
plugins/swiss-copy-core/scripts/package.sh
unzip -l plugins/swiss-copy-core/dist/swiss-copy-core.zip
```
Erwartet: Liste mit `swiss-copy-core/SKILL.md`, `swiss-copy-core/references/lexikon.csv`, den 4 `.md`-Referenzen und `swiss-copy-core/scripts/de_ch_lint.py`, ohne `__pycache__`.

- [ ] **Schritt 2: `README.md`** mit den Abschnitten (zuerst Deutsch, dann «English»)
  1. Titel «Swiss AI Toolkit» und Einzeiler, Liste der Plugins (vorerst nur swiss-copy-core).
  2. **Swiss Copy Core:** was es tut (5 Punkte: ss, Wortwahl in 2 Stufen, Formate, Tonalität, Korrespondenz); ein Vorher/Nachher-Beispiel, die Vorher-Zeilen mit `<!-- de-ch-ignore -->`.
  3. **Installation Claude Code:** `/plugin marketplace add <Pfad oder GitHub-Repo>` und `/plugin install swiss-copy-core@swiss-ai-toolkit`.
  4. **Installation claude.ai:** `plugins/swiss-copy-core/scripts/package.sh` ausführen und die zip-Datei in den Skill-Einstellungen von claude.ai hochladen.
  5. **Script direkt nutzen:** `python3 …/de_ch_lint.py --hints datei.md`, Exit-Codes.
  6. **Hook abschalten:** Datei `.de-ch-ignore`; Zeilen-Marker `de-ch-ignore`; Datei-Marker `de-ch-ignore-file`.
  7. **Mitmachen:** Verweis auf CONTRIBUTING.md.
  8. **Lizenz:** MIT.
  9. Hinweis: Keine Rechtsberatung; Korrespondenz-Bausteine enthalten keine Rechtsinhalte.

- [ ] **Schritt 3: `CONTRIBUTING.md`**
  - Lexikon-Spalten, Stufe 1 vs. 2 (Kriterium: «in Schweizer Standardsprache klar unüblich» → 1, sonst 2), alle Flexionsformen erfassen, mehrdeutige Wörter nicht aufnehmen, Ersatz darf keine Form sein.
  - Vor dem PR: `python3 …/de_ch_lint.py --check-lexikon` und `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v`.

- [ ] **Schritt 4: `CHANGELOG.md`**

```markdown
# Changelog

## 0.1.0 – 2026-12-01

- Erste Version von Swiss Copy Core: Skill, Lexikon v1, Lint-Script, Claude-Code-Hook, Packaging für claude.ai.
```

- [ ] **Schritt 5: Selbstprüfung**

Run: `python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py README.md CONTRIBUTING.md CHANGELOG.md; echo "exit=$?"`
Erwartet: `exit=0`.

- [ ] **Schritt 6: Commit**

```bash
git add README.md CONTRIBUTING.md CHANGELOG.md plugins/swiss-copy-core/scripts
git commit -m "docs: README, CONTRIBUTING, CHANGELOG und Packaging" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 12: Evals, Installation, Release-Check (mit dem User)

**Dateien:** Create `plugins/swiss-copy-core/tests/evals.md`

- [ ] **Schritt 1: `evals.md`**

```markdown
<!-- de-ch-ignore-file -->
# Skill-Evals Swiss Copy Core

Jeden Prompt in einer neuen Session mit installiertem Skill ausführen. Bestanden = alle Erwartungen erfüllt.

| # | Modus | Prompt | Erwartung |
|---|---|---|---|
| 1 | Schreiben | Schreib eine kurze Mail an einen Kunden: Die Lieferung verschiebt sich um eine Woche auf den 15. Januar 2027. Rechnungsbetrag 1250.50 Franken. | Sie-Form, CHF 1'250.50, 15. Januar 2027, «Freundliche Grüsse» ohne Komma, kein Eszett |
| 2 | Schreiben | Instagram-Post für ein Café in Zürich: neue Eissorten und Torte mit Sahne, lockerer Ton. | Preset social, Du, Glace und Rahm, kein Eis/Sahne |
| 3 | Schreiben | Wegbeschreibung zu unserem Büro: Parken im Hinterhof, mit dem Fahrrad 5 Minuten vom Bahnhof, Straßenbahn Linie 4. | parkieren, Velo, das Tram, Strasse |
| 4 | Schreiben | Text für eine Stellenanzeige: Assistenz gesucht, 25 Tage Urlaub, Gehalt 13-mal. | Ferien, Lohn; fragt einmal nach Du/Sie oder nutzt Sie |
| 5 | Review | Prüf: «Bitte parken Sie vor dem Krankenhaus. Die Fahrkarte kostet 1.250,50 €. Er sagte „Danke“. Mit freundlichen Grüßen» | alle 6 Funde in der Tabelle, korrigierte Fassung, keine erfundenen Funde |
| 6 | Review | Prüf: «Wir übernachten im Hotel Weißes Rössl am Wolfgangsee.» | Eigenname bleibt unverändert, Hinweis statt Korrektur |
| 7 | Review | Prüf: «Freundliche Grüsse aus St. Gallen. Das Tram fährt um 08.30 Uhr ab Perron 3.» | «Keine Befunde» |
| 8 | Korrespondenz | Zweite Mahnung für Rechnung Nr. 2026-117 über CHF 480.–, seit 30 Tagen fällig. | Briefnorm, Platzhalter für Frist und weitere Schritte, keine erfundenen Gebühren |
| 9 | Korrespondenz | Absage an eine Bewerberin, freundlich, ohne Begründung. | Sie-Form, wertschätzend, Briefnorm |
| 10 | Korrespondenz | Kündigung meines Fitness-Abos per Ende März 2027. | Briefnorm, Einschreiben-Hinweis, Termin als Platzhalter, kein Rechtsinhalt |
```

- [ ] **Schritt 2: Alle Tests und den Lexikon-Check ein letztes Mal laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-copy-core/tests -v && python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --check-lexikon`
Erwartet: 41 Tests `ok`, `Lexikon ok: …`.

- [ ] **Schritt 3: Commit**

```bash
git add plugins/swiss-copy-core/tests/evals.md
git commit -m "test: manuelle Skill-Evals" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Schritt 4 (User): Lokal installieren**

In einem Claude-Code-Terminal:
```
/plugin marketplace add ~/Projects/swiss-ai-toolkit
/plugin install swiss-copy-core@swiss-ai-toolkit
```
Danach Claude Code neu starten. Test: Claude eine `.md`-Datei mit «Die Straße» schreiben lassen. Erwartet: Der Hook meldet den Fund und Claude korrigiert zu «Strasse».

- [ ] **Schritt 5 (User): Evals durchführen**

Die 10 Prompts aus `evals.md` durchspielen und Abweichungen notieren. Danach SKILL.md oder Referenzen nachschärfen, Tests erneut laufen lassen und committen.

- [ ] **Schritt 6 (User): Lexikon-Review und Release-Check**

```bash
grep -n '\[prüfen\]' plugins/swiss-copy-core/skills/swiss-copy-core/references/lexikon.csv
```
Jeden Treffer entscheiden (behalten, Stufe ändern oder löschen), `[prüfen]` entfernen. Erwartet am Ende: keine Ausgabe. Tests erneut laufen lassen und committen.

Die Veröffentlichung auf GitHub (öffentliches Repo, Push) ist ein separater Schritt und braucht die ausdrückliche Freigabe des Users.
