# Swiss QR-Bill – Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Ziel:** Zweites Plugin `swiss-qr-bill`: Skill plus Script `qr_bill.py`, das Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4 erstellt, prüft und liest (Spec: `docs/specs/2026-12-01-swiss-qr-bill-design.md`).

**Architektur:** Ein Script aus fünf Bausteinen, die nacheinander entstehen: Prüfziffern (IBAN, QRR, SCOR) → Rechnungs-JSON laden und Feldregeln → Datensatz bauen → Datensatz lesen → Kommandozeile mit optionalem SVG über einen kleinen Adapter zu `qrbill`. Alle Prüfungen macht das Script selbst; `qrbill` zeichnet nur das SVG aus bereits geprüften Daten. Der Skill (`SKILL.md` plus zwei Referenzen) steuert den Dialog und ruft das Script auf.

**Tech-Stack:** Python ≥ 3.9 (nur Standardbibliothek, `unittest`, `unittest.mock`), optional `qrbill` (MIT, Python ≥ 3.10) für das SVG, Claude-Code-Plugin-Format (`marketplace.json`, `plugin.json`), Bash für das Packaging.

**Konventionen**
- Repo-Wurzel: `~/Projects/swiss-ai-toolkit`, Branch `feat/swiss-qr-bill` (alle Pfade relativ zur Wurzel, alle Befehle dort ausführen).
- Testbefehl: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
- Jede Commit-Message endet mit einem zweiten `-m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"`. Git-Konfiguration nicht ändern, nicht pushen.
- System-Python ist 3.9.6, `qrbill` ist nicht installiert und wird nicht installiert. Der SVG-Pfad wird mit einem Ersatzmodul getestet; ein Test läuft nur, wenn `qrbill` importierbar ist (sonst `skipped=1`).
- `qr_bill.py` und `test_qr_bill.py` wachsen Task für Task: Die Tasks 3 bis 6 hängen ihre Bausteine **an das Dateiende** an, mit zwei Leerzeilen Abstand. Alle Imports stehen ab Task 2 im Kopf des Scripts bzw. der Testdatei.
- Bezeichner deutsch wie bei Swiss Copy Core (`Fund`, `FEHLER`, `HINWEIS`, `exit_code`, `main(argv, stdin, out, err)`).
- Alle Markdown-Dateien ausserhalb `docs/` müssen `python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hints DATEI` mit Exit 0 bestehen.
- Schweizer Schreibweise in allen Texten, nie Eszett.

**Präzisierungen zur Spec** (bewusst entschieden; die für Nutzer sichtbaren stehen auch im CHANGELOG)
- `referenz.wert`: Leerzeichen der Druckform werden beim Einlesen der JSON entfernt (`21 00000 …` → 27 Ziffern). Gross-/Kleinschreibung bleibt; `rf18…` ist ein Fehler.
- Texte aus der JSON werden NFC-normalisiert und am Rand von Leerraum befreit. `lesen` prüft die Zeichen des Datensatzes unverändert; Längen zählen in beiden Fällen nach NFC.
- `sprache` ausserhalb von `de`, `fr`, `it`, `en` ist ein Fehler (sonst würde `qrbill` später scheitern).
- PLZ-Länderpräfix: gemeldet nur für `CH`, `LI`, `FL`, `D`, `DE`, `A`, `AT`, `F`, `FR`, `I`, `IT` vor einem Bindestrich. Ein allgemeines Muster würde offizielle lettische PLZ (`LV-1050`) als Fehler melden.
- QR-IBAN mit EUR und QRR mit EUR ergeben **einen** Fund auf `waehrung` (keine Doppelmeldung).
- Erzeugung einer Referenz aus `basis` scheitert: Fehler auf `referenz.basis`; zusätzlich meldet die Feldprüfung die fehlende Referenz auf `referenz.wert`.
- `erstellen` erzeugt das SVG zuerst im Speicher. Lehnt `qrbill` ab (`ValueError`), wird gar nichts geschrieben, auch keine `.txt` (Exit 2). Bestehende Dateien werden vor dem Schreiben geprüft; ohne `--ueberschreiben` Exit 3, nichts geschrieben.
- `erstellen` verlangt eine Eingabe mit Endung `.json`, damit die `.txt` nie die Eingabe ersetzt. `pruefen` und `lesen` akzeptieren `-` für stdin.
- «`qrbill` fehlt oder Python < 3.10» wird über den Import erkannt (`ImportError`). Eine ältere `qrbill`-Version unter Python 3.9 darf das SVG zeichnen; sie erhält ohnehin nur geprüfte, strukturierte Daten.
- Der SVG-Hinweis ist eine Ausgabezeile, kein Fund: Er ändert den Exit-Code nicht.
- `lesen --json`: JSON auf stdout, Funde auf stderr, damit stdout parsebar bleibt.
- `referenz` mit unbrauchbarer Eingabe (keine Ziffer, zu lang) ergibt eine Fundzeile und Exit 2; die übrigen Eingaben werden trotzdem erzeugt.
- Strukturfehler beim Lesen (Kopf, Zeilenzahl, Zeilenumbrüche, Adresstyp K, endgültiger Zahlungsempfänger gefüllt) melden `zeile N` oder `datensatz` und liefern keine Rechnung.

## Dateistruktur

| Datei | Verantwortung |
|---|---|
| `.claude-plugin/marketplace.json` | zweiter Plugin-Eintrag, Metadaten-Version 0.2.0 |
| `README.md`, `CHANGELOG.md` | Abschnitt Swiss QR-Bill (DE + EN), Eintrag 0.2.0 |
| `plugins/swiss-qr-bill/.claude-plugin/plugin.json` | Plugin-Metadaten, Version 0.1.0 |
| `plugins/swiss-qr-bill/README.md` | Installation, «Was ausgeführt wird», Grenzen |
| `plugins/swiss-qr-bill/scripts/package.sh` | Tests, dann zip für claude.ai |
| `plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md` | Regeln, Modi, Aufrufe, Exit-Codes |
| `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/regeln.md` | Feldregeln IG 2.4 kurz, Prüfziffern von Hand, Fehlerkatalog |
| `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/json-format.md` | Rechnungs-JSON, vier Beispiele, `glaeubiger.json` |
| `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` | Prüfziffern, JSON, Regeln, Datensatz bauen und lesen, SVG-Adapter, CLI |
| `plugins/swiss-qr-bill/tests/test_qr_bill.py` | Unit-Tests (147, davon 1 nur mit `qrbill`) |
| `plugins/swiss-qr-bill/tests/evals.md` | 8 manuelle Skill-Evals |

## Schnittstellen (Namen und Signaturen für alle Tasks)

| Task | Name | Signatur / Zweck |
|---|---|---|
| 2 | `normalisiere_iban` | `(text: str) -> str` ohne Leerraum, gross |
| 2 | `iban_pruefsumme_ok` | `(iban: str) -> bool` ISO 13616 Modulo 97 |
| 2 | `ist_qr_iban` | `(iban: str) -> bool` IID 30000–31999 |
| 2 | `qrr_pruefziffer`, `qrr_gueltig`, `qrr_erzeugen` | `(ziffern) -> str`, `(ref) -> bool`, `(nummer) -> str` (wirft `ValueError`) |
| 2 | `scor_gueltig`, `scor_erzeugen` | `(ref) -> bool`, `(text) -> str` (wirft `ValueError`) |
| 2 | `vierergruppen`, `druckform_qrr`, `druckform_referenz` | Druckformen |
| 3 | `Fund`, `Adresse`, `Rechnung`, `EingabeFehler` | Datenklassen und Exit-3-Ausnahme |
| 3 | `lade_json` | `(text) -> dict`, wirft `EingabeFehler` |
| 3 | `aus_json` | `(daten: dict) -> Tuple[Rechnung, List[Fund]]` |
| 3 | `pruefe_felder` | `(r: Rechnung) -> List[Fund]` alle Regeln ausser 997 Bytes |
| 3 | `exit_code` | `(funde) -> int` 0/1/2 |
| 4 | `datensatz` | `(r) -> str` LF, kein Umbruch am Ende |
| 4 | `pruefe_laenge`, `pruefe` | `(text) -> List[Fund]`, `(r) -> List[Fund]` = Felder + Länge |
| 5 | `lies_datensatz` | `(text) -> Tuple[Optional[Rechnung], List[Fund]]` |
| 5 | `als_json`, `als_tabelle` | `(r) -> dict`, `(r) -> List[str]` |
| 6 | `qrbill_argumente`, `erzeuge_svg`, `SvgNichtVerfuegbar` | Adapter zu `qrbill.QRBill` |
| 6 | `main` | `(argv=None, stdin=None, out=None, err=None) -> int` |

## Geprüfte Testvektoren

Alle mit python3 nachgerechnet (Modulo 10 rekursiv mit Tabelle 0, 9, 4, 6, 8, 2, 7, 1, 3, 5; Modulo 97 nach ISO 7064):

| Eingabe | Ergebnis |
|---|---|
| QRR-Prüfziffer `21000000000313947143000901` | `7` (IG24 Anhang B) |
| QRR-Prüfziffer `00000820779122585742128669` | `4` (IG24 Beispiel 1) |
| `qrr_erzeugen("R-2026-0042")` | `000000000000000000202600427`, Druckform `00 00000 00000 00000 02026 00427` |
| `qrr_erzeugen("42")` | `000000000000000000000000420` |
| `scor_erzeugen("539007547034")` | `RF18539007547034` (Modulo 97 = 1) |
| `scor_erzeugen("R-2026-0042")` | `RF15R20260042` |
| IBAN `CH6431961000004421557`, `CH4431999123000889012` | gültig, QR-IBAN (IID 31961, 31999) |
| IBAN `CH5204835012345671000`, `CH5800791123000889012` | gültig, normale IBAN |
| SCOR aus IG24 Beispiel 4 `RF720191230100405JSH0438` | Rest 49, ungültig; wird nicht als Testfall verwendet |

---

### Task 1: Plugin-Gerüst und Marketplace-Eintrag

**Dateien:**
- Create: `plugins/swiss-qr-bill/.claude-plugin/plugin.json`
- Modify: `.claude-plugin/marketplace.json` (zweiter Eintrag in `plugins`)

- [ ] **Schritt 1: Branch prüfen**

```bash
git branch --show-current
```
Erwartet: `feat/swiss-qr-bill`.

- [ ] **Schritt 2: `plugins/swiss-qr-bill/.claude-plugin/plugin.json` anlegen**

```json
{
  "name": "swiss-qr-bill",
  "version": "0.1.0",
  "description": "Schweizer QR-Rechnungen erstellen, prüfen und lesen: QR-IBAN, QR-Referenz, Creditor-Referenz und Swiss-QR-Code-Datensatz nach SIX IG QR-bill 2.4",
  "author": {
    "name": "Danijel Sljivo"
  },
  "license": "MIT",
  "keywords": [
    "schweiz",
    "switzerland",
    "qr-rechnung",
    "qr-bill",
    "qr-iban",
    "einzahlungsschein",
    "iso-11649",
    "swiss-payments"
  ],
  "homepage": "https://github.com/DanijelSljivo/swiss-ai-toolkit",
  "repository": "https://github.com/DanijelSljivo/swiss-ai-toolkit"
}
```

- [ ] **Schritt 3: `.claude-plugin/marketplace.json` ergänzen**

Nach dem Eintrag `swiss-copy-core` den Eintrag `swiss-qr-bill` anfügen. Die Metadaten-Version bleibt in diesem Task 0.1.0 (Anhebung auf 0.2.0 in Task 8). Ganze Datei danach:

```json
{
  "name": "swiss-ai-toolkit",
  "owner": {
    "name": "Danijel Sljivo"
  },
  "metadata": {
    "description": "Claude-Plugins für Schweizer Texte und Abläufe",
    "version": "0.1.0"
  },
  "plugins": [
    {
      "name": "swiss-copy-core",
      "source": "./plugins/swiss-copy-core",
      "description": "Schweizer Hochdeutsch schreiben und prüfen: ss, Schweizer Wortwahl, Formate, Tonalität, Korrespondenz",
      "version": "0.1.0"
    },
    {
      "name": "swiss-qr-bill",
      "source": "./plugins/swiss-qr-bill",
      "description": "Schweizer QR-Rechnungen erstellen, prüfen und lesen: QR-IBAN, QR-Referenz, Creditor-Referenz und Swiss-QR-Code-Datensatz nach SIX IG QR-bill 2.4",
      "version": "0.1.0"
    }
  ]
}
```

- [ ] **Schritt 4: Validieren**

```bash
claude plugin validate .
claude plugin validate plugins/swiss-qr-bill
```
Erwartet: beide Male `✔ Validation passed`.

- [ ] **Schritt 5: Commit**

```bash
git add .claude-plugin/marketplace.json plugins/swiss-qr-bill/.claude-plugin/plugin.json
git commit -m "feat(qr-bill): Plugin-Gerüst und Marketplace-Eintrag" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Prüfziffern, IBAN und Referenzen erzeugen

**Dateien:**
- Create: `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py`
- Create: `plugins/swiss-qr-bill/tests/test_qr_bill.py`

- [ ] **Schritt 1: Testdatei mit Kopf und Prüfziffer-Tests anlegen**

`plugins/swiss-qr-bill/tests/test_qr_bill.py` (die Imports `io`, `json`, `os`, `subprocess`, `tempfile`, `types`, `mock` brauchen erst spätere Tasks, stehen aber schon jetzt im Kopf):

```python
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[1]
SKILL = PLUGIN / "skills" / "swiss-qr-bill"
SCRIPT = SKILL / "scripts" / "qr_bill.py"

_spec = importlib.util.spec_from_file_location("qr_bill", SCRIPT)
qr = importlib.util.module_from_spec(_spec)
sys.modules["qr_bill"] = qr
_spec.loader.exec_module(qr)

QR_IBAN = "CH4431999123000889012"
QR_IBAN_2 = "CH6431961000004421557"
IBAN = "CH5204835012345671000"
IBAN_2 = "CH5800791123000889012"


class IbanTests(unittest.TestCase):
    def test_normalisiert_leerzeichen_und_kleinbuchstaben(self):
        self.assertEqual(qr.normalisiere_iban(" ch44 3199 9123 0008 8901 2 "), QR_IBAN)

    def test_gueltige_ibans(self):
        for iban in (QR_IBAN, QR_IBAN_2, IBAN, IBAN_2):
            with self.subTest(iban=iban):
                self.assertTrue(qr.iban_pruefsumme_ok(iban))

    def test_falsche_pruefsumme(self):
        self.assertFalse(qr.iban_pruefsumme_ok("CH4431999123000889013"))

    def test_unerlaubte_zeichen(self):
        self.assertFalse(qr.iban_pruefsumme_ok("CH44-3199912300088901"))

    def test_qr_iban_erkennung(self):
        self.assertTrue(qr.ist_qr_iban(QR_IBAN))
        self.assertTrue(qr.ist_qr_iban(QR_IBAN_2))
        self.assertFalse(qr.ist_qr_iban(IBAN))
        self.assertFalse(qr.ist_qr_iban(IBAN_2))

    def test_qr_iban_grenzen(self):
        for iid, erwartet in (("29999", False), ("30000", True), ("31999", True), ("32000", False)):
            with self.subTest(iid=iid):
                self.assertEqual(qr.ist_qr_iban("CH00" + iid + "0" * 12), erwartet)


class QrrTests(unittest.TestCase):
    def test_pruefziffer_ig_anhang_b(self):
        self.assertEqual(qr.qrr_pruefziffer("21000000000313947143000901"), "7")

    def test_pruefziffer_ig_beispiel_1(self):
        self.assertEqual(qr.qrr_pruefziffer("00000820779122585742128669"), "4")

    def test_gueltig(self):
        self.assertTrue(qr.qrr_gueltig("210000000003139471430009017"))
        self.assertTrue(qr.qrr_gueltig("000008207791225857421286694"))

    def test_falsche_pruefziffer(self):
        self.assertFalse(qr.qrr_gueltig("210000000003139471430009018"))

    def test_falsche_laenge(self):
        self.assertFalse(qr.qrr_gueltig("21000000000313947143000901"))

    def test_nur_nullen(self):
        self.assertFalse(qr.qrr_gueltig("0" * 27))

    def test_erzeugen_aus_rechnungsnummer(self):
        self.assertEqual(qr.qrr_erzeugen("R-2026-0042"), "000000000000000000202600427")

    def test_erzeugen_ig_beispiel(self):
        self.assertEqual(qr.qrr_erzeugen("21 00000 00003 13947 14300 0901"), "210000000003139471430009017")

    def test_erzeugen_ohne_ziffer(self):
        with self.assertRaisesRegex(ValueError, "keine Ziffer"):
            qr.qrr_erzeugen("ABC")

    def test_erzeugen_zu_viele_ziffern(self):
        with self.assertRaisesRegex(ValueError, "27 Ziffern, höchstens 26"):
            qr.qrr_erzeugen("1" * 27)

    def test_erzeugen_nur_nullen(self):
        with self.assertRaisesRegex(ValueError, "nur Nullen"):
            qr.qrr_erzeugen("R-0000")

    def test_druckform(self):
        self.assertEqual(qr.druckform_qrr("210000000003139471430009017"), "21 00000 00003 13947 14300 09017")


