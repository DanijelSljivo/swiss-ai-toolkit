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
| 32 | Rechnungsinformationen | Pflicht (darf leer sein), sobald ein Alternativverfahren folgt; sonst nur bei Rechnungsinfo |
| 33–34 | Alternativverfahren | höchstens 2 |

Gesamtlänge höchstens 997 Zeichen inklusive Zeilenumbrüche (§6); das Script zählt UTF-8-Bytes, die strengere Auslegung.

## Konto und Referenz

- **IBAN**: 21 Zeichen in Grossbuchstaben, Land CH oder LI, danach 2 Prüfziffern (02–98; 00, 01 und 99 sind nicht vergeben), 5 Ziffern Bankenclearing (IID) und 12 Zeichen A–Z oder 0–9 für das Konto; Prüfsumme Modulo 97 = 1 (§2.9). Kleingeschriebene IBAN im QR-Text meldet das Script als Fehler; in der Rechnungs-JSON schreibt es sie gross.
- **QR-IBAN**: IID (Stellen 5–9) zwischen 30000 und 31999 (§2.8). Verlangt Referenztyp `QRR` und Währung `CHF` (§2.10, §4.3.2).
- **Normale IBAN**: nur `SCOR` oder `NON` (Zeile 28).
- **QRR**: 27 Ziffern, die letzte ist die Prüfziffer (Modulo 10 rekursiv, Anhang B); nicht nur Nullen; nur CHF (§2.12.1). Druckform: `21 00000 00003 13947 14300 09017`.
- **SCOR** (ISO 11649): `RF` + 2 Prüfziffern + 1 bis 21 Zeichen A–Z und 0–9, insgesamt 5 bis 25 Zeichen; Prüfziffern 02–98, Modulo 97 = 1 (§2.12.2). Druckform in Vierergruppen: `RF18 5390 0754 7034`.
- **NON**: Referenz leer.
- **EUR**: seit IG 2.4 nur normale IBAN mit `SCOR` oder `NON`. Schuldner und Mitteilung werden bei EUR nicht garantiert weitergeleitet (Zeilen 23 und 30).

## Adressen (§4.3.1)

- Nur strukturierte Adressen (Typ `S`). Typ `K` (kombinierte Adresszeilen) ist seit IG 2.3 nicht mehr erlaubt.
- Pflicht: Name, PLZ, Ort, Land. Strasse und Hausnummer sind freiwillig.
- Höchstlängen: Name 70, Strasse 70, Hausnummer 16, PLZ 16, Ort 35 Zeichen.
- Land: zwei Grossbuchstaben nach ISO 3166-1, z.B. `CH`, `LI`, `DE`.
- PLZ ohne Länderpräfix: `8000`, nicht `CH-8000`, `CH 8000` oder `CH8000`. Das Script meldet den Präfix für CH, LI und FL auch ohne Bindestrich, wenn genau 4 Ziffern folgen (so bleibt die britische PLZ `CH1 1AA` gültig), für D, DE, A, AT, F, FR, I und IT nur mit Bindestrich. Ausländische PLZ mit eigenem Bindestrich (z.B. `LV-1050`) bleiben gültig.
- Hausnummer im Feld Strasse wird toleriert, gehört aber ins Feld Hausnummer. Ein Postfach steht im Feld Strasse (`Postfach 1234`, `Case postale 12`, `Casella postale 5`, `P.O. Box 77`); dafür gibt das Script keinen Hinweis.

## Betrag und Währung

- Leer (Betrag offen) oder Punkt als Dezimaltrenner, genau zwei Dezimalstellen, ohne Tausendertrenner und führende Nullen: `0.01` bis `999999999.99`.
- `0.00` nur für Avisierungen mit der Mitteilung `NICHT ZUR ZAHLUNG VERWENDEN` (fr: `NE PAS UTILISER POUR LE PAIEMENT`, it: `NON UTILIZZARE PER IL PAGAMENTO`, en: `DO NOT USE FOR PAYMENT`, rm: `BETG DUVRAR PER IL PAJAMENT`), §4.4.
- Währung `CHF` oder `EUR`.

## Zeichen und Längen (§4.1.1, Tabelle 8)

