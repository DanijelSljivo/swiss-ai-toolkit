# Swiss AI Toolkit

[![CI](https://github.com/DanijelSljivo/swiss-ai-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/DanijelSljivo/swiss-ai-toolkit/actions/workflows/ci.yml) [![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-blue.svg)](LICENSE) [![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](plugins) [![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Plugin-orange.svg)](https://code.claude.com/docs/en/plugins)

Claude-Plugins für Schweizer Texte und Abläufe. Eine Sammlung, ein Marketplace. *English version below.*

Plugins:

- **swiss-copy-core**: Schweizer Hochdeutsch schreiben und prüfen.
- **swiss-qr-bill**: Schweizer QR-Rechnungen erstellen, prüfen und lesen.
- **swiss-ids**: UID/MWST-Nummer, AHV-Nummer, IBAN, PLZ und Kantone prüfen.
- **swiss-kalender**: Feiertage pro Kanton, Werktage und Fristen berechnen.
- **swiss-copy-fr**: Französisch für die Westschweiz schreiben und prüfen.
- **swiss-copy-it**: Italienisch für das Tessin schreiben und prüfen.

Alle Plugins installieren sich gleich:

```
/plugin marketplace add DanijelSljivo/swiss-ai-toolkit
/plugin install swiss-ids@swiss-ai-toolkit
```

Für claude.ai liegt jedes Plugin als Zip im neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest).

## Swiss Copy Core

Skill, Lint-Script und Claude-Code-Hook in einem Plugin.

- **ss statt Eszett**: Strasse, gross, Grüsse.
- **Schweizer Wortwahl in zwei Stufen**: Stufe 1 (klar unüblich, z.B. Sahne → Rahm) ist ein Fehler, Stufe 2 (gemeindeutsch, aber verständlich) ein Hinweis. Rund 260 Einträge im Lexikon v1. <!-- de-ch-ignore -->
- **Schweizer Formate**: CHF 1'250.50, 1. Dezember 2026, 8.30 Uhr, «Anführungszeichen».
- **Tonalität**: fünf Presets (z.B. geschäftlich, behörde, social).
- **Korrespondenz**: Schweizer Briefnorm und zehn Bausteine (Mahnung, Absage, Offertbegleitung usw.).

Beispiel:

| Vorher | Nachher |
|---|---|
| Bitte parken Sie vor dem Krankenhaus. <!-- de-ch-ignore --> | Bitte parkieren Sie vor dem Spital. |
| Torte mit Sahne, 1.250,50 € <!-- de-ch-ignore --> | Torte mit Rahm, EUR 1'250.50 |
| Mit freundlichen Grüßen <!-- de-ch-ignore --> | Freundliche Grüsse |

### Installation Claude Code

```
/plugin marketplace add DanijelSljivo/swiss-ai-toolkit
/plugin install swiss-copy-core@swiss-ai-toolkit
```

Ab Claude Code 2.1.275 geht es in einem Schritt: `/plugin install swiss-copy-core --marketplace DanijelSljivo/swiss-ai-toolkit`. Danach Claude Code neu starten. Der Hook braucht `python3` im PATH (unter Windows heisst es oft `python` oder `py`; in v0.1.0 nicht unterstützt). Auf macOS ohne Command Line Tools öffnet `python3` einen Installationsdialog: Tools installieren (`xcode-select --install`) oder den Hook abschalten.

### Installation claude.ai

`swiss-copy-core.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) herunterladen und in claude.ai unter Einstellungen → Fähigkeiten (Skills) hochladen. Das Script läuft dort nur, wenn die Code-Ausführung aktiv ist. Selbst bauen: `bash plugins/swiss-copy-core/scripts/package.sh` erzeugt `plugins/swiss-copy-core/dist/swiss-copy-core.zip`.

### Was ausgeführt wird

Der Hook startet nach jedem Write, Edit oder MultiEdit lokal `python3` mit `de_ch_lint.py`. Das Script liest nur die eben geschriebene Datei (`.md`, `.txt`, `.html`, `.eml`, höchstens 1 MB), nutzt nur die Python-Standardbibliothek, sendet keine Daten, ruft kein Netzwerk auf und ändert keine Dateien. Fehler gehen als Rückmeldung an Claude.

### Script direkt nutzen

```bash
python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hints datei.md
```

Text von stdin: `-` als Dateiname. Nur nötig: Python ≥ 3.9, keine Abhängigkeiten.

| Exit | Bedeutung |
|---|---|
| 0 | sauber |
| 1 | nur Hinweise (Stufe 2, Formate wie Eurozeichen, Dezimalkomma, deutsche Anführungszeichen); tritt nur mit `--hints` auf, ohne `--hints` gibt es nur 0, 2 oder 3 |
| 2 | Fehler (Stufe 1, Eszett) |
| 3 | Aufruffehler oder Lexikonfehler |

Weitere Optionen: `--hook` (Hook-Modus, JSON auf stdin), `--check-lexikon` (Lexikon validieren).

### Hook abschalten

- **Ganzes Projekt**: leere Datei `.de-ch-ignore` im Projekt anlegen (z.B. für Texte für Deutschland oder Österreich).
- **Einzelne Zeile** (Markdown, HTML): `<!-- de-ch-ignore -->` am Zeilenende.
- **Einzelne Datei**: `de-ch-ignore-file` in den ersten 5 Zeilen.

### Grenzen

- Nur ganze Wörter: Komposita wie «Sahnetorte» findet das Script nicht (der Skill ersetzt sie trotzdem). <!-- de-ch-ignore -->
- HTML-Entitäten wie `&szlig;` werden nicht dekodiert. <!-- de-ch-ignore -->
- Familien- und Firmennamen, die einer Lexikonform entsprechen (Schaffner, Tischler), und deutsche Institutionen in deutschem Kontext brauchen in Markdown und HTML `<!-- de-ch-ignore -->`. <!-- de-ch-ignore -->
- Nicht gedacht für Texte für Deutschland oder Österreich.
- Der Skill verlangt in geschäftlichem Ton die etablierten Schweizer Begriffe (Velo, Ferien, Lohn, Tram, Offerte); das Script meldet die gemeindeutschen Formen dort nur als Hinweis.

### Mitmachen

Lexikon-Beiträge und Fehlermeldungen willkommen, siehe [CONTRIBUTING.md](CONTRIBUTING.md).

### Lizenz und Hinweis

MIT, Danijel Sljivo. Keine Rechtsberatung: Die Korrespondenz-Bausteine enthalten keine Rechtsinhalte.

## Swiss QR-Bill

Skill und Script für Schweizer QR-Rechnungen nach den SIX Implementation Guidelines QR-bill 2.4.

- **Erstellen**: Rechnungs-JSON mit Gläubiger, Betrag, Schuldner und Referenz; das Script schreibt den Swiss-QR-Code-Datensatz (`.txt`) und, falls `qrbill` installiert ist, den Zahlteil mit Empfangsschein (`.svg`).
- **Prüfen**: IBAN und QR-IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR) samt Prüfziffern, strukturierte Adressen, Betrag, Währung, Zeichensatz, Längen.
- **Lesen**: QR-Text einer Rechnung zerlegen und prüfen, auch als JSON.
- **Referenz**: QRR und SCOR aus Rechnungsnummern erzeugen oder fertige Referenzen prüfen, mit Druckform.

### Installation

```
/plugin marketplace add DanijelSljivo/swiss-ai-toolkit
/plugin install swiss-qr-bill@swiss-ai-toolkit
```

In claude.ai: `swiss-qr-bill.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Selbst bauen: `bash plugins/swiss-qr-bill/scripts/package.sh`.

### Was ausgeführt wird

Claude startet `qr_bill.py` lokal mit `python3` (3.9 oder neuer), nur beim Erstellen, Prüfen oder Lesen einer QR-Rechnung; es gibt keinen Hook. Das Script nutzt nur die Standardbibliothek, ruft kein Netzwerk auf und schreibt nur bei `erstellen` die Dateien `.txt` und `.svg` neben die Rechnungs-JSON; mit `--ueberschreiben` entfernt es dabei auch ein veraltetes `.svg`. `referenz` erzeugt oder prüft QR- und Creditor-Referenzen und schreibt nichts. Das SVG zeichnet die Bibliothek `qrbill` (MIT, Python 3.10 oder neuer), falls installiert. Nur auf ausdrücklichen Wunsch des Users kann Claude `pip install qrbill` ausführen; das lädt Pakete von PyPI. Das Script selbst greift nie auf das Netzwerk zu.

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

## Swiss IDs

Prüft Schweizer Nummern mit Prüfziffer und gibt die Normalform aus: UID und MWST-Nummer (CHE-123.456.789 MWST, Mod 11), AHV-Nummer (756.…, EAN-13), IBAN und QR-IBAN (37 Länder), Postleitzahl (Format, Liechtenstein erkannt) und Kantonskürzel in Deutsch, Französisch und Italienisch. Einzelwerte oder Listen, Text oder JSON. Nur formale Prüfung, kein Registerabgleich. Details: [plugins/swiss-ids](plugins/swiss-ids/README.md).

```bash
python3 plugins/swiss-ids/skills/swiss-ids/scripts/swiss_ids.py pruefen "CHE-123.456.788 MWST" CH9300762011623852957 8000 GE
```

## Swiss Kalender

Feiertage pro Kanton nach dem Verzeichnis des Bundesamts für Justiz (inkl. Näfelser Fahrt, Jeûne genevois, Lundi du Jeûne, Sonderregeln in NE, UR, AR, AI), Werktage zählen und Fristende nach Art. 142 ZPO und Art. 77 f. OR berechnen, optional mit Gerichtsferien. Keine Rechtsberatung. Details: [plugins/swiss-kalender](plugins/swiss-kalender/README.md).

```bash
python3 plugins/swiss-kalender/skills/swiss-kalender/scripts/kalender.py frist 10.12.2026 30 tage ZH --stillstand-zpo
```

## Swiss Copy FR und Swiss Copy IT

Gegenstücke zu Swiss Copy Core für die Westschweiz und das Tessin. Ein Lexikon mit Wortgruppen meldet Begriffe des Nachbarlands, die in der Schweiz falsch sind (soixante-dix → septante, carte grise → permis de circulation, patente di guida → licenza di condurre, S.r.l. → Sagl), als Fehler und regionale oder umgangssprachliche Formen als Hinweis. Dazu Formate und Korrespondenz mit Schweizer Grussformeln. Kein Hook. Details: [plugins/swiss-copy-fr](plugins/swiss-copy-fr/README.md), [plugins/swiss-copy-it](plugins/swiss-copy-it/README.md).

---

## English

Claude plugins for Swiss writing and workflows. One collection, one marketplace. Plugins: **swiss-copy-core** (Swiss Standard German), **swiss-qr-bill** (Swiss QR-bills), **swiss-ids** (Swiss identifiers), **swiss-kalender** (cantonal holidays and deadlines), **swiss-copy-fr** and **swiss-copy-it** (French and Italian for Switzerland).

### Swiss Copy Core

Writes and checks German text in Swiss Standard German. A skill, a lint script and a Claude Code hook in one plugin.

- **ss instead of Eszett**: Strasse, gross, Grüsse.
- **Swiss vocabulary in two tiers**: tier 1 (clearly not used in Switzerland) is an error, tier 2 (common in Germany, but understood) is a hint. About 260 entries in lexicon v1.
- **Swiss formats**: CHF 1'250.50, dates, times, guillemets.
- **Tone**: five presets.
- **Correspondence**: Swiss letter conventions and ten building blocks.

### Install in Claude Code

```
/plugin marketplace add DanijelSljivo/swiss-ai-toolkit
/plugin install swiss-copy-core@swiss-ai-toolkit
```

From Claude Code 2.1.275 in one step: `/plugin install swiss-copy-core --marketplace DanijelSljivo/swiss-ai-toolkit`. Restart Claude Code afterwards. The hook needs `python3` on the PATH (on Windows it is often `python` or `py`; not supported in v0.1.0). On macOS without the Command Line Tools, `python3` opens an install dialog: install them (`xcode-select --install`) or switch the hook off.

### Install in claude.ai

Download `swiss-copy-core.zip` from the latest [release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) and upload it in the claude.ai skill settings. The script only runs there when code execution is enabled. To build it yourself, run `bash plugins/swiss-copy-core/scripts/package.sh`.

### What runs

After every Write, Edit or MultiEdit, the hook runs `python3` with `de_ch_lint.py` locally. The script only reads the file just written (.md, .txt, .html, .eml, up to 1 MB), uses the standard library only, makes no network calls, sends no data and never modifies files. Errors are reported back to Claude.

### Use the script directly

```bash
python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --hints file.md
```

Exit codes: 0 clean, 1 hints only (only with `--hints`), 2 errors, 3 usage or lexicon error. Python 3.9 or newer, standard library only.

### Switch the hook off

- Whole project: create an empty `.de-ch-ignore` file.
- Single line (Markdown, HTML): add `<!-- de-ch-ignore -->` at the end of the line.
- Single file: put `de-ch-ignore-file` in the first 5 lines.

### Known limits

- Whole words only: compounds such as Sahnetorte are not caught by the script (the skill still replaces them). <!-- de-ch-ignore -->
- HTML entities such as `&szlig;` are not decoded. <!-- de-ch-ignore -->
- Surnames and company names equal to a lexicon form (Schaffner, Tischler) and German institutions in a German context need `<!-- de-ch-ignore -->` in Markdown and HTML. <!-- de-ch-ignore -->
- Not meant for texts for Germany or Austria; opt out with `.de-ch-ignore`.

### Swiss QR-Bill

Creates, checks and reads Swiss QR-bills following the SIX Implementation Guidelines QR-bill 2.4: IBAN and QR-IBAN, QR reference (QRR) and creditor reference (SCOR) with check digits, structured addresses, amount, currency, character set and length limits. Writes the Swiss QR Code payload (`.txt`) and, if the `qrbill` library is installed, the payment part as SVG.

Add the marketplace with `/plugin marketplace add DanijelSljivo/swiss-ai-toolkit`, then install with `/plugin install swiss-qr-bill@swiss-ai-toolkit`, or upload `swiss-qr-bill.zip` from the latest release in claude.ai. The script runs locally with `python3` (3.9 or newer, standard library only) only when Claude creates, checks or reads a QR-bill. No hook; the script itself never accesses the network and only writes the requested `.txt` and `.svg` files next to the invoice JSON (`--ueberschreiben` also removes a stale `.svg`). The `referenz` command generates or checks QR and creditor references and writes nothing. Only if the user explicitly asks can Claude run `pip install qrbill`, which downloads packages from PyPI. Exit codes: 0 valid, 1 hints only, 2 errors, 3 usage, JSON or file error. Not financial or tax advice.

### Swiss IDs, Swiss Kalender, Swiss Copy FR and IT

- **swiss-ids** validates UID/VAT numbers, AHV/AVS numbers, IBAN and QR-IBAN, postcodes and canton codes, with check digits and canonical formatting. Formal checks only.
- **swiss-kalender** lists public holidays per canton (Federal Office of Justice list), counts working days and computes deadlines under the Civil Procedure Code and Code of Obligations, optionally with court holidays. Not legal advice.
- **swiss-copy-fr** and **swiss-copy-it** write and check French and Italian for Switzerland: septante/nonante, Swiss institutional terms instead of those of France or Italy, Swiss formats and correspondence. Lexicon with multi-word phrases; no hook.

All scripts run locally with `python3` (3.9 or newer), standard library only, no network.

### Contributing, licence

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT, Danijel Sljivo. This is not legal advice: the correspondence blocks contain no legal content.