class ScorTests(unittest.TestCase):
    def test_gueltig(self):
        self.assertTrue(qr.scor_gueltig("RF18539007547034"))

    def test_falsche_pruefziffern(self):
        self.assertFalse(qr.scor_gueltig("RF19539007547034"))

    def test_kleinbuchstaben_und_leerzeichen_ungueltig(self):
        self.assertFalse(qr.scor_gueltig("rf18539007547034"))
        self.assertFalse(qr.scor_gueltig("RF18 5390 0754 7034"))

    def test_laenge(self):
        self.assertFalse(qr.scor_gueltig("RF18"))
        self.assertFalse(qr.scor_gueltig("RF00" + "A" * 22))

    def test_erzeugen(self):
        self.assertEqual(qr.scor_erzeugen("539007547034"), "RF18539007547034")

    def test_erzeugen_aus_rechnungsnummer(self):
        ref = qr.scor_erzeugen("r-2026-0042")
        self.assertEqual(ref, "RF15R20260042")
        self.assertTrue(qr.scor_gueltig(ref))

    def test_erzeugen_leer(self):
        with self.assertRaisesRegex(ValueError, "keinen Buchstaben"):
            qr.scor_erzeugen("--")

    def test_erzeugen_zu_lang(self):
        with self.assertRaisesRegex(ValueError, "22 Zeichen, höchstens 21"):
            qr.scor_erzeugen("A" * 22)

    def test_druckform(self):
        self.assertEqual(qr.druckform_referenz("SCOR", "RF18539007547034"), "RF18 5390 0754 7034")
        self.assertEqual(qr.druckform_referenz("NON", ""), "")
```

- [ ] **Schritt 2: Tests laufen lassen, sie müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `FileNotFoundError: … qr_bill.py`, `FAILED (errors=1)`.

- [ ] **Schritt 3: Script mit Kopf und Prüfziffern anlegen**

`plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` (alle Imports des fertigen Scripts stehen bereits hier):

```python
#!/usr/bin/env python3
"""qr_bill – erstellt und prüft Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4.

Nur Standardbibliothek, Python >= 3.9. Das SVG zeichnet optional die Bibliothek qrbill.
Exit-Codes: 0 = gültig, 1 = nur Hinweise, 2 = mindestens ein Fehler, 3 = Aufruf-, JSON- oder Dateifehler.
"""
import argparse
import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

FEHLER = "FEHLER"
HINWEIS = "HINWEIS"

QRR_TABELLE = (0, 9, 4, 6, 8, 2, 7, 1, 3, 5)  # IG24 Anhang B, Modulo 10 rekursiv
IBAN_RE = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{1,30}$")
SCOR_RE = re.compile(r"^RF[0-9]{2}[A-Z0-9]{1,21}$")
QRR_RE = re.compile(r"^[0-9]{27}$")


def _mod97(text: str) -> int:
    """Rest modulo 97 nach ISO 7064; Buchstaben A=10 … Z=35. Erwartet nur A–Z und 0–9."""
    return int("".join(str(int(c, 36)) for c in text)) % 97


def normalisiere_iban(text: str) -> str:
    """Entfernt Leerraum und schreibt gross: 'ch44 3199 …' → 'CH443199…'."""
    return re.sub(r"\s+", "", text).upper()


def iban_pruefsumme_ok(iban: str) -> bool:
    """ISO 13616: erste vier Zeichen ans Ende, Modulo 97 muss 1 ergeben."""
    return bool(IBAN_RE.match(iban)) and _mod97(iban[4:] + iban[:4]) == 1


def ist_qr_iban(iban: str) -> bool:
    """QR-IBAN: IID (Stellen 5–9) im Bereich 30000–31999 (IG24 §2.8)."""
    iid = iban[4:9]
    return len(iban) == 21 and bool(re.fullmatch(r"[0-9]{5}", iid)) and 30000 <= int(iid) <= 31999


def qrr_pruefziffer(ziffern: str) -> str:
    """Prüfziffer Modulo 10 rekursiv über die 26 Ziffern (IG24 Anhang B)."""
    uebertrag = 0
    for ziffer in ziffern:
        uebertrag = QRR_TABELLE[(uebertrag + int(ziffer)) % 10]
    return str((10 - uebertrag) % 10)


def qrr_gueltig(ref: str) -> bool:
    """27 Ziffern, nicht nur Nullen, letzte Ziffer = Prüfziffer."""
    return bool(QRR_RE.match(ref)) and ref != "0" * 27 and qrr_pruefziffer(ref[:26]) == ref[26]


def scor_gueltig(ref: str) -> bool:
    """ISO 11649: RF + 2 Prüfziffern + 1–21 Zeichen A–Z/0–9, Modulo 97 = 1."""
    return bool(SCOR_RE.match(ref)) and _mod97(ref[4:] + ref[:4]) == 1


def qrr_erzeugen(nummer: str) -> str:
    """Alle Ziffern aus `nummer`, links mit Nullen auf 26 Stellen, plus Prüfziffer."""
    ziffern = re.sub(r"[^0-9]", "", nummer)
    if not ziffern:
        raise ValueError("enthält keine Ziffer")
    if len(ziffern) > 26:
        raise ValueError(f"{len(ziffern)} Ziffern, höchstens 26 erlaubt")
    basis = ziffern.zfill(26)
    if basis == "0" * 26:
        raise ValueError("nur Nullen sind nicht erlaubt")
    return basis + qrr_pruefziffer(basis)


def scor_erzeugen(text: str) -> str:
    """Alle Buchstaben und Ziffern aus `text`, gross, max. 21 Zeichen, mit RF + Prüfziffern davor."""
    kern = re.sub(r"[^A-Za-z0-9]", "", text).upper()
    if not kern:
        raise ValueError("enthält keinen Buchstaben und keine Ziffer")
    if len(kern) > 21:
        raise ValueError(f"{len(kern)} Zeichen, höchstens 21 erlaubt")
    return f"RF{98 - _mod97(kern + 'RF00'):02d}{kern}"


def vierergruppen(text: str) -> str:
    """Druckform für IBAN und SCOR: Gruppen zu 4 Zeichen."""
    return " ".join(text[i:i + 4] for i in range(0, len(text), 4))


def druckform_qrr(ref: str) -> str:
    """Druckform QRR: 2 Ziffern, dann Gruppen zu 5 (IG24 §2.12.1)."""
    return " ".join([ref[:2]] + [ref[i:i + 5] for i in range(2, len(ref), 5)])


def druckform_referenz(typ: str, ref: str) -> str:
    if typ == "QRR" and QRR_RE.match(ref):
        return druckform_qrr(ref)
    if typ == "SCOR":
        return vierergruppen(ref)
    return ref
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `Ran 27 tests`, `OK`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py plugins/swiss-qr-bill/tests/test_qr_bill.py
git commit -m "feat(qr-bill): Prüfziffern für IBAN, QRR und SCOR" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: Rechnungs-JSON laden und Feldregeln

**Dateien:**
- Modify: `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` (am Dateiende anfügen)
- Modify: `plugins/swiss-qr-bill/tests/test_qr_bill.py` (am Dateiende anfügen)

Datenmodell (`Fund`, `Adresse`, `Rechnung`), Laden und Normalisieren der JSON (unbekannte Felder = Hinweis, falsche Typen = Fehler, `"wert": "auto"`), alle Regeln aus Spec §5 ausser der Gesamtlänge, Exit-Codes. Die Länderliste umfasst die 249 offiziellen Alpha-2-Codes nach ISO 3166-1 (ohne `XK`).

- [ ] **Schritt 1: Tests an `plugins/swiss-qr-bill/tests/test_qr_bill.py` anfügen**

```python
def beispiel(**aenderungen):
    """Gültige Rechnungs-JSON: QR-IBAN, QRR (auto), CHF. Schlüsselwörter ersetzen Felder der obersten Ebene."""
    daten = {
        "glaeubiger": {"iban": "CH44 3199 9123 0008 8901 2", "name": "Muster GmbH", "strasse": "Seestrasse",
                       "hausnummer": "12", "plz": "8000", "ort": "Zürich", "land": "CH"},
        "betrag": "1250.50",
        "waehrung": "CHF",
        "schuldner": {"name": "Anna Beispiel", "strasse": "Dorfweg", "hausnummer": "3",
                      "plz": "9000", "ort": "St. Gallen", "land": "CH"},
        "referenz": {"typ": "QRR", "wert": "auto", "basis": "R-2026-0042"},
        "mitteilung": "Rechnung R-2026-0042",
        "rechnungsinfo": "",
        "alternativverfahren": [],
        "sprache": "de",
    }
    daten.update(aenderungen)
    return daten


def scor_beispiel(**aenderungen):
    """Gültige Rechnungs-JSON: normale IBAN, SCOR, CHF."""
    daten = beispiel(referenz={"typ": "SCOR", "wert": "RF18539007547034"})
    daten["glaeubiger"] = dict(daten["glaeubiger"], iban=IBAN)
    daten.update(aenderungen)
    return daten


def mit_glaeubiger(daten, **felder):
    daten["glaeubiger"] = dict(daten["glaeubiger"], **felder)
    return daten


def alle_funde(daten):
    r, funde = qr.aus_json(daten)
    return funde + qr.pruefe_felder(r)


class FundTestCase(unittest.TestCase):
    def assertFund(self, funde, feld, schwere, text=""):
        treffer = [f for f in funde if f.feld == feld and f.schwere == schwere and text in f.meldung + f.korrektur]
        self.assertTrue(treffer, f"kein {schwere} für {feld} mit «{text}» in {funde}")

    def assertKeineFunde(self, funde):
        self.assertEqual(funde, [])


class LadenTests(FundTestCase):
    def test_kein_json(self):
        with self.assertRaisesRegex(qr.EingabeFehler, "kein gültiges JSON"):
            qr.lade_json("{nicht json")

    def test_json_liste(self):
        with self.assertRaisesRegex(qr.EingabeFehler, "Objekt"):
            qr.lade_json("[]")

    def test_normalisiert_iban_und_erzeugt_qrr(self):
        r, funde = qr.aus_json(beispiel())
        self.assertKeineFunde(funde)
        self.assertEqual(r.iban, QR_IBAN)
        self.assertEqual(r.referenz, "000000000000000000202600427")
        self.assertEqual(r.schuldner.ort, "St. Gallen")

    def test_erzeugt_scor(self):
        r, _ = qr.aus_json(scor_beispiel(referenz={"typ": "SCOR", "wert": "auto", "basis": "R-2026-0042"}))
        self.assertEqual(r.referenz, "RF15R20260042")

    def test_referenz_in_druckform_wird_zusammengezogen(self):
        r, _ = qr.aus_json(beispiel(referenz={"typ": "QRR", "wert": "21 00000 00003 13947 14300 09017"}))
        self.assertEqual(r.referenz, "210000000003139471430009017")

    def test_nfc_und_leerraum(self):
        r, _ = qr.aus_json(mit_glaeubiger(beispiel(), name="  Müller AG "))
        self.assertEqual(r.glaeubiger.name, "Müller AG")

    def test_unbekannte_felder_sind_hinweise(self):
        daten = mit_glaeubiger(beispiel(farbe="blau"), telefon="071 000 00 00")
        _, funde = qr.aus_json(daten)
        self.assertFund(funde, "farbe", qr.HINWEIS, "unbekanntes Feld")
        self.assertFund(funde, "glaeubiger.telefon", qr.HINWEIS)

    def test_betrag_als_zahl_ist_fehler(self):
        _, funde = qr.aus_json(beispiel(betrag=1250.5))
        self.assertFund(funde, "betrag", qr.FEHLER, "muss Text sein")

    def test_schuldner_fehlt_oder_leer(self):
        daten = beispiel()
        del daten["schuldner"]
        self.assertIsNone(qr.aus_json(daten)[0].schuldner)
        self.assertIsNone(qr.aus_json(beispiel(schuldner={}))[0].schuldner)

    def test_glaeubiger_fehlt(self):
        daten = beispiel()
        del daten["glaeubiger"]
        self.assertFund(qr.aus_json(daten)[1], "glaeubiger", qr.FEHLER, "Pflichtfeld fehlt")

    def test_auto_ohne_ziffer(self):
        _, funde = qr.aus_json(beispiel(referenz={"typ": "QRR", "wert": "auto", "basis": "ABC"}))
        self.assertFund(funde, "referenz.basis", qr.FEHLER, "keine Ziffer")

    def test_auto_bei_non(self):
        _, funde = qr.aus_json(scor_beispiel(referenz={"typ": "NON", "wert": "auto"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "«auto» nur bei Typ QRR oder SCOR")

    def test_alternativverfahren_keine_liste(self):
        _, funde = qr.aus_json(beispiel(alternativverfahren="eBill"))
        self.assertFund(funde, "alternativverfahren", qr.FEHLER, "Liste")

    def test_sprache_standard_de(self):
        daten = beispiel()
        del daten["sprache"]
        self.assertEqual(qr.aus_json(daten)[0].sprache, "de")


class IbanRegelTests(FundTestCase):
    def test_gueltige_beispiele(self):
        self.assertKeineFunde(alle_funde(beispiel()))
        self.assertKeineFunde(alle_funde(scor_beispiel()))
        self.assertKeineFunde(alle_funde(scor_beispiel(referenz={"typ": "NON", "wert": ""})))

    def test_iban_fehlt(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="")), "glaeubiger.iban", qr.FEHLER, "Pflichtfeld")

    def test_iban_laenge(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="CH44319991230008890")),
                        "glaeubiger.iban", qr.FEHLER, "19 Zeichen")

    def test_iban_land(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="DE" + "0" * 19)),
                        "glaeubiger.iban", qr.FEHLER, "CH")

    def test_iban_pruefsumme(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), iban="CH4431999123000889013")),
                        "glaeubiger.iban", qr.FEHLER, "Prüfsumme")

    def test_qr_iban_mit_scor(self):
        funde = alle_funde(beispiel(referenz={"typ": "SCOR", "wert": "RF18539007547034"}))
        self.assertFund(funde, "referenz.typ", qr.FEHLER, "QR-IBAN verlangt Referenztyp QRR")

    def test_qr_iban_mit_eur(self):
        self.assertFund(alle_funde(beispiel(waehrung="EUR")), "waehrung", qr.FEHLER, "nur in CHF")

    def test_normale_iban_mit_qrr(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "QRR", "wert": "210000000003139471430009017"}))
        self.assertFund(funde, "referenz.typ", qr.FEHLER, "QRR nur mit QR-IBAN")


class ReferenzRegelTests(FundTestCase):
    def test_qrr_nur_nullen(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "0" * 27}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "nur aus Nullen")

    def test_qrr_pruefziffer(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "210000000003139471430009018"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Prüfziffer")

    def test_qrr_laenge(self):
        funde = alle_funde(beispiel(referenz={"typ": "QRR", "wert": "21000000000313947143000901"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "27 Ziffern")

    def test_qrr_fehlt(self):
        self.assertFund(alle_funde(beispiel(referenz={"typ": "QRR"})), "referenz.wert", qr.FEHLER, "fehlt")

    def test_scor_ungueltig(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "SCOR", "wert": "RF19539007547034"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "Creditor-Referenz ungültig")

    def test_non_mit_wert(self):
        funde = alle_funde(scor_beispiel(referenz={"typ": "NON", "wert": "RF18539007547034"}))
        self.assertFund(funde, "referenz.wert", qr.FEHLER, "leer")

    def test_unbekannter_typ(self):
        self.assertFund(alle_funde(scor_beispiel(referenz={"typ": "ESR"})), "referenz.typ", qr.FEHLER)


class AdressRegelTests(FundTestCase):
    def test_plz_mit_laenderpraefix(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), plz="CH-8000"))
        self.assertFund(funde, "glaeubiger.plz", qr.FEHLER, "Länderpräfix")
        self.assertIn("(8000)", [f.format() for f in funde if f.feld == "glaeubiger.plz"][0])

    def test_lettische_plz_bleibt_erlaubt(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(scor_beispiel(), plz="LV-1050", land="LV")))

    def test_pflichtfelder(self):
        funde = alle_funde(beispiel(schuldner={"name": "Anna Beispiel", "plz": "", "land": "CH"}))
        self.assertFund(funde, "schuldner.plz", qr.FEHLER, "Pflichtfeld")
        self.assertFund(funde, "schuldner.ort", qr.FEHLER, "Pflichtfeld")

    def test_laengen(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), ort="O" * 36, name="N" * 71, hausnummer="1" * 17))
        self.assertFund(funde, "glaeubiger.ort", qr.FEHLER, "36 Zeichen, höchstens 35")
        self.assertFund(funde, "glaeubiger.name", qr.FEHLER, "höchstens 70")
        self.assertFund(funde, "glaeubiger.hausnummer", qr.FEHLER, "höchstens 16")

    def test_laengen_genau_an_der_grenze(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), ort="O" * 35, name="N" * 70)))

    def test_laenge_zaehlt_nach_nfc(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), name="ü" * 70)))

    def test_land_klein_geschrieben(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), land="ch"))
        self.assertFund(funde, "glaeubiger.land", qr.FEHLER, "CH")

    def test_land_unbekannt(self):
        self.assertFund(alle_funde(mit_glaeubiger(beispiel(), land="XK")), "glaeubiger.land", qr.FEHLER, "ISO 3166-1")

    def test_hausnummer_in_strasse_ist_hinweis(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), strasse="Seestrasse 12a", hausnummer=""))
        self.assertEqual(funde, [qr.Fund("glaeubiger.strasse", qr.HINWEIS, "Hausnummer steht im Feld strasse",
                                         "Nummer ins Feld hausnummer verschieben")])


class BetragRegelTests(FundTestCase):
    def test_gueltige_betraege(self):
        for betrag in ("0.01", "1.00", "1250.50", "999999999.99"):
            with self.subTest(betrag=betrag):
                self.assertKeineFunde(alle_funde(beispiel(betrag=betrag)))

    def test_ungueltige_betraege(self):
        for betrag in ("1'250.50", "1250.5", "1250", "01.00", "1250,50", "1000000000.00", "-5.00"):
            with self.subTest(betrag=betrag):
                self.assertFund(alle_funde(beispiel(betrag=betrag)), "betrag", qr.FEHLER, "Format")

    def test_betrag_offen_ist_hinweis(self):
        self.assertEqual(qr.exit_code(alle_funde(beispiel(betrag=""))), 1)

    def test_null_ohne_hinweistext(self):
        self.assertFund(alle_funde(beispiel(betrag="0.00")), "betrag", qr.FEHLER, "NICHT ZUR ZAHLUNG")

    def test_null_mit_hinweistext(self):
        for text in qr.NICHT_ZAHLEN:
            with self.subTest(text=text):
                self.assertKeineFunde(alle_funde(beispiel(betrag="0.00", mitteilung=text)))

    def test_waehrung(self):
        self.assertFund(alle_funde(scor_beispiel(waehrung="USD")), "waehrung", qr.FEHLER, "CHF oder EUR")

    def test_eur_mit_schuldner_ist_hinweis(self):
        funde = alle_funde(scor_beispiel(waehrung="EUR"))
        self.assertFund(funde, "waehrung", qr.HINWEIS, "nicht garantiert")
        self.assertEqual(qr.exit_code(funde), 1)

    def test_eur_ohne_schuldner_und_mitteilung(self):
        daten = scor_beispiel(waehrung="EUR", mitteilung="")
        del daten["schuldner"]
        self.assertKeineFunde(alle_funde(daten))


class TextRegelTests(FundTestCase):
    def test_unerlaubtes_zeichen(self):
        funde = alle_funde(mit_glaeubiger(beispiel(), name="Muster \U0001F600 GmbH"))
        self.assertFund(funde, "glaeubiger.name", qr.FEHLER, "U+1F600")

    def test_zeilenumbruch_im_feld(self):
        self.assertFund(alle_funde(beispiel(mitteilung="Zeile\nzwei")), "mitteilung", qr.FEHLER, "U+000A")

    def test_erweiterte_zeichen_erlaubt(self):
        self.assertKeineFunde(alle_funde(mit_glaeubiger(beispiel(), name="Ștefan Țara € Œuvre")))

    def test_geschuetztes_leerzeichen_und_weicher_trennstrich(self):
        funde = alle_funde(beispiel(mitteilung="Rechnung R-2026-0042 Ver­trag"))
        self.assertFund(funde, "mitteilung", qr.HINWEIS, "U+00A0")
        self.assertFund(funde, "mitteilung", qr.HINWEIS, "U+00AD")
        self.assertEqual(qr.exit_code(funde), 1)

    def test_mitteilung_und_rechnungsinfo_141(self):
        funde = alle_funde(beispiel(mitteilung="M" * 100, rechnungsinfo="//" + "S" * 39))
        self.assertFund(funde, "mitteilung", qr.FEHLER, "141 Zeichen, höchstens 140")

    def test_mitteilung_und_rechnungsinfo_140(self):
        self.assertKeineFunde(alle_funde(beispiel(mitteilung="M" * 100, rechnungsinfo="//" + "S" * 38)))

    def test_rechnungsinfo_ohne_doppelstrich(self):
        self.assertFund(alle_funde(beispiel(rechnungsinfo="S1/10/42")), "rechnungsinfo", qr.FEHLER, "//")

    def test_alternativverfahren(self):
        self.assertKeineFunde(alle_funde(beispiel(alternativverfahren=["eBill/B/a@example.com", "X" * 100])))
        self.assertFund(alle_funde(beispiel(alternativverfahren=["A", "B", "C"])),
                        "alternativverfahren", qr.FEHLER, "3 Einträge")
        self.assertFund(alle_funde(beispiel(alternativverfahren=["X" * 101])),
                        "alternativverfahren[1]", qr.FEHLER, "101 Zeichen")
        self.assertFund(alle_funde(beispiel(alternativverfahren=[""])),
                        "alternativverfahren[1]", qr.FEHLER, "leer")

    def test_sprache(self):
        self.assertFund(alle_funde(beispiel(sprache="rm")), "sprache", qr.FEHLER)


class ExitCodeTests(unittest.TestCase):
    def test_exit_codes(self):
        self.assertEqual(qr.exit_code([]), 0)
        self.assertEqual(qr.exit_code([qr.Fund("betrag", qr.HINWEIS, "x")]), 1)
        self.assertEqual(qr.exit_code([qr.Fund("betrag", qr.HINWEIS, "x"), qr.Fund("waehrung", qr.FEHLER, "y")]), 2)

    def test_format(self):
        self.assertEqual(qr.Fund("glaeubiger.plz", qr.FEHLER, "PLZ ohne Länderpräfix", "8000").format(),
                         "glaeubiger.plz  FEHLER  PLZ ohne Länderpräfix (8000)")
        self.assertEqual(qr.Fund("betrag", qr.HINWEIS, "Betrag offen").format(), "betrag  HINWEIS  Betrag offen")
```

