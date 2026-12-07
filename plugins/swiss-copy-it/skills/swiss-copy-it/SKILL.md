---
name: swiss-copy-it
description: Schreibt und prüft italienische Texte für die Schweiz (Tessin und Italienischbünden) – Schweizer Amts- und Geschäftsbegriffe (licenza di condurre, permesso di dimora, numero AVS, Sagl statt S.r.l., SA statt S.p.A., pigione, azione, posteggio), Schweizer Formate (CHF 1'250.50, Via Cantonale 12, 6900 Lugano, «…») und Geschäftskorrespondenz. Verwenden für jede italienischsprachige Mail, jeden Brief, Webtext, jede Offerte oder Stellenanzeige für die Schweiz, bei «italiano svizzero», Ticino, it-CH, und wenn ein italienischer Text für Schweizer Publikum geprüft oder übersetzt werden soll. Nicht verwenden, wenn der Text ausdrücklich für Italien bestimmt ist.
---

# Swiss Copy IT

Italienische Texte für die Schweiz schreiben und prüfen. Die Anleitung ist deutsch, der Text, den du schreibst, italienisch.

Alle Pfade (`references/…`, `scripts/…`) sind relativ zum Basisordner dieses Skills.

## Kernregeln (immer)

1. Stufe-1-Formen aus `references/lexikon.csv` nie verwenden (italienische Institutionen und Begriffe, die es in der Schweiz nicht gibt: patente di guida, codice fiscale, partita IVA, S.r.l., INPS …), immer den Schweizer Ersatz.
2. Stufe-2-Formen abwägen: Schweizer Fachbegriffe aus Gesetz und Detailhandel (pigione, azione, conteggio salariale, posteggio) im Geschäftston bevorzugen. Umgangssprachliche Helvetismen (tippare, natel, mappetta) in formellen Texten vermeiden; das Lexikon meldet sie als Hinweis.
3. Formate gemäss `references/formate.md`: CHF 1'250.50, Via Cantonale 12, 6900 Lugano, «…».
4. Korrespondenz gemäss `references/korrespondenz.md`: «Gentile Signora,» / «Egregio Signore,» und «Cordiali saluti».
5. Nie ändern: Eigennamen, Marken, wörtliche Zitate, italienische Institutionen in italienischem Kontext (z.B. eine Firma in Mailand bleibt «S.r.l.»). In Markdown und HTML solche Zeilen mit `<!-- it-ch-ignore -->` markieren; eine Datei mit `it-ch-ignore-file` in den ersten 5 Zeilen wird übersprungen.
6. Keine Fakten zu Recht, Fristen, Gebühren oder Preisen erfinden: Platzhalter wie `[termine secondo contratto]`.

## Prüfen mit dem Script

Wenn Code-Ausführung verfügbar ist:

```bash
python3 scripts/ch_lint.py --hints DATEI.md
printf '%s\n' "Testo da verificare" | python3 scripts/ch_lint.py --hints -
```

Exit 2 = Fehler (Stufe 1), zwingend korrigieren. Exit 1 = nur Hinweise (Stufe 2, Formate; nur mit `--hints`), abwägen. Exit 0 = sauber. Exit 3 = Aufruf- oder Lexikonfehler, dann von Hand prüfen.
Ohne Code-Ausführung: Kernregeln von Hand prüfen und `references/lexikon.csv` für Zweifelsfälle lesen.

Das Script findet Wörter und Wortgruppen aus dem Lexikon, Abkürzungen wie «SpA» nur in genau dieser Schreibung, das Eurozeichen, typografische Anführungszeichen “…” und Beträge mit Tausenderpunkt und Dezimalkomma. Ton, Datum und Telefonnummern bleiben Handarbeit.

## Review

Bei «prüf», «correggi», «rivedi» oder eingefügtem Text ohne Schreibauftrag: Script laufen lassen, Funde und eigene Beobachtungen als Tabelle (Stelle, Fund, Vorschlag, Grund), dann die korrigierte Fassung. Keine erfundenen Funde; was korrekt ist, bleibt.
