# Changelog

## 0.3.0 – 2026-12-07

Vier neue Plugins, je in Version 0.1.0:

- **Swiss IDs**: UID und MWST-Nummer (Mod 11), AHV-Nummer (EAN-13), IBAN und QR-IBAN, Postleitzahl und Kantone prüfen, mit Prüfziffer und Normalform; Script `swiss_ids.py`.
- **Swiss Kalender**: Feiertage pro Kanton nach dem Verzeichnis des BJ, Ostern und bewegliche Feiertage, Werktage, Fristende nach Art. 142 ZPO und Art. 77 f. OR, optional Gerichtsferien; Script `kalender.py`.
- **Swiss Copy FR**: Französisch für die Westschweiz (septante, nonante, huitante regional, Schweizer Begriffe, Formate, Grussformeln); Script `ch_lint.py` mit Wortgruppen im Lexikon.
- **Swiss Copy IT**: Italienisch für das Tessin (licenza di condurre, Sagl, AVS, pigione, Formate, Korrespondenz); dasselbe Script `ch_lint.py`.

Infrastruktur:

- CI mit GitHub Actions: Tests unter Python 3.9 bis 3.13 (Linux, macOS; Windows nicht blockierend), SVG-Tests mit `qrbill`, Lexikon, Versionen und Doku-Lint; Zips als Build-Artefakt.
- Release-Workflow: Ein Tag `vX.Y.Z` baut die Zips aller Plugins und legt das GitHub-Release mit dem CHANGELOG-Abschnitt an.
- Neue Scripts `scripts/check_versions.py` und `scripts/check_docs.py`; Dependabot für GitHub Actions.
- CI und Release testen und paketieren alle Plugins unter `plugins/*`; CI prüft, dass `ch_lint.py` in FR und IT identisch ist.

## 0.2.0 – 2026-12-01

- Neues Plugin Swiss QR-Bill 0.1.0: Schweizer QR-Rechnungen nach SIX IG QR-bill 2.4 erstellen, prüfen und lesen (Skill, Script `qr_bill.py`, Packaging für claude.ai). Zahlteil als SVG optional mit `qrbill`.
- Swiss Copy Core bleibt bei 0.1.0.

Präzisierungen gegenüber der Spec von Swiss QR-Bill:

- Referenzen in Druckform (mit Leerzeichen) werden beim Einlesen der JSON zusammengezogen.
- `sprache` ausserhalb von de, fr, it, en ist ein Fehler.
- Länderpräfix der PLZ wird nur für CH, LI, FL, D, DE, A, AT, F, FR, I, IT gemeldet (lettische PLZ wie LV-1050 bleiben gültig).
- `erstellen` verlangt eine Eingabe mit Endung `.json`; `referenz` mit unbrauchbarer Eingabe ergibt Exit 2.
- `lesen` prüft die Zeichen des Datensatzes unverändert (ohne NFC-Normalisierung) und schliesst mit «Gültig.» bzw. «Gültig, mit Hinweisen.» ab (nicht mit `--json`).
- `referenz` prüft Eingaben, die schon eine vollständige Referenz sind (QRR: 27 Ziffern, SCOR: `RF` plus Prüfziffern), statt sie zu erzeugen: «gültig» (Exit 0) oder «Prüfziffer falsch» (Exit 2).
- Eine Basis, die schon eine gültige Creditor-Referenz ist, bleibt unverändert; eine ungültige RF-Referenz (oder eine Basis mit `RF` und zwei Ziffern am Anfang) ist ein Fehler.
- Prüfziffern von IBAN und SCOR müssen 02–98 sein; die IBAN braucht den Aufbau CH oder LI, 2 Prüfziffern, 5 Ziffern Bankenclearing und 12 Zeichen für das Konto.
- Ohne `qrbill` bricht `erstellen` mit Exit 3 ab, wenn ein altes `.svg` neben der JSON liegt (mit `--ueberschreiben` wird es gelöscht). Lehnt `qrbill` die Daten mit irgendeiner Ausnahme ab, gilt Exit 2 ohne geschriebene Datei.

## 0.1.0 – 2026-12-01

- Erste Version von Swiss Copy Core: Skill, Lexikon v1, Lint-Script, Claude-Code-Hook, Packaging für claude.ai.

Bewusste Abweichungen vom Umsetzungsplan:

- Lexikon in zwei Stufen: Stufe 1 ist ein Fehler (Exit 2), Stufe 2 nur ein Hinweis (Exit 1, nur mit `--hints`).
- Texte werden vor der Prüfung nach Unicode NFC normalisiert.
- HTML-Dateien: Tags werden maskiert, Attribute und Bezeichner lösen keine Funde aus.
- Aufruffehler ergeben Exit 3 (nicht argparse-Exit 2, das mit «Textfehler» kollidiert); im Hook-Modus nie ein Blockieren.
- Stufe-2-Policy: gemeindeutsche, aber verständliche Wörter nur als Hinweis; die etablierten Schweizer Begriffe (Velo, Ferien, Lohn, Tram, Offerte) setzt der Skill im geschäftlichen Ton.
- Hook-Meldung abhängig vom Dateityp: Marker `<!-- de-ch-ignore -->` nur für `.md` und `.html`; Zeilenmarker nur als eigenständiges Token.
- Das Eurozeichen wird nur als Hinweis gemeldet («CHF bzw. EUR»), die Währung wird nie still geändert.
- `package.sh` prüft Lexikon und Tests vor dem Zippen und packt nur versionierte Dateien.