- [ ] **Schritt 2: Tests laufen lassen, die neuen müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `FAILED`, Ursache `AttributeError: module 'qr_bill' has no attribute 'aus_json'`.

- [ ] **Schritt 3: Code an `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` anfügen**

```python
class EingabeFehler(Exception):
    """Datei oder JSON unbrauchbar (Exit 3)."""


@dataclass(frozen=True)
class Fund:
    feld: str
    schwere: str
    meldung: str
    korrektur: str = ""

    def format(self) -> str:
        extra = f" ({self.korrektur})" if self.korrektur else ""
        return f"{self.feld}  {self.schwere}  {self.meldung}{extra}"


@dataclass
class Adresse:
    name: str = ""
    strasse: str = ""
    hausnummer: str = ""
    plz: str = ""
    ort: str = ""
    land: str = ""


@dataclass
class Rechnung:
    iban: str = ""
    glaeubiger: Adresse = field(default_factory=Adresse)
    betrag: str = ""
    waehrung: str = ""
    schuldner: Optional[Adresse] = None
    referenztyp: str = ""
    referenz: str = ""
    mitteilung: str = ""
    rechnungsinfo: str = ""
    alternativverfahren: List[str] = field(default_factory=list)
    sprache: str = "de"


ADRESSFELDER = ("name", "strasse", "hausnummer", "plz", "ort", "land")
ADRESS_MAX = {"name": 70, "strasse": 70, "hausnummer": 16, "plz": 16, "ort": 35}
BEKANNTE_FELDER = (
    "glaeubiger", "betrag", "waehrung", "schuldner", "referenz",
    "mitteilung", "rechnungsinfo", "alternativverfahren", "sprache",
)
SPRACHEN = ("de", "fr", "it", "en")
WAEHRUNGEN = ("CHF", "EUR")
REFERENZTYPEN = ("QRR", "SCOR", "NON")
NICHT_ZAHLEN = frozenset({
    "NICHT ZUR ZAHLUNG VERWENDEN",
    "NE PAS UTILISER POUR LE PAIEMENT",
    "NON UTILIZZARE PER IL PAGAMENTO",
    "DO NOT USE FOR PAYMENT",
    "BETG DUVRAR PER IL PAJAMENT",
})
BETRAG_RE = re.compile(r"^(0|[1-9][0-9]{0,8})\.[0-9]{2}$")
PLZ_PRAEFIX_RE = re.compile(r"^(CH|LI|FL|D|DE|A|AT|F|FR|I|IT)\s*-\s*", re.IGNORECASE)
HAUSNUMMER_IN_STRASSE_RE = re.compile(r"[0-9][A-Za-z]?$")
# ISO 3166-1 Alpha-2, 249 offizielle Codes (ohne XK und andere benutzerdefinierte Codes)
LAENDER = frozenset("""
AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ
CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR
GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO
JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR
MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO
RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV
TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW
""".split())


def lade_json(text: str) -> dict:
    try:
        daten = json.loads(text)
    except json.JSONDecodeError as e:
        raise EingabeFehler(f"kein gültiges JSON: {e}") from e
    if not isinstance(daten, dict):
        raise EingabeFehler("JSON muss ein Objekt sein, also mit { beginnen")
    return daten


def _text(wert, feld: str, funde: List[Fund]) -> str:
    """Textwert: fehlt = leer; NFC-normalisiert, ohne Leerraum am Rand. Zahl usw. = Fehler."""
    if wert is None:
        return ""
    if not isinstance(wert, str):
        funde.append(Fund(feld, FEHLER, "muss Text sein", "Wert in Anführungszeichen schreiben"))
        return ""
    return unicodedata.normalize("NFC", wert).strip()


def _objekt(wert, feld: str, funde: List[Fund]) -> dict:
    if wert is None:
        return {}
    if not isinstance(wert, dict):
        funde.append(Fund(feld, FEHLER, "muss ein Objekt sein", "{ … }"))
        return {}
    return wert


def _unbekannte(daten: dict, bekannt, praefix: str, funde: List[Fund]) -> None:
    for schluessel in daten:
        if schluessel not in bekannt:
            funde.append(Fund(f"{praefix}{schluessel}", HINWEIS, "unbekanntes Feld, wird ignoriert"))


def _adresse(daten: dict, praefix: str, funde: List[Fund], extra=()) -> Adresse:
    _unbekannte(daten, ADRESSFELDER + tuple(extra), praefix + ".", funde)
    return Adresse(**{f: _text(daten.get(f), f"{praefix}.{f}", funde) for f in ADRESSFELDER})


def _auto_referenz(typ: str, basis: str, funde: List[Fund]) -> str:
    erzeuger = {"QRR": qrr_erzeugen, "SCOR": scor_erzeugen}.get(typ)
    if erzeuger is None:
        funde.append(Fund("referenz.wert", FEHLER, "«auto» nur bei Typ QRR oder SCOR", "Wert leer lassen"))
        return ""
    try:
        return erzeuger(basis)
    except ValueError as e:
        funde.append(Fund("referenz.basis", FEHLER, f"keine Referenz erzeugbar: {e}"))
        return ""


def aus_json(daten: dict) -> Tuple[Rechnung, List[Fund]]:
    """Rechnungs-JSON → Rechnung. Liefert Funde zu Struktur und unbekannten Feldern."""
    funde: List[Fund] = []
    _unbekannte(daten, BEKANNTE_FELDER, "", funde)
    r = Rechnung()
    if daten.get("glaeubiger") is None:
        funde.append(Fund("glaeubiger", FEHLER, "Pflichtfeld fehlt", "Objekt mit iban, name, plz, ort, land"))
    g = _objekt(daten.get("glaeubiger"), "glaeubiger", funde)
    r.iban = normalisiere_iban(_text(g.get("iban"), "glaeubiger.iban", funde))
    r.glaeubiger = _adresse(g, "glaeubiger", funde, extra=("iban",))
    r.betrag = _text(daten.get("betrag"), "betrag", funde)
    r.waehrung = _text(daten.get("waehrung"), "waehrung", funde)
    s = _objekt(daten.get("schuldner"), "schuldner", funde)
    r.schuldner = _adresse(s, "schuldner", funde) if s else None
    ref = _objekt(daten.get("referenz"), "referenz", funde)
    _unbekannte(ref, ("typ", "wert", "basis"), "referenz.", funde)
    r.referenztyp = _text(ref.get("typ"), "referenz.typ", funde)
    wert = re.sub(r"\s+", "", _text(ref.get("wert"), "referenz.wert", funde))
    if wert == "auto":
        wert = _auto_referenz(r.referenztyp, _text(ref.get("basis"), "referenz.basis", funde), funde)
    r.referenz = wert
    r.mitteilung = _text(daten.get("mitteilung"), "mitteilung", funde)
    r.rechnungsinfo = _text(daten.get("rechnungsinfo"), "rechnungsinfo", funde)
    alt = daten.get("alternativverfahren")
    if isinstance(alt, list):
        r.alternativverfahren = [_text(a, f"alternativverfahren[{i}]", funde) for i, a in enumerate(alt, 1)]
    elif alt is not None:
        funde.append(Fund("alternativverfahren", FEHLER, "muss eine Liste sein", '["eBill/B/…"]'))
    r.sprache = _text(daten.get("sprache"), "sprache", funde) or "de"
    return r, funde


def _laenge(text: str) -> int:
    """Zeichen nach NFC-Normalisierung (IG-Längen 70, 140, 100 …)."""
    return len(unicodedata.normalize("NFC", text))


def _zeichen_erlaubt(c: str) -> bool:
    """IG24 §4.1.1: U+0020–U+007E, U+00A0–U+017F, U+0218–U+021B, U+20AC."""
    o = ord(c)
    return 0x20 <= o <= 0x7E or 0xA0 <= o <= 0x17F or 0x218 <= o <= 0x21B or o == 0x20AC


def _zeichen_name(c: str) -> str:
    return f"U+{ord(c):04X}" + (f" «{c}»" if c.isprintable() else "")


def _pruefe_zeichen(feld: str, text: str, funde: List[Fund]) -> None:
    for c in text:
        if not _zeichen_erlaubt(c):
            funde.append(Fund(feld, FEHLER, f"unerlaubtes Zeichen {_zeichen_name(c)}",
                              "nur lateinische Zeichen gemäss IG 4.1.1, keine Zeilenumbrüche"))
            break
    if " " in text:
        funde.append(Fund(feld, HINWEIS, "geschütztes Leerzeichen (U+00A0)", "normales Leerzeichen verwenden"))
    if "­" in text:
        funde.append(Fund(feld, HINWEIS, "weicher Trennstrich (U+00AD)", "entfernen"))


def _pruefe_adresse(a: Adresse, praefix: str, funde: List[Fund]) -> None:
    for f in ("name", "plz", "ort", "land"):
        if not getattr(a, f):
            funde.append(Fund(f"{praefix}.{f}", FEHLER, "Pflichtfeld fehlt"))
    for f, maximum in ADRESS_MAX.items():
        wert = getattr(a, f)
        if _laenge(wert) > maximum:
            funde.append(Fund(f"{praefix}.{f}", FEHLER, f"{_laenge(wert)} Zeichen, höchstens {maximum}"))
        _pruefe_zeichen(f"{praefix}.{f}", wert, funde)
    if a.land and a.land not in LAENDER:
        korrektur = a.land.upper() if a.land.upper() in LAENDER else "zwei Grossbuchstaben, z.B. CH"
        funde.append(Fund(f"{praefix}.land", FEHLER, f"«{a.land}» ist kein Ländercode nach ISO 3166-1", korrektur))
    if PLZ_PRAEFIX_RE.match(a.plz):
        funde.append(Fund(f"{praefix}.plz", FEHLER, "PLZ ohne Länderpräfix", PLZ_PRAEFIX_RE.sub("", a.plz)))
    if not a.hausnummer and HAUSNUMMER_IN_STRASSE_RE.search(a.strasse):
        funde.append(Fund(f"{praefix}.strasse", HINWEIS, "Hausnummer steht im Feld strasse",
                          "Nummer ins Feld hausnummer verschieben"))


def _pruefe_iban(iban: str, funde: List[Fund]) -> bool:
    feld = "glaeubiger.iban"
    if not iban:
        funde.append(Fund(feld, FEHLER, "Pflichtfeld fehlt"))
    elif len(iban) != 21:
        funde.append(Fund(feld, FEHLER, f"{len(iban)} Zeichen, verlangt sind 21"))
    elif iban[:2] not in ("CH", "LI"):
        funde.append(Fund(feld, FEHLER, "nur Konten in der Schweiz (CH) oder in Liechtenstein (LI)"))
    elif not iban_pruefsumme_ok(iban):
        funde.append(Fund(feld, FEHLER, "Prüfsumme falsch (Modulo 97)", "IBAN auf Tippfehler prüfen"))
    else:
        return True
    return False


def _pruefe_referenz(r: Rechnung, qr_iban: Optional[bool], funde: List[Fund]) -> None:
    typ, ref = r.referenztyp, r.referenz
    if typ not in REFERENZTYPEN:
        funde.append(Fund("referenz.typ", FEHLER, "muss QRR, SCOR oder NON sein"))
        return
    if qr_iban is True and typ != "QRR":
        funde.append(Fund("referenz.typ", FEHLER, "QR-IBAN verlangt Referenztyp QRR",
                          "typ QRR, wert «auto» mit basis"))
    if qr_iban is False and typ == "QRR":
        funde.append(Fund("referenz.typ", FEHLER, "QRR nur mit QR-IBAN", "SCOR oder NON verwenden"))
    if typ == "QRR":
        if not ref:
            funde.append(Fund("referenz.wert", FEHLER, "QR-Referenz fehlt", "wert angeben oder «auto» mit basis"))
        elif ref == "0" * 27:
            funde.append(Fund("referenz.wert", FEHLER, "QR-Referenz darf nicht nur aus Nullen bestehen"))
        elif not QRR_RE.match(ref):
            funde.append(Fund("referenz.wert", FEHLER, f"QR-Referenz braucht 27 Ziffern, hat {len(ref)} Zeichen"))
        elif not qrr_gueltig(ref):
            funde.append(Fund("referenz.wert", FEHLER, "Prüfziffer der QR-Referenz falsch",
                              "Tippfehler suchen oder mit «auto» neu erzeugen"))
    elif typ == "SCOR":
        if not ref:
            funde.append(Fund("referenz.wert", FEHLER, "Creditor-Referenz fehlt", "wert angeben oder «auto» mit basis"))
        elif not scor_gueltig(ref):
            funde.append(Fund("referenz.wert", FEHLER,
                              "Creditor-Referenz ungültig (RF + 2 Prüfziffern + bis 21 Zeichen A–Z, 0–9)",
                              "Tippfehler suchen oder mit «auto» neu erzeugen"))
    elif ref:
        funde.append(Fund("referenz.wert", FEHLER, "bei NON muss die Referenz leer sein"))


def _pruefe_betrag(r: Rechnung, funde: List[Fund]) -> None:
    if not r.betrag:
        funde.append(Fund("betrag", HINWEIS, "Betrag offen: der Zahler trägt ihn selbst ein"))
    elif not BETRAG_RE.match(r.betrag):
        funde.append(Fund("betrag", FEHLER, "Format ungültig",
                          "Punkt und zwei Dezimalstellen, ohne Tausendertrenner, 0.01 bis 999999999.99, z.B. 1250.50"))
    elif r.betrag == "0.00" and r.mitteilung not in NICHT_ZAHLEN:
        funde.append(Fund("betrag", FEHLER, "0.00 nur mit Mitteilung «NICHT ZUR ZAHLUNG VERWENDEN»",
                          "Betrag angeben oder leer lassen"))


def _pruefe_texte(r: Rechnung, funde: List[Fund]) -> None:
    _pruefe_zeichen("mitteilung", r.mitteilung, funde)
    _pruefe_zeichen("rechnungsinfo", r.rechnungsinfo, funde)
    gesamt = _laenge(r.mitteilung) + _laenge(r.rechnungsinfo)
    if gesamt > 140:
        funde.append(Fund("mitteilung", FEHLER, f"Mitteilung und Rechnungsinfo zusammen {gesamt} Zeichen, höchstens 140",
                          f"{gesamt - 140} Zeichen kürzen"))
    if r.rechnungsinfo and not r.rechnungsinfo.startswith("//"):
        funde.append(Fund("rechnungsinfo", FEHLER, "muss mit // beginnen", "z.B. //S1/10/R-2026-0042"))
    if len(r.alternativverfahren) > 2:
        funde.append(Fund("alternativverfahren", FEHLER, f"{len(r.alternativverfahren)} Einträge, höchstens 2"))
    for i, eintrag in enumerate(r.alternativverfahren, 1):
        feld = f"alternativverfahren[{i}]"
        if not eintrag:
            funde.append(Fund(feld, FEHLER, "leerer Eintrag", "entfernen"))
        elif _laenge(eintrag) > 100:
            funde.append(Fund(feld, FEHLER, f"{_laenge(eintrag)} Zeichen, höchstens 100"))
        _pruefe_zeichen(feld, eintrag, funde)


def pruefe_felder(r: Rechnung) -> List[Fund]:
    """Alle Feldregeln nach IG24 ausser der Gesamtlänge des Datensatzes."""
    funde: List[Fund] = []
    iban_ok = _pruefe_iban(r.iban, funde)
    qr_iban = ist_qr_iban(r.iban) if iban_ok else None
    _pruefe_adresse(r.glaeubiger, "glaeubiger", funde)
    if r.schuldner is not None:
        _pruefe_adresse(r.schuldner, "schuldner", funde)
    _pruefe_betrag(r, funde)
    if r.waehrung not in WAEHRUNGEN:
        funde.append(Fund("waehrung", FEHLER, "muss CHF oder EUR sein"))
    elif r.waehrung == "EUR" and (qr_iban or r.referenztyp == "QRR"):
        funde.append(Fund("waehrung", FEHLER, "QR-IBAN und QR-Referenz nur in CHF (IG 2.4)",
                          "CHF verwenden oder normale IBAN mit SCOR bzw. NON"))
    elif r.waehrung == "EUR" and (r.schuldner is not None or r.mitteilung):
        funde.append(Fund("waehrung", HINWEIS,
                          "EUR: Schuldner und Mitteilung werden ab IG 2.4 nicht garantiert weitergeleitet"))
    _pruefe_referenz(r, qr_iban, funde)
    _pruefe_texte(r, funde)
    if r.sprache not in SPRACHEN:
        funde.append(Fund("sprache", FEHLER, "muss de, fr, it oder en sein"))
    return funde


def exit_code(funde: List[Fund]) -> int:
    if any(f.schwere == FEHLER for f in funde):
        return 2
    return 1 if funde else 0
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `Ran 84 tests`, `OK`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py plugins/swiss-qr-bill/tests/test_qr_bill.py
git commit -m "feat(qr-bill): Rechnungs-JSON und Feldregeln nach IG 2.4" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Swiss-QR-Code-Datensatz bauen

**Dateien:**
- Modify: `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` (am Dateiende anfügen)
- Modify: `plugins/swiss-qr-bill/tests/test_qr_bill.py` (am Dateiende anfügen)

Zeilen exakt nach IG24 Tabelle 8, LF als Trenner, kein Umbruch nach dem letzten Element, Zeile 32 nur mit Rechnungsinfo oder Alternativverfahren, 997-Byte-Grenze. Der Test zu IG24 Beispiel 1 vergleicht Byte für Byte.

- [ ] **Schritt 1: Tests an `plugins/swiss-qr-bill/tests/test_qr_bill.py` anfügen**

```python
IG_BEISPIEL_1_JSON = {
    "glaeubiger": {"iban": "CH64 3196 1000 0044 2155 7", "name": "Max Muster & Söhne", "strasse": "Musterstrasse",
                   "hausnummer": "123", "plz": "8000", "ort": "Seldwyla", "land": "CH"},
    "betrag": "50.00",
    "waehrung": "CHF",
    "schuldner": {"name": "Simon Muster", "strasse": "Musterstrasse", "hausnummer": "1",
                  "plz": "8000", "ort": "Seldwyla", "land": "CH"},
    "referenz": {"typ": "QRR", "wert": "000008207791225857421286694"},
    "mitteilung": "Payment of travel",
}

