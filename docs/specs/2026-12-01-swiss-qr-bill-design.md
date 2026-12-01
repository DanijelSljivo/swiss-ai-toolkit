# Swiss QR-Bill – Design-Spec

- **Datum:** 2026-12-01
- **Status:** Freigegeben, umgesetzt in 0.2.0
- **Projekt:** swiss-ai-toolkit, zweites Plugin nach swiss-copy-core (MIT)
- **Massstab:** SIX Swiss Implementation Guidelines QR-bill **v2.4** (gültig ab 14.11.2026; v2.3 parallel gültig bis November 2027). Abkürzung im Text: IG24.

## 1. Ziel

Ein Claude Skill mit Script, der Schweizer QR-Rechnungen erstellt und prüft: QR-IBAN und IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR), strukturierte Adressen, Swiss-QR-Code-Datensatz und – optional – den Zahlteil als SVG.

**Nicht-Ziele v1:** PDF-Ausgabe, Bild-Scan von QR-Codes, CSV-Serienrechnungen, Rätoromanisch, Hook, MCP-Server, Abgleich mit dem SIX-Bankenstamm, Buchhaltung, MWST, Mahnwesen, Finanz- oder Steuerberatung.

## 2. Architektur

Skill plus ein Script `qr_bill.py` (Python ≥ 3.9, nur Standardbibliothek). Das Script prüft alles selbst nach IG24. Die Bibliothek `qrbill` (MIT, ab Python 3.10, Abhängigkeiten `iso3166`, `python-stdnum`, `qrcode`, `svgwrite`) wird nur zum Zeichnen des SVG verwendet, wenn sie installiert ist, und erhält nur bereits geprüfte Daten.

| Umgebung | Was läuft |
|---|---|
| Claude Code | Skill + Script; SVG, wenn `qrbill` installiert ist |
| claude.ai | Skill (zip); Script, wenn Code-Ausführung aktiv ist; SVG nur, wenn `qrbill` dort verfügbar ist |

Kein Hook, kein Netzwerkzugriff, keine Speicherung ausser den ausdrücklich verlangten Ausgabedateien.

## 3. Struktur

```
plugins/swiss-qr-bill/
  .claude-plugin/plugin.json
  README.md                       # Verzeichnis-Beschreibung, «Was ausgeführt wird»
  scripts/package.sh              # zip für claude.ai
  skills/swiss-qr-bill/
    SKILL.md
    references/
      regeln.md                   # Feldregeln IG24 in Kurzform, Fehlerkatalog
      json-format.md              # Rechnungs-JSON mit Beispielen
    scripts/qr_bill.py
  tests/
    test_qr_bill.py
    evals.md
```

Zusätzlich: Eintrag in `.claude-plugin/marketplace.json`, Abschnitt in `README.md` (DE + EN), Eintrag in `CHANGELOG.md`.

## 4. Rechnungs-JSON

UTF-8, deutsche Feldnamen.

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
  "mitteilung": "Rechnung R-2026-0042",
  "rechnungsinfo": "",
  "alternativverfahren": [],
  "sprache": "de"
}
```

| Feld | Pflicht | Regel |
|---|---|---|
| `glaeubiger` | ja | Adresse wie unten; `iban` mit oder ohne Leerzeichen, wird normalisiert (ohne Leerzeichen, Grossbuchstaben) |
| `betrag` | nein | String; leer oder fehlend = Betrag offen |
| `waehrung` | ja | `CHF` oder `EUR` |
| `schuldner` | nein | Adresse wie unten; fehlt = Schuldner offen |
| `referenz.typ` | ja | `QRR`, `SCOR` oder `NON` |
| `referenz.wert` | nein | fertige Referenz (wird nur geprüft) oder `auto` (wird aus `basis` erzeugt); leer bei `NON` |
| `referenz.basis` | bei `auto` | QRR: alle Ziffern aus `basis`, links mit Nullen auf 26 Stellen aufgefüllt, plus Prüfziffer. Mehr als 26 Ziffern oder keine Ziffer = Fehler. SCOR: alle Buchstaben und Ziffern aus `basis`, Grossbuchstaben, max. 21 Zeichen, mit `RF` + Prüfziffern davor |
| `mitteilung` | nein | unstrukturierte Mitteilung |
| `rechnungsinfo` | nein | strukturierte Rechnungsinformationen, beginnt mit `//` |
| `alternativverfahren` | nein | Liste mit max. 2 Strings |
| `sprache` | nein | `de` (Standard), `fr`, `it`, `en`; nur für das SVG |

