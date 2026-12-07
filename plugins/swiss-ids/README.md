# Swiss IDs

Prüft Schweizer Nummern und Codes mit Prüfziffer und Normalform: UID und MWST-Nummer, AHV-Nummer, IBAN und QR-IBAN, Postleitzahl und Kantone. Einzelwerte oder ganze Listen (ein Wert pro Zeile), Ausgabe als Text oder JSON.

## Installation

```
/plugin install swiss-ids@swiss-ai-toolkit
```

In claude.ai: `swiss-ids.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Das Script läuft dort nur, wenn die Code-Ausführung aktiv ist.

## Was ausgeführt wird

Claude startet `skills/swiss-ids/scripts/swiss_ids.py` lokal mit `python3` (3.9 oder neuer), nur beim Prüfen. Kein Hook. Das Script nutzt nur die Standardbibliothek, liest nur seine Argumente oder stdin, schreibt keine Dateien und ruft kein Netzwerk auf.

```bash
python3 plugins/swiss-ids/skills/swiss-ids/scripts/swiss_ids.py pruefen "CHE-123.456.788 MWST" 756.9217.0769.85 8000 GE
python3 plugins/swiss-ids/skills/swiss-ids/scripts/swiss_ids.py pruefen --json - < liste.txt
python3 plugins/swiss-ids/skills/swiss-ids/scripts/swiss_ids.py pruefziffer uid 12345678
```

| Exit | Bedeutung |
|---|---|
| 0 | alles gültig |
| 1 | nur Hinweise (z.B. Schreibweise, Länderpräfix bei der PLZ) |
| 2 | mindestens ein Fehler |
| 3 | Aufruffehler |

## Grenzen

- Nur formale Prüfung: kein Abgleich mit dem UID-Register, dem MWST-Register, Banken oder der Post.
- Postleitzahlen nur nach Format, ohne Ortsverzeichnis.
- AHV-Nummern sind Personendaten: Der Skill zeigt sie in Tabellen maskiert und schreibt sie nicht ungefragt in Dateien.

## English

Validates Swiss identifiers with check digits and canonical formatting: UID and VAT number, AHV/AVS social security number, IBAN and QR-IBAN, postcode and canton codes. Local, standard-library-only script; no network, no files written. Formal checks only, no register lookups.

Licence: MIT.