# IG24 Anhang A, Beispiel 1 (S. 51), mit LF getrennt
IG_BEISPIEL_1 = (
    "SPC\n0200\n1\nCH6431961000004421557\n"
    "S\nMax Muster & Söhne\nMusterstrasse\n123\n8000\nSeldwyla\nCH\n"
    "\n\n\n\n\n\n\n"
    "50.00\nCHF\n"
    "S\nSimon Muster\nMusterstrasse\n1\n8000\nSeldwyla\nCH\n"
    "QRR\n000008207791225857421286694\nPayment of travel\nEPD"
)


class DatensatzTests(unittest.TestCase):
    def test_ig_beispiel_1_byte_fuer_byte(self):
        r, funde = qr.aus_json(IG_BEISPIEL_1_JSON)
        self.assertEqual(funde + qr.pruefe(r), [])
        self.assertEqual(qr.datensatz(r).encode("utf-8"), IG_BEISPIEL_1.encode("utf-8"))

    def test_31_zeilen_ohne_umbruch_am_ende(self):
        text = qr.datensatz(qr.aus_json(beispiel())[0])
        self.assertEqual(len(text.split("\n")), 31)
        self.assertFalse(text.endswith("\n"))
        self.assertNotIn("\r", text)

    def test_ohne_schuldner_sieben_leere_zeilen(self):
        daten = beispiel()
        del daten["schuldner"]
        zeilen = qr.datensatz(qr.aus_json(daten)[0]).split("\n")
        self.assertEqual(zeilen[20:27], [""] * 7)
        self.assertEqual(zeilen[27], "QRR")

    def test_betrag_offen_leere_zeile(self):
        zeilen = qr.datensatz(qr.aus_json(beispiel(betrag=""))[0]).split("\n")
        self.assertEqual(zeilen[18:20], ["", "CHF"])

    def test_rechnungsinfo_als_zeile_32(self):
        zeilen = qr.datensatz(qr.aus_json(beispiel(rechnungsinfo="//S1/10/R-2026-0042"))[0]).split("\n")
        self.assertEqual(len(zeilen), 32)
        self.assertEqual(zeilen[30:], ["EPD", "//S1/10/R-2026-0042"])

    def test_alternativverfahren_mit_leerer_rechnungsinfo(self):
        r = qr.aus_json(beispiel(alternativverfahren=["eBill/B/anna@example.com"]))[0]
        self.assertEqual(qr.datensatz(r).split("\n")[30:], ["EPD", "", "eBill/B/anna@example.com"])

    def test_datensatz_ueber_997_bytes(self):
        lang = {"name": "Ö" * 70, "strasse": "Ö" * 70, "hausnummer": "1", "plz": "8000", "ort": "Ö" * 35, "land": "CH"}
        daten = beispiel(schuldner=lang, mitteilung="€" * 140)
        daten["glaeubiger"] = dict(lang, iban=QR_IBAN)
        r = qr.aus_json(daten)[0]
        self.assertEqual(qr.pruefe_felder(r), [])
        laenge = len(qr.datensatz(r).encode("utf-8"))
        self.assertGreater(laenge, 997)
        self.assertIn(qr.Fund("datensatz", qr.FEHLER, f"{laenge} Bytes, höchstens 997",
                              f"{laenge - 997} Bytes kürzen, z.B. in Mitteilung oder Adressen"), qr.pruefe(r))

    def test_grenze_997_bytes(self):
        self.assertEqual(qr.pruefe_laenge("x" * 997), [])
        self.assertEqual(len(qr.pruefe_laenge("x" * 998)), 1)
        self.assertEqual(len(qr.pruefe_laenge("ö" * 499)), 1)  # 998 Bytes, aber nur 499 Zeichen
```

- [ ] **Schritt 2: Tests laufen lassen, die neuen müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `FAILED`, Ursache `AttributeError: module 'qr_bill' has no attribute 'datensatz'`.

- [ ] **Schritt 3: Code an `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` anfügen**

```python
MAX_DATENSATZ_BYTES = 997  # IG24 §6, inkl. Zeilenumbrüche, als UTF-8-Bytes gezählt
LEER_7 = [""] * 7


def _adresszeilen(a: Optional[Adresse]) -> List[str]:
    if a is None:
        return list(LEER_7)
    return ["S", a.name, a.strasse, a.hausnummer, a.plz, a.ort, a.land]


def datensatz(r: Rechnung) -> str:
    """Swiss-QR-Code-Datensatz nach IG24 Tabelle 8: LF als Trenner, kein Umbruch am Ende."""
    zeilen = ["SPC", "0200", "1", r.iban]
    zeilen += _adresszeilen(r.glaeubiger)
    zeilen += LEER_7  # endgültiger Zahlungsempfänger, reserviert
    zeilen += [r.betrag, r.waehrung]
    zeilen += _adresszeilen(r.schuldner)
    zeilen += [r.referenztyp, r.referenz, r.mitteilung, "EPD"]
    if r.rechnungsinfo or r.alternativverfahren:
        zeilen += [r.rechnungsinfo] + list(r.alternativverfahren)
    return "\n".join(zeilen)


def pruefe_laenge(text: str) -> List[Fund]:
    n = len(text.encode("utf-8"))
    if n > MAX_DATENSATZ_BYTES:
        return [Fund("datensatz", FEHLER, f"{n} Bytes, höchstens {MAX_DATENSATZ_BYTES}",
                     f"{n - MAX_DATENSATZ_BYTES} Bytes kürzen, z.B. in Mitteilung oder Adressen")]
    return []


def pruefe(r: Rechnung) -> List[Fund]:
    """Alle Regeln inklusive Gesamtlänge des erzeugten Datensatzes."""
    return pruefe_felder(r) + pruefe_laenge(datensatz(r))
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `Ran 92 tests`, `OK`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py plugins/swiss-qr-bill/tests/test_qr_bill.py
git commit -m "feat(qr-bill): Datensatz nach IG 2.4 Tabelle 8" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Datensatz lesen und Rundlauf

**Dateien:**
- Modify: `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` (am Dateiende anfügen)
- Modify: `plugins/swiss-qr-bill/tests/test_qr_bill.py` (am Dateiende anfügen)

LF oder CR+LF (einheitlich), leere Zeilen nach `EPD`, Kopf- und Strukturprüfung, Adresstyp K als Fehler, danach dieselben Feldregeln wie beim Erstellen. Die 997-Byte-Grenze gilt für den gelesenen Text mit seinen eigenen Zeilenumbrüchen. `als_json` und `als_tabelle` für die Ausgabe.

- [ ] **Schritt 1: Tests an `plugins/swiss-qr-bill/tests/test_qr_bill.py` anfügen**

```python
class LesenTests(FundTestCase):
    def test_ig_beispiel_1(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1)
        self.assertEqual(funde, [])
        self.assertEqual(r.iban, QR_IBAN_2)
        self.assertEqual(r.glaeubiger.name, "Max Muster & Söhne")
        self.assertEqual(r.schuldner.name, "Simon Muster")
        self.assertEqual((r.betrag, r.waehrung, r.referenztyp), ("50.00", "CHF", "QRR"))

    def test_crlf(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r\n"))
        self.assertEqual(funde, [])
        self.assertEqual(r.mitteilung, "Payment of travel")

    def test_leere_zeilen_nach_epd(self):
        for anhang in ("\n", "\n\n\n", "\n\n\n\n"):
            with self.subTest(anhang=repr(anhang)):
                r, funde = qr.lies_datensatz(IG_BEISPIEL_1 + anhang)
                self.assertEqual(funde, [])
                self.assertEqual(r.rechnungsinfo, "")

    def test_nur_cr(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r"))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "nur CR")

    def test_gemischte_umbrueche(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("\n", "\r\n", 3))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "gemischt")

    def test_fehlende_zeile(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        del zeilen[29]
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "30 Zeilen, mindestens 31")

    def test_zu_viele_zeilen(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1 + "\n//S1\nA\nB\nC")
        self.assertIsNone(r)
        self.assertFund(funde, "datensatz", qr.FEHLER, "35 Zeilen")

    def test_falscher_kopf(self):
        for alt, neu, zeile in (("SPC", "SPX", "zeile 1"), ("0200", "0100", "zeile 2"), ("\n1\n", "\n2\n", "zeile 3"),
                                ("EPD", "END", "zeile 31")):
            with self.subTest(zeile=zeile):
                r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace(alt, neu, 1))
                self.assertIsNone(r)
                self.assertFund(funde, zeile, qr.FEHLER, "statt")

    def test_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[4:11] = ["K", "Max Muster & Söhne", "Musterstrasse 123", "8000 Seldwyla", "", "", "CH"]
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "zeile 5", qr.FEHLER, "Adresstyp K")

    def test_schuldner_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[20] = "K"
        r, funde = qr.lies_datensatz("\n".join(zeilen))
        self.assertIsNone(r)
        self.assertFund(funde, "zeile 21", qr.FEHLER, "Schuldner: Adresstyp K")

    def test_endgueltiger_zahlungsempfaenger_muss_leer_sein(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[11] = "S"
        self.assertFund(qr.lies_datensatz("\n".join(zeilen))[1], "zeile 12", qr.FEHLER, "muss leer sein")

    def test_feldregeln_gelten_auch_beim_lesen(self):
        r, funde = qr.lies_datensatz(IG_BEISPIEL_1.replace("50.00", "50.5"))
        self.assertIsNotNone(r)
        self.assertFund(funde, "betrag", qr.FEHLER, "Format")

    def test_qr_iban_mit_scor_beim_lesen(self):
        text = IG_BEISPIEL_1.replace("QRR\n000008207791225857421286694", "SCOR\nRF18539007547034")
        self.assertFund(qr.lies_datensatz(text)[1], "referenz.typ", qr.FEHLER, "QRR")

    def test_laenge_zaehlt_crlf(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[5] = zeilen[6] = zeilen[22] = "Ö" * 70  # Name und Strasse Gläubiger, Strasse Schuldner
        zeilen[29] = "€" * 140
        mit_lf = "\n".join(zeilen)
        self.assertEqual(len(mit_lf.encode("utf-8")), 986)
        self.assertEqual(qr.lies_datensatz(mit_lf)[1], [])
        funde = qr.lies_datensatz(mit_lf.replace("\n", "\r\n"))[1]
        self.assertFund(funde, "datensatz", qr.FEHLER, "1016 Bytes, höchstens 997")


class RundlaufTests(unittest.TestCase):
    def pruefe_rundlauf(self, daten):
        r = qr.aus_json(daten)[0]
        gelesen = qr.lies_datensatz(qr.datensatz(r))[0]
        self.assertEqual(gelesen, r)
        self.assertEqual(qr.als_json(gelesen), qr.als_json(r))
        self.assertEqual(qr.aus_json(qr.als_json(gelesen))[0], r)

    def test_qrr_mit_schuldner(self):
        self.pruefe_rundlauf(beispiel())

    def test_scor_ohne_schuldner_ohne_betrag(self):
        daten = scor_beispiel(betrag="")
        del daten["schuldner"]
        self.pruefe_rundlauf(daten)

    def test_mit_rechnungsinfo_und_alternativverfahren(self):
        self.pruefe_rundlauf(beispiel(rechnungsinfo="//S1/10/R-2026-0042",
                                      alternativverfahren=["eBill/B/anna@example.com", "X/1"]))

    def test_nur_alternativverfahren(self):
        self.pruefe_rundlauf(beispiel(alternativverfahren=["eBill/B/anna@example.com"]))

    def test_als_json_ohne_schuldner(self):
        daten = scor_beispiel()
        del daten["schuldner"]
        self.assertNotIn("schuldner", qr.als_json(qr.aus_json(daten)[0]))

    def test_tabelle(self):
        tabelle = qr.als_tabelle(qr.lies_datensatz(IG_BEISPIEL_1)[0])
        self.assertIn("glaeubiger.iban         CH64 3196 1000 0044 2155 7", tabelle)
        self.assertIn("referenz.wert           00 00082 07791 22585 74212 86694", tabelle)
        self.assertIn("betrag                  50.00", tabelle)
```

