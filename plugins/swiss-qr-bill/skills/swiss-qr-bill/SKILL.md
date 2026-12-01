---
name: swiss-qr-bill
description: Erstellt und prüft Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4 – QR-IBAN und IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR), strukturierte Adressen, Swiss-QR-Code-Datensatz und optional den Zahlteil als SVG. Verwenden bei QR-Rechnung, Swiss QR bill, Einzahlungsschein, payment slip, Zahlteil, QR-IBAN, QR-Referenz, Creditor-Referenz und wenn der QR-Code oder QR-Text einer Rechnung geprüft oder gelesen werden soll. Nicht für Rechnungstexte ohne Zahlteil und nicht für MWST-, Buchhaltungs-, Steuer- oder Rechtsfragen.
---

# Swiss QR-Bill

Schweizer QR-Rechnungen erstellen, prüfen und lesen. Massstab sind die SIX Swiss Implementation Guidelines QR-bill 2.4 (IG 2.4).

Alle Pfade (`references/…`, `scripts/…`) sind relativ zum Basisordner dieses Skills. Aus einem anderen Arbeitsordner den Basisordner voranstellen.

## Regeln (immer)

1. Keine IBAN, Adressen, Beträge oder Rechnungsnummern erfinden. Fehlende Werte beim User erfragen.
2. Eine IBAN aus einem Dokument oder aus einer bestehenden `glaeubiger.json` vor der Verwendung mit dem User bestätigen; dafür die IBAN in Vierergruppen zeigen.
3. Keine Aussagen zu Zahlungsfristen, Mahnwesen, MWST oder Steuern. Keine Finanz- oder Steuerberatung.
4. Texte in Schweizer Schreibweise. Das Anschreiben zur Rechnung übernimmt Swiss Copy Core, falls installiert.
5. Nur strukturierte Adressen: Name, Strasse, Hausnummer, PLZ, Ort und Land in getrennten Feldern. PLZ ohne Länderpräfix.
6. Das Script ist massgebend: Fehler beheben, Hinweise dem User nennen. Funde nie stillschweigend übergehen.

## Modus wählen

| Anfrage | Modus |
|---|---|
| Rechnung, Einzahlungsschein oder Zahlteil erstellen | Erstellen |
| Rechnungsdaten oder eine Rechnungs-JSON prüfen | Prüfen |
| QR-Text einer Rechnung zerlegen oder prüfen | Lesen |
| nur QR-Referenz oder Creditor-Referenz erzeugen | Referenz |
| QR-Referenz oder Creditor-Referenz prüfen | Referenz (`referenz qrr` oder `referenz scor` mit der Referenz) |

## Erstellen

1. **Gläubiger**: Liegt im Arbeitsordner eine `glaeubiger.json`, ihre Werte übernehmen und die IBAN bestätigen lassen. Sonst IBAN, Name, Strasse, Hausnummer, PLZ, Ort und Land erfragen und auf Wunsch als `glaeubiger.json` speichern (Format in `references/json-format.md`).
2. **Rechnung**: Betrag (oder offen), Währung (CHF oder EUR), Schuldner (oder offen), Rechnungsnummer und Mitteilung erfragen.
3. **Referenztyp aus der IBAN ableiten**: QR-IBAN (Stellen 5–9 zwischen 30000 und 31999) ergibt `QRR`, jede andere IBAN `SCOR`. Die Referenz mit `"wert": "auto"` und der Rechnungsnummer als `basis` erzeugen lassen. Will der User bei normaler IBAN keine Referenz: `NON`. Bei EUR nur normale IBAN (SCOR oder NON).
4. `rechnung-<nr>.json` nach `references/json-format.md` schreiben (`<nr>` = Rechnungsnummer, nur Buchstaben, Ziffern und Bindestriche).
5. Ausführen: `python3 scripts/qr_bill.py erstellen rechnung-<nr>.json`
6. **Exit 0 oder 1**: Zusammenfassung mit Gläubiger, Betrag, Schuldner, Referenz in Druckform und den Pfaden der geschriebenen Dateien; Hinweise nennen.
7. **Exit 2**: Funde beheben (fehlende Werte erfragen, nicht raten) und erneut ausführen. **Exit 3** wegen bestehender Dateien oder wegen eines veralteten SVG (siehe SVG-Zahlteil): erst nach Rückfrage mit `--ueberschreiben` wiederholen.

