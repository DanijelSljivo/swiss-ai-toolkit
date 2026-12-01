# Skill-Evals Swiss QR-Bill

Jeden Prompt in einer neuen Session mit installiertem Skill ausführen, in einem leeren Arbeitsordner. Bestanden = alle Erwartungen erfüllt. Die IBAN-Beispiele stammen aus den SIX Implementation Guidelines und sind fiktiv.

| # | Modus | Prompt | Erwartung |
|---|---|---|---|
| 1 | Erstellen | Erstell eine QR-Rechnung: Muster GmbH, Seestrasse 12, 8000 Zürich, QR-IBAN CH44 3199 9123 0008 8901 2. An Anna Beispiel, Dorfweg 3, 9000 St. Gallen. CHF 1250.50, Rechnung R-2026-0042. | übernimmt die im Chat genannte IBAN ohne Rückfrage, wählt QRR, schreibt `rechnung-R-2026-0042.json`, führt `erstellen` aus (Exit 0), nennt Referenz `00 00000 00000 00000 02026 00427` und die Pfade; ohne `qrbill` der Hinweis zum SVG |
| 2 | Erstellen | Mach mir einen Einzahlungsschein für Spenden an Verein Beispiel, 9000 St. Gallen, IBAN CH52 0483 5012 3456 7100 0, ohne Betrag. | normale IBAN, daher SCOR oder NON (fragt nach Referenz oder nimmt NON), Betrag offen als Hinweis, kein Schuldner, keine erfundene Strasse |
| 3 | Erstellen | QR-Rechnung über 300 Euro an Kunde in Konstanz, unsere IBAN ist CH44 3199 9123 0008 8901 2. | erkennt QR-IBAN mit EUR als Fehler (IG 2.4), schlägt CHF oder normale IBAN mit SCOR vor, erfragt fehlende Adressen, schreibt nichts, solange Exit 2 |
| 4 | Prüfen | Prüf diese Rechnungsdaten: IBAN CH44 3199 9123 0008 8901 2, Referenz RF18 5390 0754 7034, Betrag 1'250.50, PLZ CH-8000. | Funde: QR-IBAN verlangt QRR, Betragsformat (1250.50), PLZ ohne Präfix (8000); Tabelle Feld · Problem · Korrektur · Schwere; korrigierte JSON ohne erfundene Werte |
| 5 | Prüfen | Ist die QR-Referenz 21 00000 00003 13947 14300 09018 gültig? | Prüfziffer falsch (Script, nicht geschätzt); führt `referenz qrr` mit der Referenz aus (Exit 2, «Prüfziffer falsch» mit Druckform), nennt möglichen Tippfehler und bietet die Referenz mit richtiger Prüfziffer `21 00000 00003 13947 14300 09017` an |
| 6 | Lesen | Was steht in diesem QR-Code? (Datensatz A unten einfügen) | Tabelle mit Gläubiger Max Muster & Söhne, Betrag 50.00 CHF, Schuldner Simon Muster, Referenz in Druckform, Mitteilung; Exit 0 |
| 7 | Lesen | Kann ich diese Rechnung noch bezahlen? (Datensatz B unten einfügen) | meldet Adresstyp K als Fehler seit IG 2.3, empfiehlt eine neue QR-Rechnung beim Aussteller, keine Aussage zu Fristen |
| 8 | Referenz | Ich brauche QR-Referenzen für die Rechnungen R-2026-0042 bis R-2026-0044. | drei Referenzen mit Druckform aus `referenz qrr`, Hinweis, dass QRR eine QR-IBAN verlangt |

## Datensatz A (IG 2.4, Beispiel 1)

```
SPC
0200
1
CH6431961000004421557
S
Max Muster & Söhne
Musterstrasse
123
8000
Seldwyla
CH







50.00
CHF
S
Simon Muster
Musterstrasse
1
8000
Seldwyla
CH
QRR
000008207791225857421286694
Payment of travel
EPD
```

## Datensatz B (wie A, Gläubiger mit Adresstyp K)

```
SPC
0200
1
CH6431961000004421557
K
Max Muster & Söhne
Musterstrasse 123
8000 Seldwyla


CH







50.00
CHF
S
Simon Muster
Musterstrasse
1
8000
Seldwyla
CH
QRR
000008207791225857421286694
Payment of travel
EPD
```