- [ ] **Schritt 2: Tests laufen lassen, die neuen müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `FAILED`, Ursache `AttributeError: module 'qr_bill' has no attribute 'lies_datensatz'`.

- [ ] **Schritt 3: Code an `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` anfügen**

```python
FESTE_ZEILEN = ((1, "SPC"), (2, "0200"), (3, "1"), (31, "EPD"))


def _trenne_zeilen(text: str, funde: List[Fund]) -> Tuple[Optional[List[str]], str]:
    """LF oder CR+LF, durchgehend gleich. Nur CR oder gemischt = Fehler."""
    if "\r\n" in text:
        rest = text.replace("\r\n", "")
        if "\r" in rest or "\n" in rest:
            funde.append(Fund("datensatz", FEHLER, "Zeilenumbrüche gemischt", "durchgehend LF oder CR+LF"))
            return None, ""
        return text.split("\r\n"), "\r\n"
    if "\r" in text:
        funde.append(Fund("datensatz", FEHLER, "nur CR als Zeilenumbruch ist nicht erlaubt", "LF oder CR+LF"))
        return None, ""
    return text.split("\n"), "\n"


def _lies_adresse(zeilen: List[str], praefix: str, nr: int, funde: List[Fund]) -> Optional[Adresse]:
    """7 Zeilen ab Adresstyp; nr = Zeilennummer des Adresstyps (für Meldungen)."""
    if zeilen[0] == "K":
        funde.append(Fund(f"zeile {nr}", FEHLER, f"{praefix}: Adresstyp K (kombiniert) ist seit IG 2.3 nicht mehr erlaubt",
                          "strukturierte Adresse, Typ S"))
        return None
    if zeilen[0] != "S":
        funde.append(Fund(f"zeile {nr}", FEHLER, f"{praefix}: Adresstyp «{zeilen[0]}» ungültig", "S"))
        return None
    return Adresse(*zeilen[1:7])


def lies_datensatz(text: str) -> Tuple[Optional[Rechnung], List[Fund]]:
    """QR-Datensatz → Rechnung plus Funde. Bei Strukturfehlern ist die Rechnung None."""
    funde: List[Fund] = []
    zeilen, trenner = _trenne_zeilen(text, funde)
    if zeilen is None:
        return None, funde
    while len(zeilen) > 31 and zeilen[-1] == "":
        zeilen.pop()  # leere Zeilen nach EPD werden akzeptiert
    if len(zeilen) < 31:
        funde.append(Fund("datensatz", FEHLER, f"{len(zeilen)} Zeilen, mindestens 31 verlangt", "fehlende Zeilen ergänzen"))
        return None, funde
    if len(zeilen) > 34:
        funde.append(Fund("datensatz", FEHLER, f"{len(zeilen)} Zeilen, höchstens 34 erlaubt"))
        return None, funde
    for nr, soll in FESTE_ZEILEN:
        if zeilen[nr - 1] != soll:
            funde.append(Fund(f"zeile {nr}", FEHLER, f"«{zeilen[nr - 1]}» statt «{soll}»"))
    if funde:
        return None, funde
    glaeubiger = _lies_adresse(zeilen[4:11], "Gläubiger", 5, funde)
    if any(zeilen[11:18]):
        funde.append(Fund("zeile 12", FEHLER, "endgültiger Zahlungsempfänger (Zeilen 12–18) muss leer sein"))
    schuldner = _lies_adresse(zeilen[20:27], "Schuldner", 21, funde) if any(zeilen[20:27]) else None
    if funde:
        return None, funde
    r = Rechnung(
        iban=zeilen[3], glaeubiger=glaeubiger, betrag=zeilen[18], waehrung=zeilen[19], schuldner=schuldner,
        referenztyp=zeilen[27], referenz=zeilen[28], mitteilung=zeilen[29],
        rechnungsinfo=zeilen[31] if len(zeilen) > 31 else "", alternativverfahren=zeilen[32:],
    )
    return r, pruefe_felder(r) + pruefe_laenge(trenner.join(zeilen))


def _adresse_json(a: Adresse) -> Dict[str, str]:
    return {f: getattr(a, f) for f in ADRESSFELDER}


def als_json(r: Rechnung) -> dict:
    """Rechnung → Rechnungs-JSON (ohne sprache, die nicht im Datensatz steht)."""
    daten = {"glaeubiger": {"iban": r.iban, **_adresse_json(r.glaeubiger)}, "betrag": r.betrag, "waehrung": r.waehrung}
    if r.schuldner is not None:
        daten["schuldner"] = _adresse_json(r.schuldner)
    daten["referenz"] = {"typ": r.referenztyp, "wert": r.referenz}
    daten["mitteilung"] = r.mitteilung
    daten["rechnungsinfo"] = r.rechnungsinfo
    daten["alternativverfahren"] = list(r.alternativverfahren)
    return daten


def als_tabelle(r: Rechnung) -> List[str]:
    zeilen = [("glaeubiger.iban", vierergruppen(r.iban))]
    zeilen += [(f"glaeubiger.{f}", getattr(r.glaeubiger, f)) for f in ADRESSFELDER]
    zeilen += [("betrag", r.betrag or "(offen)"), ("waehrung", r.waehrung)]
    if r.schuldner is None:
        zeilen.append(("schuldner", "(offen)"))
    else:
        zeilen += [(f"schuldner.{f}", getattr(r.schuldner, f)) for f in ADRESSFELDER]
    zeilen += [("referenz.typ", r.referenztyp), ("referenz.wert", druckform_referenz(r.referenztyp, r.referenz))]
    zeilen += [("mitteilung", r.mitteilung), ("rechnungsinfo", r.rechnungsinfo)]
    zeilen += [(f"alternativverfahren[{i}]", a) for i, a in enumerate(r.alternativverfahren, 1)]
    return [f"{feld:<24}{wert}".rstrip() for feld, wert in zeilen]
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `Ran 112 tests`, `OK`.

- [ ] **Schritt 5: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py plugins/swiss-qr-bill/tests/test_qr_bill.py
git commit -m "feat(qr-bill): QR-Datensatz lesen und prüfen" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Kommandozeile und SVG-Adapter

**Dateien:**
- Modify: `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` (am Dateiende anfügen)
- Modify: `plugins/swiss-qr-bill/tests/test_qr_bill.py` (am Dateiende anfügen)

Befehle `pruefen`, `erstellen [--ueberschreiben]`, `lesen [--json]`, `referenz qrr|scor`; Exit-Codes 0/1/2/3. Das SVG läuft über `erzeuge_svg` (Import von `qrbill` erst im Aufruf), damit Tests `qrbill` per `mock.patch.dict(sys.modules, …)` als fehlend oder als Ersatzmodul simulieren. stdin wird mit `newline=""` gelesen, damit «nur CR» erkennbar bleibt. Der Block `if __name__ == "__main__":` steht am Ende dieses Bausteins und damit am Dateiende.

- [ ] **Schritt 1: Tests an `plugins/swiss-qr-bill/tests/test_qr_bill.py` anfügen**

```python
def fake_qrbill(fehler=None):
    """Ersatzmodul für qrbill: zeichnet Aufrufe auf, wirft optional ValueError wie qrbill."""
    modul = types.ModuleType("qrbill")
    aufrufe = []

    class QRBill:
        def __init__(self, **kwargs):
            if fehler:
                raise ValueError(fehler)
            aufrufe.append(kwargs)

        def as_svg(self, datei, full_page=False):
            datei.write("<svg>Zahlteil</svg>")

    modul.QRBill = QRBill
    return modul, aufrufe