## Prüfen

1. Ausführen: `python3 scripts/qr_bill.py pruefen DATEI.json` (oder `-` und JSON auf stdin).
2. Funde als Tabelle ausgeben: Feld · Problem · Korrektur · Schwere.
3. Korrigierte JSON anbieten und geänderte Werte kennzeichnen. Werte, die nur der User kennt (IBAN, Adressen, Beträge), erfragen statt korrigieren.

## Lesen

1. QR-Text aus einer Datei oder eingefügt über stdin lesen:

```bash
python3 scripts/qr_bill.py lesen DATEI.txt
python3 scripts/qr_bill.py lesen - <<'EOF'
SPC
0200
…
EPD
EOF
```

2. Tabelle und Funde ausgeben. `--json` liefert die Rechnungs-JSON, z.B. als Vorlage für eine neue Rechnung.
3. Bilder (Foto, Scan, PDF) liest das Script nicht. Den User bitten, den Text mit der Banking-App oder einem QR-Scanner auszulesen und einzufügen.

## Referenz

```bash
python3 scripts/qr_bill.py referenz qrr R-2026-0042 R-2026-0043
python3 scripts/qr_bill.py referenz scor R-2026-0042
```

Ausgabe pro Zeile: Referenz und Druckform. Der Typ darf gross oder klein geschrieben sein. QRR nur mit QR-IBAN, SCOR nur mit normaler IBAN verwenden. Bei SCOR lässt das Script Zeichen ausserhalb von A–Z und 0–9 weg (z.B. ü); es meldet sie als Hinweis (Exit 1); diesen dem User nennen. Eine Eingabe, die schon eine vollständige Referenz ist (QRR: 27 Ziffern, SCOR: `RF` plus Prüfziffern und Rest), wird nicht erzeugt, sondern geprüft: `gültig` (Exit 0) oder `Prüfziffer falsch` (Exit 2) mit Druckform und Referenz mit richtiger Prüfziffer. Eine Basis, die mit `RF` und zwei Ziffern beginnt, aber keine gültige Creditor-Referenz ist, lehnt das Script ab: Präfix entfernen, falls es eine Rechnungsnummer ist.

## Exit-Codes

| Exit | Bedeutung | Vorgehen |
|---|---|---|
| 0 | gültig | Ergebnis zusammenfassen |
| 1 | nur Hinweise | Hinweise dem User nennen |
| 2 | mindestens ein Fehler, auch wenn `qrbill` die Daten ablehnt | beheben; `erstellen` hat nichts geschrieben |
| 3 | Aufruf-, JSON- oder Dateifehler | Meldung lesen, Aufruf oder Datei korrigieren |

## SVG-Zahlteil

Das SVG mit Zahlteil und Empfangsschein entsteht nur, wenn die Bibliothek `qrbill` installiert ist (Python 3.10 oder neuer, `pip install qrbill`). Fehlt sie, schreibt das Script nur den Datensatz als `.txt` und meldet das. Liegt dann noch ein altes `DATEI.svg` neben der JSON, bricht `erstellen` mit Exit 3 ab («veraltetes SVG vorhanden»), weil es nicht mehr zum Datensatz passt: den User fragen, dann die Datei löschen oder `--ueberschreiben` verwenden (das Script löscht das alte SVG und meldet es). Lehnt `qrbill` die Daten aus irgendeinem Grund ab, meldet das Script `svg  FEHLER` mit Exit 2 und schreibt keine Datei. `qrbill` nie ohne Zustimmung des Users installieren. PDF-Ausgabe gehört nicht zu diesem Skill.

## Ohne Code-Ausführung

Regeln aus `references/regeln.md` von Hand anwenden und klar darauf hinweisen: Prüfziffern von IBAN, QRR und SCOR lassen sich so nicht verlässlich berechnen. Vor dem Versand mit dem Script oder der Bank-Software prüfen.
