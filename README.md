# Swiss AI Toolkit

[![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-blue.svg)](LICENSE) [![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py) [![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Plugin-orange.svg)](https://code.claude.com/docs/en/plugins)

Claude-Plugins für Schweizer Texte. Eine Sammlung, ein Marketplace. *English version below.*

Plugins:

- **swiss-copy-core**: Schweizer Hochdeutsch schreiben und prüfen.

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

---

## English

Claude plugins for Swiss writing. One collection, one marketplace. Currently one plugin: **swiss-copy-core**.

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

### Contributing, licence

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT, Danijel Sljivo. This is not legal advice: the correspondence blocks contain no legal content.
