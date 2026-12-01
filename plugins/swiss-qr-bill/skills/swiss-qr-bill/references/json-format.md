# Rechnungs-JSON

UTF-8, deutsche Feldnamen. Alle Werte sind Text in Anführungszeichen, auch Betrag, PLZ und Hausnummer. Leerraum am Rand wird entfernt, Texte werden nach NFC normalisiert.

## Felder

| Feld | Pflicht | Inhalt |
|---|---|---|
| `glaeubiger` | ja | Adresse (siehe unten) plus `iban`; die IBAN darf Leerzeichen enthalten |
| `betrag` | nein | z.B. `"1250.50"`; leer oder fehlend = Betrag offen |
| `waehrung` | ja | `"CHF"` oder `"EUR"` |
| `schuldner` | nein | Adresse; fehlend oder `{}` = Schuldner offen; ein Objekt, dessen Felder alle leer sind, gilt ebenfalls als offen (mit Hinweis «Schuldner offen») |
| `referenz.typ` | ja | `"QRR"`, `"SCOR"` oder `"NON"` (Kleinschreibung wird akzeptiert) |
| `referenz.wert` | bei QRR/SCOR (oder `auto`) | fertige Referenz (wird geprüft, Leerzeichen der Druckform werden entfernt) oder `"auto"` |
| `referenz.basis` | bei `auto` | Rechnungsnummer, aus der die Referenz entsteht |
| `mitteilung` | nein | unstrukturierte Mitteilung, z.B. `"Rechnung R-2026-0042"` |
| `rechnungsinfo` | nein | strukturierte Rechnungsinformationen, beginnt mit `//` |
| `alternativverfahren` | nein | Liste mit höchstens 2 Texten |
| `sprache` | nein | `"de"` (Standard), `"fr"`, `"it"`, `"en"`; nur für das SVG |

**Adresse**: `name`, `strasse`, `hausnummer`, `plz`, `ort`, `land` (ISO 3166-1, zwei Grossbuchstaben). Pflicht sind `name`, `plz`, `ort`, `land`.

**`"wert": "auto"`**:
- `QRR`: alle Ziffern aus `basis`, links mit Nullen auf 26 Stellen aufgefüllt, plus Prüfziffer. Aus `R-2026-0042` wird `000000000000000000202600427`.
- `SCOR`: alle Buchstaben und Ziffern aus `basis`, gross geschrieben, höchstens 21 Zeichen, mit `RF` und Prüfziffern davor. Aus `R-2026-0042` wird `RF15R20260042`. Buchstaben ausserhalb von A–Z (z.B. ü) entfallen mit einem Hinweis auf `referenz.basis`. Ist `basis` schon eine vollständige, gültige Creditor-Referenz, bleibt sie unverändert. Beginnt `basis` mit `RF` und zwei Ziffern, ist aber keine gültige Creditor-Referenz, meldet das Script einen Fehler (RF-Präfix entfernen, falls es eine Rechnungsnummer ist).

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