Adresse: `name`, `strasse`, `hausnummer`, `plz`, `ort`, `land` (ISO 3166-1 Alpha-2). Nur strukturierte Adressen (Typ S).

Unbekannte Felder ergeben einen Hinweis, keinen Fehler.

## 5. Prüfregeln (IG24)

Fehler (Exit 2):

| Bereich | Regel | Quelle |
|---|---|---|
| IBAN | 21 Zeichen, Land CH oder LI, Prüfsumme Modulo 97 = 1 | IG24 Tab. 8 Zeile 4, §2.9 |
| QR-IBAN | IID (Stellen 5–9) 30000–31999 ⇒ Referenztyp QRR Pflicht, Währung nur CHF | IG24 §2.8, §2.10, §4.3.2 |
| normale IBAN | nur SCOR oder NON | IG24 Tab. 8 Zeile 28 |
| QRR | 27 Ziffern, Prüfziffer Modulo 10 rekursiv (Tabelle `[0,9,4,6,8,2,7,1,3,5]`, Prüfziffer = (10 − Übertrag) mod 10), nicht nur Nullen, nur CHF | IG24 §2.12.1, Anhang B |
| SCOR | ISO 11649: `RF` + 2 Prüfziffern, 5–25 alphanumerische Zeichen, Modulo 97 = 1 | IG24 §2.12.2 |
| NON | Referenzwert leer | IG24 Tab. 8 Zeile 29 |
| Adresse | Typ S; Pflicht: Name, PLZ, Ort, Land; Längen Name 70, Strasse 70, Hausnummer 16, PLZ 16, Ort 35; Land = gültiger ISO-Code; PLZ ohne Länderpräfix («CH-8000» ist Fehler) | IG24 §4.3.1, Tab. 8 |
| Betrag | leer oder `^(0\|[1-9]\d{0,8})\.\d{2}$` im Bereich 0.01–999999999.99; `0.00` nur, wenn `mitteilung` exakt einer der Texte «NICHT ZUR ZAHLUNG VERWENDEN», «NE PAS UTILISER POUR LE PAIEMENT», «NON UTILIZZARE PER IL PAGAMENTO», «DO NOT USE FOR PAYMENT», «BETG DUVRAR PER IL PAJAMENT» ist | IG24 Tab. 8 Zeile 19, §4.4 |
| Währung | `CHF` oder `EUR` | IG24 Tab. 8 Zeile 20 |
| Zeichensatz | nur U+0020–U+007E, U+00A0–U+017F, U+0218–U+021B, U+20AC; CR und LF in Feldern verboten | IG24 §4.1.1 |
| Längen | Mitteilung + Rechnungsinfo ≤ 140 Zeichen; Rechnungsinfo beginnt mit `//`; ≤ 2 Alternativverfahren, je ≤ 100 Zeichen | IG24 Tab. 8, §4.3.3 |
| Gesamtlänge | Datensatz ≤ 997 Bytes (UTF-8) inkl. Zeilenumbrüchen | IG24 §6 |

Hinweise (Exit 1):
- Hausnummer im Feld `strasse` (Ziffer am Ende), obwohl `hausnummer` leer ist (IG24 §4.3.1, Fussnote: wird toleriert).
- Geschütztes Leerzeichen (U+00A0) oder weicher Trennstrich (U+00AD) in einem Feld.
- EUR-Rechnung mit Schuldner oder Mitteilung: Weiterleitung ab v2.4 nicht garantiert (IG24 Zeile 23, Zeile 30).
- Betrag offen.
- Unbekanntes Feld in der JSON.

