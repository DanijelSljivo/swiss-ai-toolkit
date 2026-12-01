# Changelog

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