- Erlaubt: U+0020–U+007E, U+00A0–U+017F, U+0218–U+021B und U+20AC (Eurozeichen). Damit sind Umlaute, Akzente und die meisten lateinischen Sonderzeichen erlaubt, Emojis, Zeilenumbrüche und Tabulatoren nicht.
- Geschütztes Leerzeichen (U+00A0) und weicher Trennstrich (U+00AD) sind erlaubt, aber meist unbeabsichtigt: das Script gibt einen Hinweis.
- Zeichenlängen zählen Unicode-Zeichen nach NFC-Normalisierung.
- Werte nicht mit Leerzeichen auffüllen (§4.1.3); Leerzeichen am Rand vermeiden. Die JSON-Eingabe befreit das Script davon; beim Lesen eines QR-Textes meldet es «Leerzeichen am Rand» als Hinweis mit der Zeilennummer.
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
| `glaeubiger.iban` | Pflichtfeld fehlt / IBAN in Grossbuchstaben schreiben / N Zeichen, verlangt sind 21 / nur Konten in CH oder LI / Aufbau ungültig / Prüfziffern 00, 01 und 99 nicht erlaubt / Prüfsumme falsch | IBAN beim User erfragen, Tippfehler suchen |
| `referenz.typ` | QR-IBAN verlangt Referenztyp QRR | `QRR` mit `"wert": "auto"` |
| `referenz.typ` | QRR nur mit QR-IBAN | `SCOR` oder `NON` |
| `referenz.typ` | muss QRR, SCOR oder NON sein | Typ korrigieren |
| `referenz.wert` | QR-Referenz fehlt / braucht 27 Ziffern / nur Nullen / Prüfziffer falsch | `"wert": "auto"` mit `basis` |
| `referenz.wert` | Creditor-Referenz fehlt oder ungültig (auch Prüfziffern 00, 01, 99, Kleinbuchstaben) | `"wert": "auto"` mit `basis` |
| `referenz.wert` | bei NON muss die Referenz leer sein | Wert leeren |
| `referenz.wert` | «auto» nur bei Typ QRR oder SCOR | Wert leeren oder Typ ändern |
| `referenz.basis` | keine Referenz erzeugbar | Rechnungsnummer mit Ziffern (QRR, höchstens 26) oder Buchstaben und Ziffern (SCOR, höchstens 21) |
| `waehrung` | muss CHF oder EUR sein / QR-IBAN und QR-Referenz nur in CHF | CHF oder normale IBAN mit SCOR |
| `betrag` | Format ungültig / 0.00 nur mit Mitteilung «NICHT ZUR ZAHLUNG VERWENDEN» | z.B. `1250.50` oder leer |
| `*.name`, `*.plz`, `*.ort`, `*.land` | Pflichtfeld fehlt | Wert erfragen |
| `*.plz` | PLZ ohne Länderpräfix | Präfix entfernen (auch `CH8000`; britische PLZ wie `CH1 1AA` bleiben gültig) |
| `*.land` | kein Ländercode nach ISO 3166-1 | z.B. `CH` |
| beliebiges Textfeld | N Zeichen, höchstens M / unerlaubtes Zeichen | kürzen, Zeichen ersetzen |
| `mitteilung` | Mitteilung und Rechnungsinfo zusammen mehr als 140 Zeichen | kürzen |
| `rechnungsinfo` | muss mit // beginnen | Syntax prüfen |
| `alternativverfahren` | mehr als 2 Einträge / leerer Eintrag / zu lang | kürzen |
| `sprache` | muss de, fr, it oder en sein | Sprache wählen |
| `datensatz` | N Bytes, höchstens 997 | Mitteilung oder Adressen kürzen |
| `datensatz` | Zeilen fehlen, zu viele Zeilen, nur CR, gemischte Zeilenumbrüche | QR-Text vollständig und unverändert kopieren |
| `zeile N` | falscher Kopf (`SPC`, `0200`, `1`, `EPD`), Adresstyp K, endgültiger Zahlungsempfänger nicht leer | QR-Rechnung beim Aussteller neu verlangen |
| `svg` | qrbill lehnt die Daten ab (jede Ausnahme von qrbill, nicht nur ValueError) | Meldung prüfen; es wurde nichts geschrieben. Eine defekte qrbill-Installation gilt wie «nicht installiert» |

Weitere Meldungen: `erstellen` bricht mit Exit 3 ab, wenn `.txt` oder `.svg` schon existieren (ohne `--ueberschreiben`) oder wenn ohne `qrbill` ein altes `.svg` neben der JSON liegt («veraltetes SVG vorhanden»).

Hinweise (Exit 1): Betrag offen, Schuldner offen (Schuldner-Objekt ohne Inhalt), Hausnummer im Feld Strasse, geschütztes Leerzeichen, weicher Trennstrich, EUR mit Schuldner oder Mitteilung, unbekanntes Feld in der JSON, entfernte Zeichen bei SCOR-Erzeugung, Leerzeichen am Rand beim Lesen.