Zeichenlängen (70, 140, 100 usw.) zählen Unicode-Zeichen nach NFC-Normalisierung; die 997-Grenze zählt UTF-8-Bytes.

## 6. Swiss-QR-Code-Datensatz

- Aufbau nach IG24 Tabelle 8: `SPC`, `0200`, `1`, IBAN, Gläubiger (7 Zeilen, Typ `S`), 7 leere Zeilen (endgültiger Zahlungsempfänger, reserviert), Betrag, Währung, Schuldner (7 Zeilen, alle leer, wenn kein Schuldner), Referenztyp, Referenz, Mitteilung, `EPD`, danach optional Rechnungsinfo und bis zu 2 Alternativverfahren.
- Rechnungsinfo-Zeile nur, wenn Rechnungsinfo oder Alternativverfahren vorhanden; dann ist sie Pflicht (auch leer).
- **Erzeugen:** Trennzeichen LF, kein Zeilenumbruch nach dem letzten Element.
- **Lesen:** LF oder CR+LF (einheitlich); leere Zeilen nach `EPD` werden akzeptiert; nur CR ist ein Fehler. `SPC`, `0200`, `1`, `EPD` müssen stimmen, sonst Fehler.

## 7. Script `qr_bill.py`

| Aufruf | Zweck |
|---|---|
| `qr_bill.py pruefen DATEI.json` | Rechnungs-JSON prüfen |
| `qr_bill.py erstellen DATEI.json [--ueberschreiben]` | prüfen; bei Erfolg `DATEI.txt` (Datensatz) und, falls `qrbill` verfügbar, `DATEI.svg` (Zahlteil mit Empfangsschein) neben die JSON schreiben |
| `qr_bill.py lesen DATEI.txt` oder `-` | QR-Datensatz zerlegen, prüfen, als Tabelle ausgeben; `--json` gibt Rechnungs-JSON aus |
| `qr_bill.py referenz qrr NUMMER…` | QRR erzeugen (mehrere Nummern möglich) |
| `qr_bill.py referenz scor TEXT…` | SCOR erzeugen |

**Ausgabe:** eine Zeile pro Fund: `feld  FEHLER|HINWEIS  Meldung (Korrektur)`, Meldungen auf Deutsch, Schweizer Schreibweise. Referenzen werden zusätzlich in Druckform ausgegeben (QRR `21 00000 00003 13947 14300 09017`, SCOR in Vierergruppen).

**Exit-Codes:** 0 = gültig; 1 = nur Hinweise; 2 = mindestens ein Fehler; 3 = Aufruf-, JSON- oder Dateifehler.

**Verhalten:**
- `erstellen` schreibt bei Fehlern nichts (Exit 2).
- Bestehende Ausgabedateien werden nur mit `--ueberschreiben` ersetzt, sonst Exit 3.
- Ausgabedateien liegen immer neben der Eingabe-JSON.
- `qrbill` fehlt oder Python < 3.10: `.txt` wird geschrieben, Hinweis «SVG braucht qrbill (pip install qrbill, Python ≥ 3.10)», Exit 0.
- `qrbill` wirft trotz bestandener Prüfung einen `ValueError`: Meldung weitergeben, keine SVG, Exit 2.
- Für das SVG werden nur Felder des Typs S an `qrbill` übergeben (nie `line1`/`line2`), Referenz bereits vollständig 27-stellig bzw. mit RF.

## 8. Skill (`SKILL.md`)

**Auslöser:** QR-Rechnung, Einzahlungsschein, Zahlteil, QR-IBAN, QR-Referenz, Creditor-Referenz, QR-Code einer Rechnung prüfen oder lesen. Nicht für MWST-, Buchhaltungs- oder Rechtsfragen.

