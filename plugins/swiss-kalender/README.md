# Swiss Kalender

Schweizer Feiertage pro Kanton, Werktage und Fristen. Ostern und alle beweglichen Feiertage werden berechnet, die kantonalen Feiertage folgen dem Verzeichnis des Bundesamts für Justiz. Fristen enden nach Art. 142 ZPO und Art. 77 f. OR, auf Wunsch mit Gerichtsferien (Art. 145 ZPO).

## Installation

```
/plugin install swiss-kalender@swiss-ai-toolkit
```

In claude.ai: `swiss-kalender.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Ohne Code-Ausführung nutzt der Skill die Tabelle in `references/feiertage.md`.

## Was ausgeführt wird

Claude startet `skills/swiss-kalender/scripts/kalender.py` lokal mit `python3` (3.9 oder neuer). Kein Hook. Das Script nutzt nur die Standardbibliothek, schreibt keine Dateien und ruft kein Netzwerk auf.

```bash
python3 plugins/swiss-kalender/skills/swiss-kalender/scripts/kalender.py feiertage VD 2027
python3 plugins/swiss-kalender/skills/swiss-kalender/scripts/kalender.py werktage 23.12.2026 10 ZH
python3 plugins/swiss-kalender/skills/swiss-kalender/scripts/kalender.py zwischen 1.12.2026 31.12.2026 GE
python3 plugins/swiss-kalender/skills/swiss-kalender/scripts/kalender.py frist 10.12.2026 30 tage BE --stillstand-zpo
```

| Exit | Bedeutung |
|---|---|
| 0 | ok |
| 2 | ungültiges Datum, Kanton oder Jahr |
| 3 | Aufruffehler |

## Grenzen

- Stand der Feiertage: BJ-Verzeichnis 2011. Kantonale Änderungen danach sind nicht automatisch enthalten.
- Kommunale Feiertage (z.B. Sechseläuten, Knabenschiessen, Patrozinien) fehlen.
- Gesetzliche Feiertage im Sinne der Fristberechnung sind nicht dasselbe wie bezahlte Feiertage im Arbeitsrecht.
- Fristberechnung als Hilfe, keine Rechtsberatung: Sonderregeln einzelner Verfahren (z.B. Betreibung, Strafprozess, Steuern) prüfen.

## English

Swiss public holidays per canton (based on the Federal Office of Justice list), working-day arithmetic and deadline calculation following the Swiss Civil Procedure Code and Code of Obligations, including court holidays. Local, standard-library-only script; no network, no files written.

Licence: MIT.
