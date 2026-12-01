# Swiss Copy Core – Design-Spec

- **Datum:** 2026-12-01
- **Status:** Freigegeben, umgesetzt in v0.1.0
- **Projekt:** swiss-ai-toolkit (persönliches Open-Source-Toolkit, MIT)

## 1. Ziel

Ein eigenständiger Claude Skill, der Texte in Schweizer Hochdeutsch schreibt und prüft: ss statt ß, Schweizer Wortwahl, Schweizer Formate, passende Tonalität und Schweizer Geschäftskorrespondenz. In Claude Code erzwingt ein Hook die Kernregeln deterministisch.

**Nicht-Ziele v1:** allgemeine Rechtschreibprüfung, Mundart-Texte, Französisch/Italienisch, Rechtsinhalte (Fristen, Gesetze), MCP-Server.

## 2. Einsatzorte

| Umgebung | Was läuft |
|---|---|
| Claude Code | Skill + Hook + Script |
| claude.ai / Desktop-Chat | Skill (Upload als zip); Script nur, wenn Code-Ausführung aktiv ist |

## 3. Struktur

```
swiss-ai-toolkit/
  .claude-plugin/marketplace.json
  README.md                         # Deutsch + Englisch
  LICENSE                           # MIT
  CONTRIBUTING.md
  CHANGELOG.md
  docs/specs/
  plugins/swiss-copy-core/
    .claude-plugin/plugin.json
    hooks/hooks.json
    scripts/package.sh              # erzeugt claude.ai-zip aus skills/swiss-copy-core/
    skills/swiss-copy-core/
      SKILL.md
      references/
        lexikon.csv
        formate.md
        tonalitaet.md
        korrespondenz.md
        review.md
      scripts/de_ch_lint.py
    tests/
      test_lint.py
```

Das Lint-Script liegt im Skill-Ordner, damit es im claude.ai-Paket enthalten ist.

## 4. Lexikon (`references/lexikon.csv`)

UTF-8, Komma-getrennt, Kopfzeile Pflicht.

| Spalte | Pflicht | Inhalt |
|---|---|---|
| `formen` | ja | alle zu erkennenden Wortformen, getrennt mit `\|` (z.B. `parken\|parkt\|parkte\|geparkt`) |
| `ch` | ja | Schweizer Ersatz (Grundform) |
| `stufe` | ja | `1` = Teutonismus, immer ersetzen; `2` = Helvetismus mit Stilwirkung, je nach Tonalität |
| `kontext` | nein | Sachgebiet (Verkehr, Küche, Schule, Recht, Alltag …) |
| `hinweis` | nein | Abgrenzung, z.B. «Parkplatz bleibt korrekt» |

Regeln:
- Formen werden ausgeschrieben, keine Stamm- oder Regex-Erkennung. Abgleich auf ganze Wörter, Gross-/Kleinschreibung ignoriert.
- Eine Form darf nur in einem Eintrag vorkommen.
- v1: ca. 150 Einträge. Claude erstellt den Entwurf, der User prüft. Unsichere Einträge tragen im `hinweis` den Vermerk `[prüfen]` und werden vor Release bereinigt.

## 5. Lint-Script (`scripts/de_ch_lint.py`)

Python ≥ 3.9, nur Standardbibliothek.

**Aufrufe**

| Aufruf | Zweck |
|---|---|
| `de_ch_lint.py DATEI…` | Dateien prüfen, Fehler ausgeben |
| `de_ch_lint.py --hints DATEI…` | zusätzlich Hinweise ausgeben |
| `de_ch_lint.py -` | Text von stdin prüfen |
| `de_ch_lint.py --hook` | Hook-Modus, liest Claude-Code-Hook-JSON von stdin |
| `de_ch_lint.py --check-lexikon` | Lexikon validieren |

**Prüfungen**

| Prüfung | Schwere |
|---|---|
| Zeichen `ß` | Fehler |
| Lexikon Stufe 1 | Fehler |
| Lexikon Stufe 2 | Hinweis |
| Betrag mit Dezimalkomma und CHF/Fr. (`1.250,50 CHF`) | Hinweis |
| `€` | Hinweis |
| `„…“` statt `«…»` | Hinweis |

**Ausnahmen:** Eine Zeile mit `de-ch-ignore` wird übersprungen. Eine Datei mit `de-ch-ignore-file` in den ersten 5 Zeilen wird ganz übersprungen.

**Ausgabe:** eine Zeile pro Fund: `datei:zeile:spalte  FEHLER|HINWEIS  gefunden → ersetzen (kontext)`.

**Exit-Codes:** 0 = sauber; 1 = nur Hinweise; 2 = mindestens ein Fehler; 3 = Script- oder Lexikon-Fehler (nur ausserhalb des Hook-Modus).

## 6. Hook (Claude Code)