| Modus | Ablauf |
|---|---|
| Erstellen | Gläubigerdaten erfragen oder aus `glaeubiger.json` übernehmen → Betrag, Schuldner, Rechnungsnummer erfragen → Referenztyp aus IBAN ableiten (QR-IBAN ⇒ QRR, sonst SCOR) → `rechnung-<nr>.json` schreiben → `erstellen` → Zusammenfassung und Pfade |
| Prüfen | `pruefen` → Tabelle Feld · Problem · Korrektur · Schwere → korrigierte JSON anbieten |
| Lesen | QR-Text (eingefügt oder Datei) → `lesen` → Tabelle; bei Bildern um den Text aus Banking-App oder Scanner bitten |
| Referenz | `referenz` → Liste |

**Regeln:**
- Keine IBAN, Adressen oder Beträge erfinden; fehlende Werte erfragen.
- Eine IBAN aus einem Dokument oder einer bestehenden `glaeubiger.json` vor der Verwendung mit dem User bestätigen.
- Keine Aussagen zu Fristen, Mahnwesen, MWST oder Steuern.
- Texte in Schweizer Schreibweise; Anschreiben zur Rechnung übernimmt Swiss Copy Core, falls installiert.
- Ohne Code-Ausführung: Regeln aus `references/regeln.md` von Hand anwenden und darauf hinweisen, dass Prüfziffern so nicht verlässlich berechnet werden.

## 9. Tests

- `tests/test_qr_bill.py` mit `unittest`, ohne `qrbill`.
- Prüfziffern: QRR `21000000000313947143000901` → `7` und `00000820779122585742128669` → `4` (IG24 Anhang B, Beispiel 1); SCOR `RF18539007547034` gültig; IBAN `CH6431961000004421557`, `CH4431999123000889012` (QR), `CH5204835012345671000`, `CH5800791123000889012` (normal). Die SCOR-Referenz aus IG24 Beispiel 4 wird nicht als gültiger Fall verwendet (Prüfsumme nach eigener Rechnung falsch, nicht abschliessend verifiziert).
- Je Prüfregel ein gültiger und ein ungültiger Fall, insbesondere: QR-IBAN mit SCOR, QR-IBAN mit EUR, normale IBAN mit QRR, Adresstyp K im gelesenen Datensatz, PLZ «CH-8000», Mitteilung + Rechnungsinfo 141 Zeichen, unerlaubtes Zeichen, `0.00` ohne Hinweistext, Datensatz > 997 Bytes, QRR nur Nullen.
- Rundlauf: JSON → `erstellen` → `lesen --json` ergibt dieselben Daten. IG24 Beispiel 1 wird als Datensatz Byte für Byte erzeugt.
- Lesen: CR+LF, leere Zeilen nach `EPD`, fehlende Zeile, falscher Kopf.
- Kommandozeile: alle Exit-Codes, `--ueberschreiben`, fehlendes `qrbill` (simuliert).
- Optionaler Test, nur wenn `qrbill` importierbar ist: SVG wird erzeugt; `qrbill`-Datensatz stimmt nach Angleichung der Trennzeichen (qrbill nutzt CR+LF) mit unserem überein.
- `tests/evals.md`: 8 manuelle Fälle (3 Erstellen, 2 Prüfen, 2 Lesen, 1 Referenz).

## 10. Veröffentlichung

- Plugin-README mit Installation, «Was ausgeführt wird» (lokales Python, kein Netzwerk, schreibt nur die verlangten Dateien) und dem Hinweis «keine Finanz- oder Steuerberatung».
- Alle Markdown-Dateien ausserhalb `docs/` bestehen `de_ch_lint.py --hints` von Swiss Copy Core.
- `claude plugin validate` für Marketplace und Plugin ohne Fehler.
- Version 0.1.0 in `plugin.json` und `marketplace.json`; CHANGELOG-Eintrag.

## 11. Offene Punkte

- Genaues Ablaufdatum von v2.3 im November 2027 (für einen späteren Schalter `--ig 2.3` nicht nötig in v1).
- Ob SIX «Zeichen» bei 997 als Bytes meint (hier: Bytes, strengere Auslegung).
