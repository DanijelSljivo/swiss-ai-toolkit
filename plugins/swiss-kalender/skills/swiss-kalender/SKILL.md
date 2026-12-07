---
name: swiss-kalender
description: Berechnet Schweizer Feiertage pro Kanton (inkl. Ostern, Auffahrt, Pfingstmontag, Fronleichnam, Jeûne genevois, Näfelser Fahrt), Werktage und Fristenden mit Verschiebung über Wochenende und Feiertag sowie optional Gerichtsferien nach ZPO. Verwenden bei Fragen wie «ist der 1. Mai in Zürich frei», «Feiertage 2027 im Kanton Luzern», «10 Werktage ab heute», «wann läuft die 30-tägige Frist ab», «Liefertermin in Werktagen», Ferien- und Einsatzplanung sowie Mahn-, Zahlungs- und Kündigungsfristen, auch auf Französisch oder Italienisch (jours fériés, délai, giorni festivi, termine).
---

# Swiss Kalender

Feiertage, Werktage und Fristen für die 26 Kantone berechnen.

Alle Pfade (`scripts/…`) sind relativ zum Basisordner dieses Skills.

## Grundregeln

1. Daten nie im Kopf rechnen, wenn Code-Ausführung verfügbar ist: Ostern, bewegliche Feiertage und Fristen immer mit dem Script bestimmen.
2. Den Kanton immer klären. Feiertage sind Sache der Kantone; nur der 1. August gilt landesweit. Ist der Kanton unklar, nachfragen oder die Rechnung für die genannten Kantone zeigen.
3. Bei Fristen das auslösende Ereignis (z.B. Zustellung, Rechnungsdatum) und die Art der Frist nennen lassen. Keine Rechtsberatung: Das Script rechnet nach den allgemeinen Regeln; ob eine Sonderregel gilt (z.B. Betreibungsferien nach SchKG, vertragliche Fristen, Zustellfiktion bei eingeschriebener Post), muss der User oder eine Fachperson klären. Das im Ergebnis kurz erwähnen.
4. Tage, die nur in einzelnen Gemeinden oder nur halbtags gelten, als «teilweise» kennzeichnen und nicht verschweigen.

## Script

```bash
python3 scripts/kalender.py feiertage ZH 2027                 # Liste mit Wochentag
python3 scripts/kalender.py feiertage TI 2027 --json
python3 scripts/kalender.py ist-feiertag 2027-05-01 BS
python3 scripts/kalender.py werktage 2026-12-23 10 LU          # 10 Werktage danach (negativ: davor)
python3 scripts/kalender.py zwischen 2027-01-01 2027-03-31 GE  # Werktage im Zeitraum, beide Tage inklusive
python3 scripts/kalender.py frist 2027-03-15 30 tage BE        # Fristende ab Zustellung am 15.3.
python3 scripts/kalender.py frist 2027-03-15 1 monate BE
python3 scripts/kalender.py frist 2026-12-10 10 tage ZH --stillstand-zpo
```

Datum als `2027-03-15` oder `15.3.2027`. Exit 0 = ok, 2 = ungültiges Datum oder unbekannter Kanton, 3 = Aufruffehler.

Ohne Code-Ausführung: `references/feiertage.md` lesen, Ostern aus einer verlässlichen Quelle nehmen und klar sagen, dass von Hand gerechnet wurde.

## Was das Script rechnet

- **Feiertage:** gemäss Verzeichnis des Bundesamts für Justiz (Stand 1.1.2011), beide Kategorien (gesetzlich anerkannt und wie gesetzliche Feiertage behandelt), dazu der 1. August. Details und Sonderfälle in `references/feiertage.md`.
- **Werktage:** Montag bis Freitag ohne die ganztägigen Feiertage des Kantons. Teilweise geltende Tage zählen als Werktag, ausser mit `--mit-teilweisen`.
- **Fristen:** Beginn am Tag nach dem auslösenden Ereignis. Tage werden gezählt; Wochen und Monate enden am Tag mit derselben Bezeichnung bzw. Zahl (fehlt er im Monat, am letzten Tag des Monats). Fällt das Ende auf einen Samstag, Sonntag oder Feiertag des Kantons, endet die Frist am nächsten Werktag (Art. 142 ZPO, Art. 78 OR, Bundesgesetz über den Fristenlauf an Samstagen). `--stillstand-zpo` lässt die Gerichtsferien nach Art. 145 ZPO und Art. 46 BGG aus (7 Tage vor bis 7 Tage nach Ostern, 15. Juli bis 15. August, 18. Dezember bis 2. Januar).

## Antwort

- Ergebnis zuerst, mit Wochentag: «Die Frist endet am Montag, 21. Dezember 2026.»
- Danach in einer Zeile, warum (Verschiebung wegen Sonntag, Feiertag oder Gerichtsferien).
- Bei Listen eine Tabelle: Datum · Wochentag · Feiertag · Hinweis.
- Datumsformat nach Schweizer Schreibweise (siehe Plugin swiss-copy-core): 21. Dezember 2026, in Tabellen 21.12.2026.

## Grenzen

- Stand des BJ-Verzeichnisses 2011; spätere kantonale Änderungen sind nicht automatisch enthalten. Bei wichtigen Fristen auf die kantonale Rechtsquelle verweisen.
- Keine kommunalen Feiertage (z.B. Sechseläuten, Knabenschiessen), keine Betreibungsferien (SchKG), keine Schulferien.
- Keine Rechtsberatung.