- `PostToolUse`, Matcher `Write|Edit|MultiEdit`, Befehl `python3 "${CLAUDE_PLUGIN_ROOT}/skills/swiss-copy-core/scripts/de_ch_lint.py" --hook`.
- Prüft nur `.md`, `.txt`, `.html`, `.eml`. Alle anderen Dateien: Exit 0 ohne Ausgabe.
- Nur Fehler zählen. Bei Fehlern: Fundliste auf stderr, Exit 2, damit Claude sofort korrigiert. Claude darf Eigennamen und Zitate bewusst mit `de-ch-ignore` markieren.
- Global aktiv. Abschaltung: Datei `.de-ch-ignore` im Ordner der geprüften Datei oder in einem übergeordneten Ordner.
- Robustheit: Jeder interne Fehler (Absturz, fehlendes oder defektes Lexikon, unlesbare Datei, Datei > 1 MB) ergibt Exit 0 mit kurzer Warnung auf stderr. Der Hook blockiert nie wegen eigener Defekte.

## 7. Skill (`SKILL.md`)

**Auslöser (description):** deutschsprachige Texte schreiben oder prüfen (Mail, Brief, Post, Webtext, Offerte, Bewerbung); Nennung von Schweiz, de-CH, Schweizer Hochdeutsch; Bitte um Korrektur oder Review eines deutschen Textes.

**Geltungsbereich:** Nicht anwenden, wenn ein Text ausdrücklich für Deutschland oder Österreich bestimmt ist; dann gelten die Rechtschreibung und Wortwahl des Ziellands. Den Hook schaltet das Projekt mit einer Datei `.de-ch-ignore` ab.

**Kernregeln (direkt in SKILL.md):** immer ss statt ß; Stufe-1-Wörter nie verwenden; Stufe 2 gemäss Preset; Formate gemäss `formate.md`; vor Abgabe Script ausführen, falls verfügbar.

**Modi**

| Modus | Auslöser | Ausgabe |
|---|---|---|
| Schreiben (Standard) | Schreibauftrag | Text gemäss Regeln und Preset |
| Review | «prüf», «korrigier», eingefügter Text | 1) Tabelle Fundstelle · Problem · Korrektur · Schwere, 2) korrigierte Fassung, 3) Hinweise zur Tonalität; Details in `review.md` |
| Korrespondenz | Brief, Mahnung, Absage usw. | Text nach Schweizer Briefnorm gemäss `korrespondenz.md` |

**Tonalitäts-Presets (`tonalitaet.md`)**

| Preset | Anrede | Stufe 2 | Gruss |
|---|---|---|---|
| `geschäftlich` (Standard) | Sie | nur etablierte Begriffe, diese verbindlich (z.B. Velo, Ferien, Lohn); keine umgangssprachlichen (z.B. Znüni) | Freundliche Grüsse |
| `persönlich` | Du | erlaubt | Liebe Grüsse |
| `behörde` | Sie, formell | nur etablierte Begriffe, diese verbindlich; keine umgangssprachlichen | Freundliche Grüsse, Beilagen-Hinweis |
| `social` | Du oder Sie nach Marke | erlaubt; Mundart nur gezielt | – |
| `werbung` | nach Marke | gezielt als Stilmittel | – |

Ohne Angabe gilt `geschäftlich`. Sind Kanal oder Anrede unklar, fragt der Skill einmal nach.

**Korrespondenz (`korrespondenz.md`)**
- Briefnorm: Ort und Datum («St. Gallen, 1. Dezember 2026»), Betreff fett ohne «Betreff:», «Freundliche Grüsse» ohne Komma.
- Bausteine: Anfrage, Offertbegleitung, Auftragsbestätigung, Zahlungserinnerung, 1. Mahnung, 2. Mahnung, Absage, Kündigung, Dank, Entschuldigung.
- Keine Rechtsangaben: Fristen und Rechtsgrundlagen nur als Platzhalter, z.B. `[Frist gemäss Vertrag]`.

**Formate (`formate.md`)**
- Geld: CHF 1'250.50 und Fr. 1'250.–
- Datum: 1. Dezember 2026 und 01.12.2026
- Uhrzeit: 8.30 Uhr im Fliesstext, 08.30 in Tabellen und Fahrplänen
- Telefon: +41 71 123 45 67
- Adresse: PLZ vor Ort
- Anführungszeichen: «…» und ‹…›

## 8. Tests

- `tests/test_lint.py` mit `unittest`, ohne Abhängigkeiten, Aufruf `python3 -m unittest discover plugins/swiss-copy-core/tests`.
- Fälle: ß; Stufe 1 (verschiedene Formen, Gross-/Kleinschreibung, keine Treffer in Wortteilen); Stufe 2 nur mit `--hints`; Formate; `de-ch-ignore` und `de-ch-ignore-file`; Hook-JSON für Write und Edit; Nicht-Textdatei übersprungen; `.de-ch-ignore`-Datei in übergeordnetem Ordner; defektes Lexikon ergibt im Hook Exit 0; Exit-Codes.
- `--check-lexikon` läuft als Test gegen das echte Lexikon.
- Skill-Evals: 10 Prompts (4 Schreiben, 3 Review, 3 Korrespondenz) in `tests/evals.md`, manuelle Prüfung mit dem User.

## 9. Pflege

- Lexikon-Beiträge per Pull Request; `CONTRIBUTING.md` beschreibt Spalten und Stufen.
- Semantische Versionierung in `plugin.json`, Änderungen in `CHANGELOG.md`.
- `scripts/package.sh` erzeugt `swiss-copy-core.zip` für den Upload in claude.ai.

## 10. Git-Identität

Repo-lokal: Danijel Sljivo, private E-Mail-Adresse (nicht die Firmenadresse).
