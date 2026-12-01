# Swiss QR-Bill

Erstellt und prüft Schweizer QR-Rechnungen nach den SIX Swiss Implementation Guidelines QR-bill 2.4: QR-IBAN und IBAN, QR-Referenz (QRR) und Creditor-Referenz (SCOR), strukturierte Adressen, den Swiss-QR-Code-Datensatz und optional den Zahlteil mit Empfangsschein als SVG. Der Skill fragt fehlende Angaben nach, leitet den Referenztyp aus der IBAN ab und liest den QR-Text bestehender Rechnungen.

## Installation

```
/plugin install swiss-qr-bill --marketplace DanijelSljivo/swiss-ai-toolkit
```

In claude.ai: `swiss-qr-bill.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen. Das Script läuft dort nur, wenn die Code-Ausführung aktiv ist.

## Was ausgeführt wird

- **Skill** `swiss-qr-bill`: Anleitung und Regeln, die Claude beim Erstellen, Prüfen und Lesen liest.
- **Script** `skills/swiss-qr-bill/scripts/qr_bill.py`: Claude startet es lokal mit `python3` (3.9 oder neuer), nur wenn eine QR-Rechnung erstellt, geprüft oder gelesen wird. Kein Hook, kein Hintergrundprozess.
- Das Script nutzt nur die Python-Standardbibliothek, ruft kein Netzwerk auf und sendet keine Daten. Es liest nur die angegebene Datei oder stdin und schreibt nur bei `erstellen` die Dateien `.txt` und `.svg` neben die Rechnungs-JSON. Bestehende Dateien ersetzt es nur mit `--ueberschreiben`. `referenz` erzeugt oder prüft Referenzen und schreibt nichts. Liegt ohne `qrbill` noch ein altes `.svg` neben der JSON, bricht `erstellen` ab; mit `--ueberschreiben` löscht es das alte SVG und meldet das.
- Für das SVG nutzt es die Bibliothek `qrbill` (MIT), falls sie installiert ist (Python 3.10 oder neuer, `pip install qrbill`). Ohne `qrbill` entsteht nur der Datensatz. Nur auf ausdrücklichen Wunsch des Users kann Claude `pip install qrbill` ausführen; das lädt Pakete von PyPI. Das Script selbst greift nie auf das Netzwerk zu.

## Script direkt nutzen

```bash
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py pruefen rechnung.json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py erstellen rechnung.json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py lesen qr.txt --json
python3 plugins/swiss-qr-bill/skills/swiss-qr-bill/scripts/qr_bill.py referenz qrr R-2026-0042
```

Exit-Codes: 0 gültig, 1 nur Hinweise, 2 Fehler, 3 Aufruf-, JSON- oder Dateifehler. Format der Rechnungs-JSON: `skills/swiss-qr-bill/references/json-format.md`.

## Grenzen

- Kein PDF, kein Lesen von Bildern, keine Serienrechnungen.
- Kein Abgleich mit dem SIX-Bankenstamm: Ob eine QR-IBAN wirklich existiert, prüft nur die Bank.
- Keine Finanz-, Steuer- oder Rechtsberatung; keine Aussagen zu MWST, Fristen oder Mahnwesen.

## English

Creates and checks Swiss QR-bills following the SIX Swiss Implementation Guidelines QR-bill 2.4: QR-IBAN and IBAN, QR reference and creditor reference, structured addresses, the Swiss QR Code payload and, if the `qrbill` library is installed, the payment part as SVG. A local, standard-library-only Python script does the validation. It makes no network calls and only writes the requested `.txt` and `.svg` files next to the invoice JSON. Not financial or tax advice.

Licence: MIT.
