---
name: swiss-ids
description: Prüft Schweizer Nummern und Codes mit Prüfziffer und Normalform – UID und MWST-Nummer (CHE-123.456.789 MWST), AHV-Nummer (756.xxxx.xxxx.xx), IBAN und QR-IBAN, Postleitzahl und Kantonskürzel. Verwenden, wenn eine UID, MWST-Nummer, AHV-Nummer, Sozialversicherungsnummer, IBAN, Postleitzahl oder ein Kanton geprüft, korrigiert, formatiert oder aus einer Liste (CRM, Formular, CSV) validiert werden soll, auch auf Französisch oder Italienisch (IDE, numéro AVS, IDI, numero AVS).
---

# Swiss IDs

Schweizer Nummern prüfen, korrigieren und einheitlich schreiben.

Alle Pfade (`scripts/…`) sind relativ zum Basisordner dieses Skills.

## Grundregeln

1. Nie eine Prüfziffer schätzen oder von Hand rechnen, wenn Code-Ausführung verfügbar ist: immer das Script verwenden.
2. Nie eine Nummer erfinden oder «korrigieren», ohne das zu sagen. Ist die Prüfziffer falsch, den wahrscheinlichen Tippfehler nennen und den User entscheiden lassen.
3. Gültig heisst nur «formal richtig». Ob eine UID im Register steht, eine MWST-Nummer aktiv ist, eine IBAN existiert oder eine PLZ vergeben ist, prüft das Script nicht. Dafür auf die amtlichen Quellen verweisen: UID-Register `uid.admin.ch`, Bank, Post.
4. AHV-Nummern sind Personendaten, deren Verwendung das AHVG eigens regelt (Art. 153b ff. AHVG). Nicht in Antworten wiederholen, wenn es nicht nötig ist, nicht in Dateien schreiben, die der User nicht verlangt hat, und in Tabellen nur maskiert zeigen (756.****.****.85), ausser der User verlangt die volle Nummer.

## Script

```bash
python3 scripts/swiss_ids.py pruefen "CHE-123.456.788 MWST" "756.9217.0769.85" "CH44 3199 9123 0008 8901 2" 8000 GE
python3 scripts/swiss_ids.py pruefen --typ uid -  < liste.txt     # ein Wert pro Zeile
python3 scripts/swiss_ids.py pruefen --json WERT …                 # für Weiterverarbeitung
python3 scripts/swiss_ids.py pruefziffer uid 12345678              # → CHE-123.456.788
python3 scripts/swiss_ids.py pruefziffer ahv 756921707698          # → 756.9217.0769.85
python3 scripts/swiss_ids.py kantone
```

Exit 0 = alles gültig, 1 = nur Hinweise (z.B. Schreibweise), 2 = mindestens ein Fehler, 3 = Aufruffehler. Der Typ wird erkannt (UID beginnt mit CHE/ADM, AHV hat 13 Ziffern, IBAN beginnt mit Ländercode und Prüfziffern, PLZ hat 4 Ziffern, sonst Kanton); bei Mehrdeutigkeit `--typ` setzen.

Ohne Code-Ausführung: Regeln unten von Hand anwenden und klar sagen, dass die Prüfziffer nicht maschinell geprüft wurde.

## Regeln

| Typ | Normalform | Prüfung |
|---|---|---|
| UID | `CHE-123.456.788` | 8 Ziffern × Gewichte 5 4 3 2 7 6 5 4, Prüfziffer = 11 − (Summe mod 11); 11 → 0, 10 → Nummer ungültig |
| MWST-Nummer | `CHE-123.456.788 MWST` (fr. `TVA`, it. `IVA`) | wie UID; der Zusatz richtet sich nach der Sprache des Dokuments. Alte 6-stellige MWST-Nummern gelten seit 2014 nicht mehr |
| AHV-Nummer | `756.9217.0769.85` | 13 Ziffern, beginnt mit 756, Prüfziffer nach EAN-13. Alte 11-stellige Nummern (bis 2008) sind ungültig |
| IBAN CH/LI | `CH44 3199 9123 0008 8901 2` | 21 Zeichen, Modulo 97; Stellen 5–9 = Bankenclearing (IID). IID 30000–31999 = QR-IBAN, nur mit QR-Referenz verwendbar (Plugin swiss-qr-bill) |
| IBAN Ausland | Vierergruppen | Länge je Land, Modulo 97 |
| PLZ | `8000` | 4 Ziffern, ohne Länderpräfix (kein `CH-8000`). 9485–9498 = Liechtenstein |
| Kanton | `ZH` | 26 Kürzel; Namen auf Deutsch, Französisch und Italienisch werden erkannt. Liechtenstein ist kein Kanton |

## Abläufe

**Einzelne Nummer prüfen:** Script ausführen, Ergebnis in einem Satz nennen (gültig oder Fehler mit Grund), Normalform angeben.

**Liste prüfen (CRM-Export, CSV):** Spalte extrahieren, mit `pruefen -` oder `--json` prüfen und eine Tabelle zurückgeben: Zeile · Eingabe · Typ · Ergebnis · Normalform. Nur fehlerhafte Zeilen ausführlich kommentieren. Die Originaldatei nicht überschreiben; eine bereinigte Kopie nur auf Wunsch schreiben.

**Formular oder Code:** Wer Validierung in eigenen Code einbauen will, bekommt die Regel aus der Tabelle und, falls gewünscht, eine Implementierung in der Zielsprache. Testfälle aus `scripts/swiss_ids.py pruefziffer` ableiten, keine echten Personendaten als Testdaten verwenden.

## Grenzen

- Kein Registerabgleich (UID, MWST, Bank, Post) und kein Netzwerkzugriff.
- Postleitzahlen nur formal; keine Zuordnung PLZ → Ort oder Kanton.
- Keine Steuer- oder Rechtsberatung.