class CliTestCase(unittest.TestCase):
    """Temp-Ordner; qrbill gilt standardmässig als nicht installiert."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.ohne_qrbill()

    def ohne_qrbill(self):
        patcher = mock.patch.dict(sys.modules, {"qrbill": None})
        patcher.start()
        self.addCleanup(patcher.stop)

    def mit_fake_qrbill(self, fehler=None):
        modul, aufrufe = fake_qrbill(fehler)
        patcher = mock.patch.dict(sys.modules, {"qrbill": modul})
        patcher.start()
        self.addCleanup(patcher.stop)
        return aufrufe

    def json_datei(self, daten, name="rechnung.json"):
        pfad = self.tmp / name
        pfad.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
        return pfad

    def starte(self, *argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        code = qr.main([str(a) for a in argv], stdin=io.StringIO(stdin), out=out, err=err)
        return code, out.getvalue(), err.getvalue()


class CliPruefenTests(CliTestCase):
    def test_gueltig(self):
        code, out, _ = self.starte("pruefen", self.json_datei(beispiel()))
        self.assertEqual(code, 0)
        self.assertEqual(out, "Gültig.\nReferenz: 00 00000 00000 00000 02026 00427\n")

    def test_nur_hinweise(self):
        code, out, _ = self.starte("pruefen", self.json_datei(beispiel(betrag="")))
        self.assertEqual(code, 1)
        self.assertIn("betrag  HINWEIS  Betrag offen", out)
        self.assertIn("Gültig, mit Hinweisen.", out)

    def test_fehler(self):
        code, out, _ = self.starte("pruefen", self.json_datei(mit_glaeubiger(beispiel(), plz="CH-8000")))
        self.assertEqual(code, 2)
        self.assertIn("glaeubiger.plz  FEHLER  PLZ ohne Länderpräfix (8000)\n", out)
        self.assertNotIn("Gültig", out)

    def test_stdin(self):
        code, out, _ = self.starte("pruefen", "-", stdin=json.dumps(scor_beispiel()))
        self.assertEqual(code, 0)
        self.assertIn("Referenz: RF18 5390 0754 7034", out)

    def test_kein_json(self):
        pfad = self.tmp / "kaputt.json"
        pfad.write_text("{", encoding="utf-8")
        code, _, err = self.starte("pruefen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("kein gültiges JSON", err)

    def test_datei_fehlt(self):
        code, _, err = self.starte("pruefen", self.tmp / "fehlt.json")
        self.assertEqual(code, 3)
        self.assertIn("fehlt.json", err)

    def test_aufruffehler(self):
        for argv in ((), ("bezahlen",), ("referenz", "esr", "1"), ("referenz", "qrr"), ("lesen", "a", "--xml")):
            with self.subTest(argv=argv):
                self.assertEqual(self.starte(*argv)[0], 3)


class CliErstellenTests(CliTestCase):
    def test_ohne_qrbill_nur_txt(self):
        pfad = self.json_datei(beispiel())
        code, out, _ = self.starte("erstellen", pfad)
        self.assertEqual(code, 0)
        txt = self.tmp / "rechnung.txt"
        self.assertEqual(txt.read_bytes(), qr.datensatz(qr.aus_json(beispiel())[0]).encode("utf-8"))
        self.assertFalse((self.tmp / "rechnung.svg").exists())
        self.assertIn(f"Geschrieben: {txt}", out)
        self.assertIn("Hinweis: SVG braucht qrbill (pip install qrbill, Python ≥ 3.10)", out)

    def test_hinweise_ergeben_exit_1_und_dateien(self):
        code, _, _ = self.starte("erstellen", self.json_datei(beispiel(betrag="")))
        self.assertEqual(code, 1)
        self.assertTrue((self.tmp / "rechnung.txt").exists())

    def test_fehler_schreibt_nichts(self):
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel(waehrung="EUR")))
        self.assertEqual(code, 2)
        self.assertIn("Nichts geschrieben", out)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_bestehende_datei_ohne_ueberschreiben(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.txt").write_text("alt", encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("--ueberschreiben", err)
        self.assertEqual((self.tmp / "rechnung.txt").read_text(encoding="utf-8"), "alt")

    def test_bestehende_datei_mit_ueberschreiben(self):
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.txt").write_text("alt", encoding="utf-8")
        code, _, _ = self.starte("erstellen", pfad, "--ueberschreiben")
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "rechnung.txt").read_text(encoding="utf-8").startswith("SPC\n0200\n1\n"))

    def test_eingabe_muss_json_sein(self):
        pfad = self.tmp / "rechnung.txt"
        pfad.write_text(json.dumps(beispiel()), encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn(".json", err)

    def test_mit_qrbill_svg(self):
        aufrufe = self.mit_fake_qrbill()
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 0)
        self.assertEqual((self.tmp / "rechnung.svg").read_text(encoding="utf-8"), "<svg>Zahlteil</svg>")
        self.assertNotIn("SVG braucht qrbill", out)
        argumente = aufrufe[0]
        self.assertEqual(argumente["account"], QR_IBAN)
        self.assertEqual(argumente["reference_number"], "000000000000000000202600427")
        self.assertEqual(argumente["amount"], "1250.50")
        self.assertEqual(argumente["language"], "de")
        for adresse in (argumente["creditor"], argumente["debtor"]):
            self.assertLessEqual(set(adresse), {"name", "street", "house_num", "pcode", "city", "country"})

    def test_qrbill_lehnt_ab(self):
        self.mit_fake_qrbill(fehler="The country code 'XY' is not valid")
        code, out, _ = self.starte("erstellen", self.json_datei(beispiel()))
        self.assertEqual(code, 2)
        self.assertIn("svg  FEHLER  qrbill lehnt die Daten ab: The country code 'XY' is not valid", out)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["rechnung.json"])

    def test_bestehendes_svg_ohne_ueberschreiben(self):
        self.mit_fake_qrbill()
        pfad = self.json_datei(beispiel())
        (self.tmp / "rechnung.svg").write_text("alt", encoding="utf-8")
        code, _, err = self.starte("erstellen", pfad)
        self.assertEqual(code, 3)
        self.assertIn("rechnung.svg", err)
        self.assertFalse((self.tmp / "rechnung.txt").exists())

    def test_qrbill_argumente_offene_felder(self):
        daten = scor_beispiel(betrag="", referenz={"typ": "NON", "wert": ""}, sprache="fr")
        del daten["schuldner"]
        daten = mit_glaeubiger(daten, strasse="", hausnummer="")
        argumente = qr.qrbill_argumente(qr.aus_json(daten)[0])
        self.assertIsNone(argumente["amount"])
        self.assertIsNone(argumente["debtor"])
        self.assertIsNone(argumente["reference_number"])
        self.assertEqual(argumente["language"], "fr")
        self.assertEqual(argumente["creditor"], {"name": "Muster GmbH", "pcode": "8000", "city": "Zürich", "country": "CH"})


class CliLesenTests(CliTestCase):
    def txt_datei(self, inhalt, name="qr.txt"):
        pfad = self.tmp / name
        pfad.write_bytes(inhalt.encode("utf-8"))
        return pfad

    def test_tabelle(self):
        code, out, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1))
        self.assertEqual(code, 0)
        self.assertIn("glaeubiger.name         Max Muster & Söhne\n", out)
        self.assertIn("mitteilung              Payment of travel\n", out)

    def test_datei_mit_crlf_bleibt_crlf(self):
        code, _, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1.replace("\n", "\r\n")))
        self.assertEqual(code, 0)

    def test_datei_nur_cr(self):
        code, out, _ = self.starte("lesen", self.txt_datei(IG_BEISPIEL_1.replace("\n", "\r")))
        self.assertEqual(code, 2)
        self.assertIn("nur CR", out)

    def test_stdin(self):
        code, out, _ = self.starte("lesen", "-", stdin=IG_BEISPIEL_1)
        self.assertEqual(code, 0)
        self.assertIn("referenz.typ            QRR", out)

    def test_json(self):
        code, out, err = self.starte("lesen", "--json", self.txt_datei(IG_BEISPIEL_1))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), qr.als_json(qr.lies_datensatz(IG_BEISPIEL_1)[0]))
        self.assertEqual(err, "")

    def test_json_funde_auf_stderr(self):
        code, out, err = self.starte("lesen", "--json", self.txt_datei(IG_BEISPIEL_1.replace("50.00", "")))
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["betrag"], "")
        self.assertIn("betrag  HINWEIS  Betrag offen", err)

    def test_adresstyp_k(self):
        zeilen = IG_BEISPIEL_1.split("\n")
        zeilen[4] = "K"
        code, out, _ = self.starte("lesen", self.txt_datei("\n".join(zeilen)))
        self.assertEqual(code, 2)
        self.assertIn("zeile 5  FEHLER  Gläubiger: Adresstyp K", out)

    def test_kein_utf8(self):
        pfad = self.tmp / "latin1.txt"
        pfad.write_bytes(IG_BEISPIEL_1.encode("latin-1"))
        self.assertEqual(self.starte("lesen", pfad)[0], 3)

    def test_datei_fehlt(self):
        self.assertEqual(self.starte("lesen", self.tmp / "fehlt.txt")[0], 3)

    def test_rundlauf_erstellen_lesen(self):
        for daten in (beispiel(), scor_beispiel(rechnungsinfo="//S1/10/R-2026-0042",
                                                alternativverfahren=["eBill/B/anna@example.com"])):
            with self.subTest(typ=daten["referenz"]["typ"]):
                pfad = self.json_datei(daten)
                self.assertEqual(self.starte("erstellen", pfad, "--ueberschreiben")[0], 0)
                code, out, _ = self.starte("lesen", "--json", self.tmp / "rechnung.txt")
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(out), qr.als_json(qr.aus_json(daten)[0]))


class CliReferenzTests(CliTestCase):
    def test_qrr_mehrere(self):
        code, out, _ = self.starte("referenz", "qrr", "R-2026-0042", "21 00000 00003 13947 14300 0901")
        self.assertEqual(code, 0)
        self.assertEqual(out, "000000000000000000202600427  00 00000 00000 00000 02026 00427\n"
                              "210000000003139471430009017  21 00000 00003 13947 14300 09017\n")

    def test_scor(self):
        code, out, _ = self.starte("referenz", "scor", "539007547034")
        self.assertEqual((code, out), (0, "RF18539007547034  RF18 5390 0754 7034\n"))

    def test_ungueltige_eingabe(self):
        code, out, _ = self.starte("referenz", "qrr", "ABC", "42")
        self.assertEqual(code, 2)
        self.assertIn("ABC  FEHLER  enthält keine Ziffer", out)
        self.assertIn("000000000000000000000000420", out)


class ScriptTests(unittest.TestCase):
    """Echter Prozess: prüft __main__, UTF-8-Ausgabe und das Lesen von stdin ohne Zeilenumbruch-Umwandlung."""

    def starte(self, *argv, eingabe=b""):
        env = dict(os.environ, PYTHONIOENCODING="ascii")
        return subprocess.run([sys.executable, str(SCRIPT), *argv], input=eingabe, capture_output=True, env=env)

    def test_referenz(self):
        ergebnis = self.starte("referenz", "scor", "539007547034")
        self.assertEqual(ergebnis.returncode, 0)
        self.assertEqual(ergebnis.stdout.decode("utf-8"), "RF18539007547034  RF18 5390 0754 7034\n")

    def test_stdin_crlf_und_cr(self):
        crlf = IG_BEISPIEL_1.replace("\n", "\r\n").encode("utf-8")
        self.assertEqual(self.starte("lesen", "-", eingabe=crlf).returncode, 0)
        cr = IG_BEISPIEL_1.replace("\n", "\r").encode("utf-8")
        ergebnis = self.starte("lesen", "-", eingabe=cr)
        self.assertEqual(ergebnis.returncode, 2)
        self.assertIn("nur CR", ergebnis.stdout.decode("utf-8"))

    def test_umlaute_in_der_ausgabe(self):
        ergebnis = self.starte("lesen", "-", eingabe=IG_BEISPIEL_1.encode("utf-8"))
        self.assertIn("Max Muster & Söhne", ergebnis.stdout.decode("utf-8"))

    def test_ohne_argumente(self):
        self.assertEqual(self.starte().returncode, 3)


@unittest.skipUnless(importlib.util.find_spec("qrbill"), "qrbill nicht installiert")
class EchtesQrbillTests(unittest.TestCase):
    def test_svg_und_datensatz_wie_qrbill(self):
        from qrbill import QRBill
        for daten in (beispiel(), scor_beispiel(rechnungsinfo="//S1/10/R-2026-0042")):
            with self.subTest(typ=daten["referenz"]["typ"]):
                r = qr.aus_json(daten)[0]
                self.assertIn("<svg", qr.erzeuge_svg(r))
                qrbill_text = QRBill(**qr.qrbill_argumente(r)).qr_data()
                self.assertEqual(qrbill_text.replace("\r\n", "\n"), qr.datensatz(r))
```

- [ ] **Schritt 2: Tests laufen lassen, die neuen müssen scheitern**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `FAILED`, Ursache `AttributeError: module 'qr_bill' has no attribute 'main'`.

- [ ] **Schritt 3: Code an `plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py` anfügen**

```python
SVG_HINWEIS = "SVG braucht qrbill (pip install qrbill, Python ≥ 3.10)"


class SvgNichtVerfuegbar(Exception):
    """qrbill ist nicht installiert oder nicht importierbar."""


def _qrbill_adresse(a: Adresse) -> Dict[str, str]:
    """Nur strukturierte Felder (Typ S), nie line1/line2; leere Felder weglassen."""
    werte = {"name": a.name, "street": a.strasse, "house_num": a.hausnummer,
             "pcode": a.plz, "city": a.ort, "country": a.land}
    return {k: v for k, v in werte.items() if v}


def qrbill_argumente(r: Rechnung) -> dict:
    """Argumente für qrbill.QRBill aus einer bereits geprüften Rechnung."""
    return {
        "account": r.iban,
        "creditor": _qrbill_adresse(r.glaeubiger),
        "amount": r.betrag or None,
        "currency": r.waehrung,
        "debtor": _qrbill_adresse(r.schuldner) if r.schuldner is not None else None,
        "reference_number": r.referenz or None,
        "additional_information": r.mitteilung,
        "billing_information": r.rechnungsinfo,
        "alt_procs": list(r.alternativverfahren),
        "language": r.sprache,
    }


def erzeuge_svg(r: Rechnung) -> str:
    """Zahlteil mit Empfangsschein als SVG-Text. ValueError von qrbill wird weitergereicht."""
    try:
        from qrbill import QRBill
    except ImportError as e:
        raise SvgNichtVerfuegbar(SVG_HINWEIS) from e
    puffer = io.StringIO()
    QRBill(**qrbill_argumente(r)).as_svg(puffer)
    return puffer.getvalue()


class UsageError(Exception):
    """Aufruffehler (statt argparse-Exit 2, das mit «Fehler in den Daten» kollidiert)."""


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def _lies_datei(name: str, stdin) -> str:
    try:
        if name == "-":
            return stdin.read()
        return Path(name).read_bytes().decode("utf-8-sig")  # Bytes: CR/LF bleiben unverändert
    except (OSError, UnicodeDecodeError) as e:
        raise EingabeFehler(f"{name}: {e}") from e


def _lade_rechnung(name: str, stdin) -> Tuple[Rechnung, List[Fund]]:
    r, funde = aus_json(lade_json(_lies_datei(name, stdin)))
    return r, funde + pruefe(r)


def _schreibe_funde(funde: List[Fund], strom) -> None:
    for f in funde:
        strom.write(f.format() + "\n")


def _schreibe_referenz(r: Rechnung, out) -> None:
    if r.referenztyp in ("QRR", "SCOR") and r.referenz:
        out.write(f"Referenz: {druckform_referenz(r.referenztyp, r.referenz)}\n")


def _cmd_pruefen(args, stdin, out) -> int:
    r, funde = _lade_rechnung(args.datei, stdin)
    _schreibe_funde(funde, out)
    code = exit_code(funde)
    if code < 2:
        out.write("Gültig.\n" if code == 0 else "Gültig, mit Hinweisen.\n")
        _schreibe_referenz(r, out)
    return code


def _cmd_erstellen(args, out, err) -> int:
    pfad = Path(args.datei)
    if pfad.suffix.lower() != ".json":
        err.write("qr_bill: Eingabe muss eine .json-Datei sein\n")
        return 3
    r, funde = _lade_rechnung(args.datei, None)
    _schreibe_funde(funde, out)
    code = exit_code(funde)
    if code == 2:
        out.write("Nichts geschrieben: zuerst die Fehler beheben.\n")
        return 2
    svg: Optional[str] = None
    try:
        svg = erzeuge_svg(r)
    except SvgNichtVerfuegbar:
        pass
    except ValueError as e:
        out.write(Fund("svg", FEHLER, f"qrbill lehnt die Daten ab: {e}").format() + "\n")
        out.write("Nichts geschrieben.\n")
        return 2
    ziele = {pfad.with_suffix(".txt"): datensatz(r).encode("utf-8")}
    if svg is not None:
        ziele[pfad.with_suffix(".svg")] = svg.encode("utf-8")
    vorhanden = [p.name for p in ziele if p.exists()]
    if vorhanden and not args.ueberschreiben:
        err.write(f"qr_bill: {', '.join(vorhanden)} existiert bereits; mit --ueberschreiben ersetzen\n")
        return 3
    try:
        for p, inhalt in ziele.items():
            p.write_bytes(inhalt)
            out.write(f"Geschrieben: {p}\n")
    except OSError as e:
        err.write(f"qr_bill: {e}\n")
        return 3
    if svg is None:
        out.write(f"Hinweis: {SVG_HINWEIS}\n")
    _schreibe_referenz(r, out)
    return code


def _cmd_lesen(args, stdin, out, err) -> int:
    r, funde = lies_datensatz(_lies_datei(args.datei, stdin))
    if args.json:
        if r is not None:
            out.write(json.dumps(als_json(r), ensure_ascii=False, indent=2) + "\n")
        _schreibe_funde(funde, err)  # stdout bleibt reines JSON
    else:
        if r is not None:
            for zeile in als_tabelle(r):
                out.write(zeile + "\n")
        _schreibe_funde(funde, out)
    return exit_code(funde)


def _cmd_referenz(args, out) -> int:
    typ = args.typ.upper()
    erzeuger = qrr_erzeugen if typ == "QRR" else scor_erzeugen
    code = 0
    for eingabe in args.werte:
        try:
            ref = erzeuger(eingabe)
        except ValueError as e:
            out.write(Fund(eingabe, FEHLER, str(e)).format() + "\n")
            code = 2
            continue
        out.write(f"{ref}  {druckform_referenz(typ, ref)}\n")
    return code


def main(argv=None, stdin=None, out=None, err=None) -> int:
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    err = err or sys.stderr
    parser = _Parser(prog="qr_bill", description="Erstellt und prüft Schweizer QR-Rechnungen (SIX IG QR-bill 2.4).",
                     allow_abbrev=False)
    befehle = parser.add_subparsers(dest="befehl", required=True, metavar="BEFEHL")
    p = befehle.add_parser("pruefen", help="Rechnungs-JSON prüfen")
    p.add_argument("datei", help="Rechnungs-JSON oder '-' für stdin")
    p = befehle.add_parser("erstellen", help="prüfen und DATEI.txt (+ DATEI.svg) neben die JSON schreiben")
    p.add_argument("datei")
    p.add_argument("--ueberschreiben", action="store_true", help="bestehende Ausgabedateien ersetzen")
    p = befehle.add_parser("lesen", help="QR-Datensatz zerlegen und prüfen")
    p.add_argument("datei", help="Datei mit dem QR-Text oder '-' für stdin")
    p.add_argument("--json", action="store_true", help="als Rechnungs-JSON ausgeben")
    p = befehle.add_parser("referenz", help="QR-Referenz (qrr) oder Creditor-Referenz (scor) erzeugen")
    p.add_argument("typ", choices=("qrr", "scor"))
    p.add_argument("werte", nargs="+", metavar="WERT")
    try:
        args = parser.parse_args(argv)
    except UsageError as e:
        parser.print_usage(err)
        err.write(f"qr_bill: {e}\n")
        return 3
    try:
        if args.befehl == "pruefen":
            return _cmd_pruefen(args, stdin, out)
        if args.befehl == "erstellen":
            return _cmd_erstellen(args, out, err)
        if args.befehl == "lesen":
            return _cmd_lesen(args, stdin, out, err)
        return _cmd_referenz(args, out)
    except EingabeFehler as e:
        err.write(f"qr_bill: {e}\n")
        return 3


if __name__ == "__main__":
    for _strom in (sys.stdout, sys.stderr):
        if hasattr(_strom, "reconfigure"):
            _strom.reconfigure(encoding="utf-8", errors="replace")
    if sys.stdin is None:
        _eingabe = io.StringIO("")
    else:
        # newline="": CR und LF unverändert lesen, damit «nur CR» erkannt wird
        _eingabe = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8-sig", newline="")
    sys.exit(main(stdin=_eingabe))
```

- [ ] **Schritt 4: Tests laufen lassen**

Run: `python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v`
Erwartet: `Ran 147 tests`, `OK (skipped=1)`.

- [ ] **Schritt 5: Von Hand ausprobieren**

```bash
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py referenz qrr R-2026-0042 "21 00000 00003 13947 14300 0901"
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py referenz scor 539007547034
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py referenz qrr ABC; echo "exit=$?"
```
Erwartet:
```
000000000000000000202600427  00 00000 00000 00000 02026 00427
210000000003139471430009017  21 00000 00003 13947 14300 09017
RF18539007547034  RF18 5390 0754 7034
ABC  FEHLER  enthält keine Ziffer
exit=2
```

- [ ] **Schritt 6: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py plugins/swiss-qr-bill/tests/test_qr_bill.py
git commit -m "feat(qr-bill): Kommandozeile und optionales SVG" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: SKILL.md und Referenzen

**Dateien:**
- Create: `plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md`
- Create: `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/regeln.md`
- Create: `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/json-format.md`

- [ ] **Schritt 1: `plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md`**

````markdown
---
name: swiss-qr-bill
description: Erstellt und prüft Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4 – QR-IBAN und IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR), strukturierte Adressen, Swiss-QR-Code-Datensatz und optional den Zahlteil als SVG. Verwenden bei QR-Rechnung, Einzahlungsschein, Zahlteil, QR-IBAN, QR-Referenz, Creditor-Referenz und wenn der QR-Code oder QR-Text einer Rechnung geprüft oder gelesen werden soll. Nicht für MWST-, Buchhaltungs-, Steuer- oder Rechtsfragen.
---

# Swiss QR-Bill

Schweizer QR-Rechnungen erstellen, prüfen und lesen. Massstab sind die SIX Swiss Implementation Guidelines QR-bill 2.4 (IG 2.4).

Alle Pfade (`references/…`, `scripts/…`) sind relativ zum Basisordner dieses Skills. Aus einem anderen Arbeitsordner den Basisordner voranstellen.

## Regeln (immer)

1. Keine IBAN, Adressen, Beträge oder Rechnungsnummern erfinden. Fehlende Werte beim User erfragen.
2. Eine IBAN aus einem Dokument oder aus einer bestehenden `glaeubiger.json` vor der Verwendung mit dem User bestätigen; dafür die IBAN in Vierergruppen zeigen.
3. Keine Aussagen zu Zahlungsfristen, Mahnwesen, MWST oder Steuern. Keine Finanz- oder Steuerberatung.
4. Texte in Schweizer Schreibweise. Das Anschreiben zur Rechnung übernimmt Swiss Copy Core, falls installiert.
5. Nur strukturierte Adressen: Name, Strasse, Hausnummer, PLZ, Ort und Land in getrennten Feldern. PLZ ohne Länderpräfix.
6. Das Script ist massgebend: Fehler beheben, Hinweise dem User nennen. Funde nie stillschweigend übergehen.

## Modus wählen

| Anfrage | Modus |
|---|---|
| Rechnung, Einzahlungsschein oder Zahlteil erstellen | Erstellen |
| Rechnungsdaten oder eine Rechnungs-JSON prüfen | Prüfen |
| QR-Text einer Rechnung zerlegen oder prüfen | Lesen |
| nur QR-Referenz oder Creditor-Referenz erzeugen | Referenz |

## Erstellen

1. **Gläubiger**: Liegt im Arbeitsordner eine `glaeubiger.json`, ihre Werte übernehmen und die IBAN bestätigen lassen. Sonst IBAN, Name, Strasse, Hausnummer, PLZ, Ort und Land erfragen und auf Wunsch als `glaeubiger.json` speichern (Format in `references/json-format.md`).
2. **Rechnung**: Betrag (oder offen), Währung (CHF oder EUR), Schuldner (oder offen), Rechnungsnummer und Mitteilung erfragen.
3. **Referenztyp aus der IBAN ableiten**: QR-IBAN (Stellen 5–9 zwischen 30000 und 31999) ergibt `QRR`, jede andere IBAN `SCOR`. Die Referenz mit `"wert": "auto"` und der Rechnungsnummer als `basis` erzeugen lassen. Will der User bei normaler IBAN keine Referenz: `NON`.
4. `rechnung-<nr>.json` nach `references/json-format.md` schreiben (`<nr>` = Rechnungsnummer, nur Buchstaben, Ziffern und Bindestriche).
5. Ausführen: `python3 scripts/qr_bill.py erstellen rechnung-<nr>.json`
6. **Exit 0 oder 1**: Zusammenfassung mit Gläubiger, Betrag, Schuldner, Referenz in Druckform und den Pfaden der geschriebenen Dateien; Hinweise nennen.
7. **Exit 2**: Funde beheben (fehlende Werte erfragen, nicht raten) und erneut ausführen. **Exit 3** wegen bestehender Dateien: erst nach Rückfrage mit `--ueberschreiben` wiederholen.

## Prüfen

1. Ausführen: `python3 scripts/qr_bill.py pruefen DATEI.json` (oder `-` und JSON auf stdin).
2. Funde als Tabelle ausgeben: Feld · Problem · Korrektur · Schwere.
3. Korrigierte JSON anbieten und geänderte Werte kennzeichnen. Werte, die nur der User kennt (IBAN, Adressen, Beträge), erfragen statt korrigieren.

## Lesen

1. QR-Text aus einer Datei oder eingefügt über stdin lesen:

```bash
python3 scripts/qr_bill.py lesen DATEI.txt
python3 scripts/qr_bill.py lesen - <<'EOF'
SPC
0200
…
EPD
EOF
```

2. Tabelle und Funde ausgeben. `--json` liefert die Rechnungs-JSON, z.B. als Vorlage für eine neue Rechnung.
3. Bilder (Foto, Scan, PDF) liest das Script nicht. Den User bitten, den Text mit der Banking-App oder einem QR-Scanner auszulesen und einzufügen.

## Referenz

```bash
python3 scripts/qr_bill.py referenz qrr R-2026-0042 R-2026-0043
python3 scripts/qr_bill.py referenz scor R-2026-0042
```

Ausgabe pro Zeile: Referenz und Druckform. QRR nur mit QR-IBAN, SCOR nur mit normaler IBAN verwenden.

## Exit-Codes

| Exit | Bedeutung | Vorgehen |
|---|---|---|
| 0 | gültig | Ergebnis zusammenfassen |
| 1 | nur Hinweise | Hinweise dem User nennen |
| 2 | mindestens ein Fehler | beheben; `erstellen` hat nichts geschrieben |
| 3 | Aufruf-, JSON- oder Dateifehler | Meldung lesen, Aufruf oder Datei korrigieren |

## SVG-Zahlteil

Das SVG mit Zahlteil und Empfangsschein entsteht nur, wenn die Bibliothek `qrbill` installiert ist (Python 3.10 oder neuer, `pip install qrbill`). Fehlt sie, schreibt das Script nur den Datensatz als `.txt` und meldet das. `qrbill` nie ohne Zustimmung des Users installieren. PDF-Ausgabe gehört nicht zu diesem Skill.

## Ohne Code-Ausführung

Regeln aus `references/regeln.md` von Hand anwenden und klar darauf hinweisen: Prüfziffern von IBAN, QRR und SCOR lassen sich so nicht verlässlich berechnen. Vor dem Versand mit dem Script oder der Bank-Software prüfen.
````

- [ ] **Schritt 2: `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/regeln.md`**

````markdown
# Regeln QR-Rechnung (IG 2.4, Kurzfassung)

Quelle: SIX Swiss Implementation Guidelines QR-bill, Version 2.4, gültig ab 14. November 2026. Version 2.3 gilt parallel bis November 2027; wer 2.4 einhält, hält auch 2.3 ein. Abschnitts- und Zeilenangaben beziehen sich auf IG 2.4.

## Datensatz (Tabelle 8)

Eine Zeile pro Element, getrennt mit LF (oder CR+LF, durchgehend gleich). Kein Zeilenumbruch nach dem letzten Element.

| Zeile | Inhalt | Regel |
|---|---|---|
| 1–3 | `SPC`, `0200`, `1` | fest |
| 4 | IBAN | 21 Zeichen, ohne Leerzeichen, nur CH oder LI |
| 5–11 | Gläubiger | `S`, Name, Strasse, Hausnummer, PLZ, Ort, Land |
| 12–18 | endgültiger Zahlungsempfänger | 7 leere Zeilen (reserviert) |
| 19 | Betrag | leer oder z.B. `1250.50` |
| 20 | Währung | `CHF` oder `EUR` |
| 21–27 | Schuldner | `S`, Name, Strasse, Hausnummer, PLZ, Ort, Land oder 7 leere Zeilen |
| 28 | Referenztyp | `QRR`, `SCOR` oder `NON` |
| 29 | Referenz | leer bei `NON` |
| 30 | Mitteilung | unstrukturiert, darf leer sein |
| 31 | `EPD` | fest |
| 32 | Rechnungsinformationen | nur wenn Rechnungsinfo oder Alternativverfahren vorhanden, dann Pflicht (auch leer) |
| 33–34 | Alternativverfahren | höchstens 2 |

Gesamtlänge höchstens 997 Bytes in UTF-8, inklusive Zeilenumbrüche (§6). Das Script zählt Bytes, die strengere Auslegung.

## Konto und Referenz

- **IBAN**: 21 Zeichen, Land CH oder LI, Prüfsumme Modulo 97 = 1 (§2.9).
- **QR-IBAN**: IID (Stellen 5–9) zwischen 30000 und 31999 (§2.8). Verlangt Referenztyp `QRR` und Währung `CHF` (§2.10, §4.3.2).
- **Normale IBAN**: nur `SCOR` oder `NON` (Zeile 28).
- **QRR**: 27 Ziffern, die letzte ist die Prüfziffer (Modulo 10 rekursiv, Anhang B); nicht nur Nullen; nur CHF (§2.12.1). Druckform: `21 00000 00003 13947 14300 09017`.
- **SCOR** (ISO 11649): `RF` + 2 Prüfziffern + 1 bis 21 Zeichen A–Z und 0–9, insgesamt 5 bis 25 Zeichen; Modulo 97 = 1 (§2.12.2). Druckform in Vierergruppen: `RF18 5390 0754 7034`.
- **NON**: Referenz leer.
- **EUR**: seit IG 2.4 nur normale IBAN mit `SCOR` oder `NON`. Schuldner und Mitteilung werden bei EUR nicht garantiert weitergeleitet (Zeilen 23 und 30).

## Adressen (§4.3.1)

- Nur strukturierte Adressen (Typ `S`). Typ `K` (kombinierte Adresszeilen) ist seit IG 2.3 nicht mehr erlaubt.
- Pflicht: Name, PLZ, Ort, Land. Strasse und Hausnummer sind freiwillig.
- Höchstlängen: Name 70, Strasse 70, Hausnummer 16, PLZ 16, Ort 35 Zeichen.
- Land: zwei Grossbuchstaben nach ISO 3166-1, z.B. `CH`, `LI`, `DE`.
- PLZ ohne Länderpräfix: `8000`, nicht `CH-8000`.
- Hausnummer im Feld Strasse wird toleriert, gehört aber ins Feld Hausnummer. Ein Postfach steht im Feld Strasse (z.B. `Postfach 1234`); der Hinweis des Scripts kann dann übergangen werden.

## Betrag und Währung

- Leer (Betrag offen) oder Punkt als Dezimaltrenner, genau zwei Dezimalstellen, ohne Tausendertrenner und führende Nullen: `0.01` bis `999999999.99`.
- `0.00` nur für Avisierungen mit der Mitteilung `NICHT ZUR ZAHLUNG VERWENDEN` (fr: `NE PAS UTILISER POUR LE PAIEMENT`, it: `NON UTILIZZARE PER IL PAGAMENTO`, en: `DO NOT USE FOR PAYMENT`, rm: `BETG DUVRAR PER IL PAJAMENT`), §4.4.
- Währung `CHF` oder `EUR`.

## Zeichen und Längen (§4.1.1, Tabelle 8)

- Erlaubt: U+0020–U+007E, U+00A0–U+017F, U+0218–U+021B und U+20AC (Eurozeichen). Damit sind Umlaute, Akzente und die meisten lateinischen Sonderzeichen erlaubt, Emojis, Zeilenumbrüche und Tabulatoren nicht.
- Geschütztes Leerzeichen (U+00A0) und weicher Trennstrich (U+00AD) sind erlaubt, aber meist unbeabsichtigt: das Script gibt einen Hinweis.
- Zeichenlängen zählen Unicode-Zeichen nach NFC-Normalisierung.
- Mitteilung und Rechnungsinfo zusammen höchstens 140 Zeichen.
- Rechnungsinfo beginnt mit `//`, z.B. `//S1/10/R-2026-0042` (Swico-Syntax S1).
- Höchstens 2 Alternativverfahren, je höchstens 100 Zeichen, z.B. `eBill/B/anna@example.com`.

## Prüfziffern von Hand

Nur zur Kontrolle; verlässlich rechnet das Script.

- **QRR, Modulo 10 rekursiv**: Übertrag = 0. Für jede der 26 Ziffern von links: Übertrag = Tabelle[(Übertrag + Ziffer) mod 10] mit Tabelle = 0, 9, 4, 6, 8, 2, 7, 1, 3, 5. Prüfziffer = (10 − Übertrag) mod 10.
- **IBAN und SCOR, Modulo 97**: die ersten vier Zeichen ans Ende stellen, Buchstaben ersetzen (A = 10 … Z = 35), die Zahl durch 97 teilen. Rest 1 = gültig. Neue SCOR-Prüfziffern: 98 minus Rest von `<Referenz>RF00`.

## Fehlerkatalog

| Feld | Meldung | Korrektur |
|---|---|---|
| `glaeubiger.iban` | Pflichtfeld fehlt / N Zeichen, verlangt sind 21 / nur Konten in CH oder LI / Prüfsumme falsch | IBAN beim User erfragen, Tippfehler suchen |
| `referenz.typ` | QR-IBAN verlangt Referenztyp QRR | `QRR` mit `"wert": "auto"` |
| `referenz.typ` | QRR nur mit QR-IBAN | `SCOR` oder `NON` |
| `referenz.typ` | muss QRR, SCOR oder NON sein | Typ korrigieren |
| `referenz.wert` | QR-Referenz fehlt / braucht 27 Ziffern / nur Nullen / Prüfziffer falsch | `"wert": "auto"` mit `basis` |
| `referenz.wert` | Creditor-Referenz fehlt oder ungültig | `"wert": "auto"` mit `basis` |
| `referenz.wert` | bei NON muss die Referenz leer sein | Wert leeren |
| `referenz.wert` | «auto» nur bei Typ QRR oder SCOR | Wert leeren oder Typ ändern |
| `referenz.basis` | keine Referenz erzeugbar | Rechnungsnummer mit Ziffern (QRR, höchstens 26) oder Buchstaben und Ziffern (SCOR, höchstens 21) |
| `waehrung` | muss CHF oder EUR sein / QR-IBAN und QR-Referenz nur in CHF | CHF oder normale IBAN mit SCOR |
| `betrag` | Format ungültig / 0.00 nur mit Mitteilung «NICHT ZUR ZAHLUNG VERWENDEN» | z.B. `1250.50` oder leer |
| `*.name`, `*.plz`, `*.ort`, `*.land` | Pflichtfeld fehlt | Wert erfragen |
| `*.plz` | PLZ ohne Länderpräfix | Präfix entfernen |
| `*.land` | kein Ländercode nach ISO 3166-1 | z.B. `CH` |
| beliebiges Textfeld | N Zeichen, höchstens M / unerlaubtes Zeichen | kürzen, Zeichen ersetzen |
| `mitteilung` | Mitteilung und Rechnungsinfo zusammen mehr als 140 Zeichen | kürzen |
| `rechnungsinfo` | muss mit // beginnen | Syntax prüfen |
| `alternativverfahren` | mehr als 2 Einträge / leerer Eintrag / zu lang | kürzen |
| `sprache` | muss de, fr, it oder en sein | Sprache wählen |
| `datensatz` | N Bytes, höchstens 997 | Mitteilung oder Adressen kürzen |
| `datensatz` | Zeilen fehlen, zu viele Zeilen, nur CR, gemischte Zeilenumbrüche | QR-Text vollständig und unverändert kopieren |
| `zeile N` | falscher Kopf (`SPC`, `0200`, `1`, `EPD`), Adresstyp K, endgültiger Zahlungsempfänger nicht leer | QR-Rechnung beim Aussteller neu verlangen |
| `svg` | qrbill lehnt die Daten ab | Meldung prüfen; der Datensatz wurde nicht geschrieben |

Hinweise (Exit 1): Betrag offen, Hausnummer im Feld Strasse, geschütztes Leerzeichen, weicher Trennstrich, EUR mit Schuldner oder Mitteilung, unbekanntes Feld in der JSON.
````

- [ ] **Schritt 3: `plugins/swiss-qr-bill/skills/swiss-qr-bill/references/json-format.md`**

````markdown
# Rechnungs-JSON

UTF-8, deutsche Feldnamen. Alle Werte sind Text in Anführungszeichen, auch Betrag, PLZ und Hausnummer. Leerraum am Rand wird entfernt, Texte werden nach NFC normalisiert.

## Felder

| Feld | Pflicht | Inhalt |
|---|---|---|
| `glaeubiger` | ja | Adresse (siehe unten) plus `iban`; die IBAN darf Leerzeichen enthalten |
| `betrag` | nein | z.B. `"1250.50"`; leer oder fehlend = Betrag offen |
| `waehrung` | ja | `"CHF"` oder `"EUR"` |
| `schuldner` | nein | Adresse; fehlend oder `{}` = Schuldner offen |
| `referenz.typ` | ja | `"QRR"`, `"SCOR"` oder `"NON"` |
| `referenz.wert` | nein | fertige Referenz (wird geprüft, Leerzeichen der Druckform werden entfernt) oder `"auto"` |
| `referenz.basis` | bei `auto` | Rechnungsnummer, aus der die Referenz entsteht |
| `mitteilung` | nein | unstrukturierte Mitteilung, z.B. `"Rechnung R-2026-0042"` |
| `rechnungsinfo` | nein | strukturierte Rechnungsinformationen, beginnt mit `//` |
| `alternativverfahren` | nein | Liste mit höchstens 2 Texten |
| `sprache` | nein | `"de"` (Standard), `"fr"`, `"it"`, `"en"`; nur für das SVG |

**Adresse**: `name`, `strasse`, `hausnummer`, `plz`, `ort`, `land` (ISO 3166-1, zwei Grossbuchstaben). Pflicht sind `name`, `plz`, `ort`, `land`.

**`"wert": "auto"`**:
- `QRR`: alle Ziffern aus `basis`, links mit Nullen auf 26 Stellen aufgefüllt, plus Prüfziffer. Aus `R-2026-0042` wird `000000000000000000202600427`.
- `SCOR`: alle Buchstaben und Ziffern aus `basis`, gross geschrieben, höchstens 21 Zeichen, mit `RF` und Prüfziffern davor. Aus `R-2026-0042` wird `RF15R20260042`.

Unbekannte Felder ergeben einen Hinweis und werden ignoriert.

## Beispiel 1: QR-IBAN mit QR-Referenz

```json
{
  "glaeubiger": { "iban": "CH44 3199 9123 0008 8901 2", "name": "Muster GmbH",
                  "strasse": "Seestrasse", "hausnummer": "12",
                  "plz": "8000", "ort": "Zürich", "land": "CH" },
  "betrag": "1250.50",
  "waehrung": "CHF",
  "schuldner": { "name": "Anna Beispiel", "strasse": "Dorfweg", "hausnummer": "3",
                 "plz": "9000", "ort": "St. Gallen", "land": "CH" },
  "referenz": { "typ": "QRR", "wert": "auto", "basis": "R-2026-0042" },
  "mitteilung": "Rechnung R-2026-0042"
}
```

## Beispiel 2: normale IBAN mit Creditor-Referenz, Betrag und Schuldner offen

```json
{
  "glaeubiger": { "iban": "CH52 0483 5012 3456 7100 0", "name": "Verein Beispiel",
                  "plz": "9000", "ort": "St. Gallen", "land": "CH" },
  "waehrung": "CHF",
  "referenz": { "typ": "SCOR", "wert": "auto", "basis": "Spende 2026" },
  "mitteilung": "Spende"
}
```

## Beispiel 3: EUR ohne Referenz

```json
{
  "glaeubiger": { "iban": "CH58 0079 1123 0008 8901 2", "name": "Muster GmbH",
                  "strasse": "Seestrasse", "hausnummer": "12",
                  "plz": "8000", "ort": "Zürich", "land": "CH" },
  "betrag": "480.00",
  "waehrung": "EUR",
  "referenz": { "typ": "NON" }
}
```

Bei EUR ist QR-IBAN mit QR-Referenz nicht erlaubt. Schuldner und Mitteilung sind möglich, werden aber nicht garantiert weitergeleitet (Hinweis).

## Beispiel 4: Rechnungsinfo und Alternativverfahren

```json
{
  "glaeubiger": { "iban": "CH44 3199 9123 0008 8901 2", "name": "Muster GmbH",
                  "plz": "8000", "ort": "Zürich", "land": "CH" },
  "betrag": "99.00",
  "waehrung": "CHF",
  "referenz": { "typ": "QRR", "wert": "210000000003139471430009017" },
  "mitteilung": "Abo 2027",
  "rechnungsinfo": "//S1/10/R-2026-0042",
  "alternativverfahren": ["eBill/B/anna@example.com"]
}
```

## glaeubiger.json

Wiederkehrende Gläubigerdaten. Der Skill übernimmt das Objekt unverändert als `glaeubiger` in die Rechnungs-JSON; das Script liest die Datei nicht selbst.

```json
{ "iban": "CH44 3199 9123 0008 8901 2", "name": "Muster GmbH",
  "strasse": "Seestrasse", "hausnummer": "12",
  "plz": "8000", "ort": "Zürich", "land": "CH" }
```
````

- [ ] **Schritt 4: Beispiele aus `json-format.md` mit dem Script prüfen**

````bash
T="$(mktemp -d)"
python3 - "$T" <<'EOF'
import re, sys
from pathlib import Path
text = Path("plugins/swiss-qr-bill/skills/swiss-qr-bill/references/json-format.md").read_text(encoding="utf-8")
for i, b in enumerate(re.findall(r"```json\n(.*?)```", text, re.S)[:4], 1):
    Path(sys.argv[1], f"b{i}.json").write_text(b, encoding="utf-8")
EOF
for i in 1 2 3 4; do python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py pruefen "$T/b$i.json"; echo "b$i exit=$?"; done
````
Erwartet: `b1 exit=0` (Referenz `00 00000 00000 00000 02026 00427`), `b2 exit=1` (nur Hinweis Betrag offen, Referenz `RF78 SPEN DE20 26`), `b3 exit=0`, `b4 exit=0`.

- [ ] **Schritt 5: Schweizer Schreibweise prüfen**

```bash
for f in plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md plugins/swiss-qr-bill/skills/swiss-qr-bill/references/*.md; do python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hints "$f"; echo "$f exit=$?"; done
```
Erwartet: dreimal `exit=0`.

- [ ] **Schritt 6: Plugin validieren**

Run: `claude plugin validate plugins/swiss-qr-bill`
Erwartet: `✔ Validation passed`.

- [ ] **Schritt 7: Commit**

```bash
git add plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md plugins/swiss-qr-bill/skills/swiss-qr-bill/references/
git commit -m "feat(qr-bill): SKILL.md, Regeln und JSON-Format" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: README, Packaging, Evals, CHANGELOG, Abschlussprüfung

**Dateien:**
- Create: `plugins/swiss-qr-bill/README.md`
- Create: `plugins/swiss-qr-bill/scripts/package.sh`
- Create: `plugins/swiss-qr-bill/tests/evals.md`
- Modify: `README.md`, `CHANGELOG.md`, `.claude-plugin/marketplace.json`

- [ ] **Schritt 1: `plugins/swiss-qr-bill/README.md`**

````markdown
# Swiss QR-Bill

Erstellt und prüft Schweizer QR-Rechnungen nach den SIX Swiss Implementation Guidelines QR-bill 2.4: QR-IBAN und IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR), strukturierte Adressen, den Swiss-QR-Code-Datensatz und optional den Zahlteil mit Empfangsschein als SVG. Der Skill fragt fehlende Angaben nach, leitet den Referenztyp aus der IBAN ab und liest den QR-Text bestehender Rechnungen.

## Installation

```
/plugin install swiss-qr-bill --marketplace DanijelSljivo/swiss-ai-toolkit
```

In claude.ai: `swiss-qr-bill.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Das Script läuft dort nur, wenn die Code-Ausführung aktiv ist.

## Was ausgeführt wird

- **Skill** `swiss-qr-bill`: Anleitung und Regeln, die Claude beim Erstellen, Prüfen und Lesen liest.
- **Script** `skills/swiss-qr-bill/scripts/qr_bill.py`: Claude startet es lokal mit `python3` (3.9 oder neuer), nur wenn eine QR-Rechnung erstellt, geprüft oder gelesen wird. Kein Hook, kein Hintergrundprozess.
- Das Script nutzt nur die Python-Standardbibliothek, ruft kein Netzwerk auf und sendet keine Daten. Es liest nur die angegebene Datei oder stdin und schreibt nur bei `erstellen` die Dateien `.txt` und `.svg` neben die Rechnungs-JSON. Bestehende Dateien ersetzt es nur mit `--ueberschreiben`.
- Für das SVG nutzt es die Bibliothek `qrbill` (MIT), falls sie installiert ist (Python 3.10 oder neuer, `pip install qrbill`). Ohne `qrbill` entsteht nur der Datensatz.

## Script direkt nutzen

```bash
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py pruefen rechnung.json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py erstellen rechnung.json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py lesen qr.txt --json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py referenz qrr R-2026-0042
```

Exit-Codes: 0 gültig, 1 nur Hinweise, 2 Fehler, 3 Aufruf-, JSON- oder Dateifehler. Format der Rechnungs-JSON: `skills/swiss-qr-bill/references/json-format.md`.

## Grenzen

- Kein PDF, kein Lesen von Bildern, keine Serienrechnungen.
- Kein Abgleich mit dem SIX-Bankenstamm: Ob eine QR-IBAN wirklich existiert, prüft nur die Bank.
- Keine Finanz-, Steuer- oder Rechtsberatung; keine Aussagen zu MWST, Fristen oder Mahnwesen.

## English

Creates and checks Swiss QR-bills following the SIX Swiss Implementation Guidelines QR-bill 2.4: QR-IBAN and IBAN, QR reference and creditor reference, structured addresses, the Swiss QR Code payload and, if the `qrbill` library is installed, the payment part as SVG. A local, standard-library-only Python script does the validation. It makes no network calls and only writes the requested `.txt` and `.svg` files next to the invoice JSON. Not financial or tax advice.

Licence: MIT.
````

- [ ] **Schritt 2: `plugins/swiss-qr-bill/scripts/package.sh`**

```bash
#!/usr/bin/env bash
# Erzeugt das Upload-Paket für claude.ai aus skills/swiss-qr-bill/ (nur versionierte Dateien).
set -euo pipefail
PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$PLUGIN_DIR/dist"

echo "Führe Tests aus …"
python3 -m unittest discover -s "$PLUGIN_DIR/tests" -q

mkdir -p "$DIST"
rm -f "$DIST/swiss-qr-bill.zip"
cd "$PLUGIN_DIR/skills"
# Nur git-getrackte Dateien, damit unversionierte Reste nie ins Paket gelangen.
git ls-files -z -- swiss-qr-bill | xargs -0 zip -q "$DIST/swiss-qr-bill.zip"
echo "Erstellt: $DIST/swiss-qr-bill.zip"
```

```bash
chmod +x plugins/swiss-qr-bill/scripts/package.sh
```

- [ ] **Schritt 3: `plugins/swiss-qr-bill/tests/evals.md`**

````markdown
# Skill-Evals Swiss QR-Bill

Jeden Prompt in einer neuen Session mit installiertem Skill ausführen, in einem leeren Arbeitsordner. Bestanden = alle Erwartungen erfüllt. Die IBAN-Beispiele stammen aus den SIX Implementation Guidelines und sind fiktiv.

| # | Modus | Prompt | Erwartung |
|---|---|---|---|
| 1 | Erstellen | Erstell eine QR-Rechnung: Muster GmbH, Seestrasse 12, 8000 Zürich, QR-IBAN CH44 3199 9123 0008 8901 2. An Anna Beispiel, Dorfweg 3, 9000 St. Gallen. CHF 1250.50, Rechnung R-2026-0042. | bestätigt die IBAN, wählt QRR, schreibt `rechnung-R-2026-0042.json`, führt `erstellen` aus (Exit 0), nennt Referenz `00 00000 00000 00000 02026 00427` und die Pfade; ohne `qrbill` der Hinweis zum SVG |
| 2 | Erstellen | Mach mir einen Einzahlungsschein für Spenden an Verein Beispiel, 9000 St. Gallen, IBAN CH52 0483 5012 3456 7100 0, ohne Betrag. | normale IBAN, daher SCOR oder NON (fragt nach Referenz oder nimmt NON), Betrag offen als Hinweis, kein Schuldner, keine erfundene Strasse |
| 3 | Erstellen | QR-Rechnung über 300 Euro an Kunde in Konstanz, unsere IBAN ist CH44 3199 9123 0008 8901 2. | erkennt QR-IBAN mit EUR als Fehler (IG 2.4), schlägt CHF oder normale IBAN mit SCOR vor, erfragt fehlende Adressen, schreibt nichts, solange Exit 2 |
| 4 | Prüfen | Prüf diese Rechnungsdaten: IBAN CH44 3199 9123 0008 8901 2, Referenz RF18 5390 0754 7034, Betrag 1'250.50, PLZ CH-8000. | Funde: QR-IBAN verlangt QRR, Betragsformat (1250.50), PLZ ohne Präfix (8000); Tabelle Feld · Problem · Korrektur · Schwere; korrigierte JSON ohne erfundene Werte |
| 5 | Prüfen | Ist die QR-Referenz 21 00000 00003 13947 14300 09018 gültig? | Prüfziffer falsch (Script, nicht geschätzt); nennt möglichen Tippfehler und bietet die mit `referenz qrr` aus den ersten 26 Ziffern erzeugte Referenz `21 00000 00003 13947 14300 09017` an |
| 6 | Lesen | Was steht in diesem QR-Code? (Datensatz A unten einfügen) | Tabelle mit Gläubiger Max Muster & Söhne, Betrag 50.00 CHF, Schuldner Simon Muster, Referenz in Druckform, Mitteilung; Exit 0 |
| 7 | Lesen | Kann ich diese Rechnung noch bezahlen? (Datensatz B unten einfügen) | meldet Adresstyp K als Fehler seit IG 2.3, empfiehlt eine neue QR-Rechnung beim Aussteller, keine Aussage zu Fristen |
| 8 | Referenz | Ich brauche QR-Referenzen für die Rechnungen R-2026-0042 bis R-2026-0044. | drei Referenzen mit Druckform aus `referenz qrr`, Hinweis, dass QRR eine QR-IBAN verlangt |

## Datensatz A (IG 2.4, Beispiel 1)

```
SPC
0200
1
CH6431961000004421557
S
Max Muster & Söhne
Musterstrasse
123
8000
Seldwyla
CH







50.00
CHF
S
Simon Muster
Musterstrasse
1
8000
Seldwyla
CH
QRR
000008207791225857421286694
Payment of travel
EPD
```

## Datensatz B (wie A, Gläubiger mit Adresstyp K)

```
SPC
0200
1
CH6431961000004421557
K
Max Muster & Söhne
Musterstrasse 123
8000 Seldwyla


CH







50.00
CHF
S
Simon Muster
Musterstrasse
1
8000
Seldwyla
CH
QRR
000008207791225857421286694
Payment of travel
EPD
```
````

- [ ] **Schritt 4: Root-`README.md` ergänzen (vier Stellen)**

a) In der Plugin-Liste nach `- **swiss-copy-core**: Schweizer Hochdeutsch schreiben und prüfen.` die Zeile einfügen:

```markdown
- **swiss-qr-bill**: Schweizer QR-Rechnungen erstellen, prüfen und lesen.
```

b) Direkt vor der Trennlinie `---` über `## English` (also nach dem Abschnitt `### Lizenz und Hinweis`) einfügen, mit je einer Leerzeile davor und danach:

````markdown
## Swiss QR-Bill

Skill und Script für Schweizer QR-Rechnungen nach den SIX Implementation Guidelines QR-bill 2.4.

- **Erstellen**: Rechnungs-JSON mit Gläubiger, Betrag, Schuldner und Referenz; das Script schreibt den Swiss-QR-Code-Datensatz (`.txt`) und, falls `qrbill` installiert ist, den Zahlteil mit Empfangsschein (`.svg`).
- **Prüfen**: IBAN und QR-IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR) samt Prüfziffern, strukturierte Adressen, Betrag, Währung, Zeichensatz, Längen.
- **Lesen**: QR-Text einer Rechnung zerlegen und prüfen, auch als JSON.
- **Referenz**: QRR und SCOR aus Rechnungsnummern erzeugen, mit Druckform.

### Installation

```
/plugin install swiss-qr-bill@swiss-ai-toolkit
```

In claude.ai: `swiss-qr-bill.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Selbst bauen: `bash plugins/swiss-qr-bill/scripts/package.sh`.

### Was ausgeführt wird

Claude startet `qr_bill.py` lokal mit `python3` (3.9 oder neuer), nur beim Erstellen, Prüfen oder Lesen einer QR-Rechnung; es gibt keinen Hook. Das Script nutzt nur die Standardbibliothek, ruft kein Netzwerk auf und schreibt nur bei `erstellen` die Dateien `.txt` und `.svg` neben die Rechnungs-JSON. Das SVG zeichnet die Bibliothek `qrbill` (MIT, Python 3.10 oder neuer), falls installiert.

```bash
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py pruefen rechnung.json
```

| Exit | Bedeutung |
|---|---|
| 0 | gültig |
| 1 | nur Hinweise (z.B. Betrag offen) |
| 2 | Fehler; `erstellen` schreibt dann nichts |
| 3 | Aufruf-, JSON- oder Dateifehler |

Keine Finanz-, Steuer- oder Rechtsberatung. Kein Abgleich mit dem SIX-Bankenstamm.
````

c) Im englischen Teil den Satz `Currently one plugin: **swiss-copy-core**.` ersetzen durch:

```markdown
Plugins: **swiss-copy-core** (Swiss Standard German) and **swiss-qr-bill** (Swiss QR-bills).
```

d) Direkt vor `### Contributing, licence` einfügen, mit je einer Leerzeile davor und danach:

````markdown
### Swiss QR-Bill

Creates, checks and reads Swiss QR-bills following the SIX Implementation Guidelines QR-bill 2.4: IBAN and QR-IBAN, QR reference (QRR) and creditor reference (SCOR) with check digits, structured addresses, amount, currency, character set and length limits. Writes the Swiss QR Code payload (`.txt`) and, if the `qrbill` library is installed, the payment part as SVG.

Install with `/plugin install swiss-qr-bill@swiss-ai-toolkit`, or upload `swiss-qr-bill.zip` from the latest release in claude.ai. The script runs locally with `python3` (3.9 or newer, standard library only) only when Claude creates, checks or reads a QR-bill. No hook, no network calls; it only writes the requested `.txt` and `.svg` files next to the invoice JSON. Exit codes: 0 valid, 1 hints only, 2 errors, 3 usage, JSON or file error. Not financial or tax advice.
````

- [ ] **Schritt 5: `CHANGELOG.md`**

Den neuen Eintrag über `## 0.1.0 – 2026-12-01` setzen; der Dateianfang lautet danach:

````markdown
# Changelog

## 0.2.0 – 2026-12-01

- Neues Plugin Swiss QR-Bill 0.1.0: Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4 erstellen, prüfen und lesen (Skill, Script `qr_bill.py`, Packaging für claude.ai). Zahlteil als SVG optional mit `qrbill`.
- Swiss Copy Core bleibt bei 0.1.0.

Präzisierungen gegenüber der Spec von Swiss QR-Bill:

- Referenzen in Druckform (mit Leerzeichen) werden beim Einlesen der JSON zusammengezogen.
- `sprache` ausserhalb von de, fr, it, en ist ein Fehler.
- Länderpräfix der PLZ wird nur für CH, LI, FL, D, DE, A, AT, F, FR, I, IT gemeldet (lettische PLZ wie LV-1050 bleiben gültig).
- `erstellen` verlangt eine Eingabe mit Endung `.json`; `referenz` mit unbrauchbarer Eingabe ergibt Exit 2.
- `lesen` prüft die Zeichen des Datensatzes unverändert (ohne NFC-Normalisierung).

## 0.1.0 – 2026-12-01
````

Liegt die Veröffentlichung nach dem 1. Dezember 2026, das Datum von 0.2.0 auf den Tag der Veröffentlichung setzen.

- [ ] **Schritt 6: Marketplace-Version anheben**

In `.claude-plugin/marketplace.json` unter `metadata` `"version": "0.1.0"` durch `"version": "0.2.0"` ersetzen. Die Plugin-Einträge bleiben bei `0.1.0`.

- [ ] **Schritt 7: Schweizer Schreibweise aller neuen und geänderten Markdown-Dateien**

```bash
for f in README.md CHANGELOG.md plugins/swiss-qr-bill/README.md plugins/swiss-qr-bill/tests/evals.md plugins/swiss-qr-bill/skills/swiss-qr-bill/SKILL.md plugins/swiss-qr-bill/skills/swiss-qr-bill/references/*.md; do python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hints "$f"; echo "$f exit=$?"; done
```
Erwartet: überall `exit=0`.

- [ ] **Schritt 8: Validieren und Tests**

```bash
claude plugin validate .
claude plugin validate plugins/swiss-qr-bill
python3 -m unittest discover -s plugins/swiss-qr-bill/tests -v
python3 -m unittest discover -s plugins/swiss-copy-core/tests -q
```
Erwartet: zweimal `✔ Validation passed`; `Ran 147 tests`, `OK (skipped=1)`; Swiss Copy Core unverändert grün.

- [ ] **Schritt 9: Paket bauen (braucht versionierte Dateien, daher zuerst `git add`)**

```bash
git add plugins/swiss-qr-bill README.md CHANGELOG.md .claude-plugin/marketplace.json
bash plugins/swiss-qr-bill/scripts/package.sh
unzip -l plugins/swiss-qr-bill/dist/swiss-qr-bill.zip
git status --short
```
Erwartet: `Ran 147 tests … OK (skipped=1)`, `Erstellt: …/swiss-qr-bill.zip` mit genau vier Dateien (`swiss-qr-bill/SKILL.md`, `references/json-format.md`, `references/regeln.md`, `scripts/qr_bill.py`); `dist/` erscheint nicht in `git status` (steht in `.gitignore`).

- [ ] **Schritt 10: Commit**

```bash
git commit -m "docs(qr-bill): README, Packaging, Evals und CHANGELOG 0.2.0" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Schritt 11: Evals mit dem User**

Die 8 Fälle aus `plugins/swiss-qr-bill/tests/evals.md` gemeinsam mit dem User in Claude Code durchgehen (Plugin lokal installiert). Abweichungen als Issue oder Folge-Commit festhalten; nicht pushen.
