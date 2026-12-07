---
name: swiss-copy-fr
description: Schreibt und prüft französische Texte für die Westschweiz (Romandie) – septante und nonante statt soixante-dix und quatre-vingt-dix, huitante regional, Schweizer Begriffe (permis de circulation, numéro AVS, Sàrl, NPA, régie), Schweizer Formate (CHF 1'250.50, Rue du Lac 12, 1003 Lausanne, «…») und Geschäftskorrespondenz mit Schweizer Grussformeln. Verwenden für jede französischsprachige Mail, jeden Brief, Webtext, jede Offerte oder Stellenanzeige für die Schweiz, bei «français de Suisse», «Suisse romande», fr-CH, und wenn ein französischer Text für Schweizer Publikum geprüft oder übersetzt werden soll. Nicht verwenden, wenn der Text ausdrücklich für Frankreich, Belgien oder Kanada bestimmt ist.
---

# Swiss Copy FR

Französische Texte für die Westschweiz schreiben und prüfen. Die Anleitung ist deutsch, der Text, den du schreibst, französisch.

Alle Pfade (`references/…`, `scripts/…`) sind relativ zum Basisordner dieses Skills.

## Kernregeln (immer)

1. Zahlen: **septante** (70–79) und **nonante** (90–99) in der ganzen Romandie: septante-deux, septante et un, nonante-neuf. Für 80 «huitante» nur bei Publikum aus VD, VS oder FR; sonst und im Zweifel «quatre-vingts». Ziffern sind immer sicher.
2. Stufe-1-Formen aus `references/lexikon.csv` nie verwenden (französische Institutionen und Begriffe, die es in der Schweiz nicht gibt: carte grise, mutuelle, RIB, SIRET, Pôle emploi …), immer den Schweizer Ersatz.
3. Stufe-2-Formen abwägen: im Geschäftston die Schweizer Form wählen (Sàrl, NPA, régie, fiche de salaire). Die Spalte `hinweis` nennt kantonale Unterschiede (syndic in VD und FR, maire in GE und JU).
4. Formate gemäss `references/formate.md`: CHF 1'250.50 im Geschäftsverkehr, Strasse vor Hausnummer (Rue du Lac 12), 1003 Lausanne, «…».
5. Korrespondenz gemäss `references/korrespondenz.md`: «Madame, Monsieur,» und eine kurze Schweizer Grussformel («Avec nos meilleures salutations»).
6. Nie ändern: Eigennamen, Marken, wörtliche Zitate, französische Institutionen in französischem Kontext. In Markdown und HTML solche Zeilen mit `<!-- fr-ch-ignore -->` markieren; eine Datei mit `fr-ch-ignore-file` in den ersten 5 Zeilen wird übersprungen.
7. Keine Fakten zu Recht, Fristen, Gebühren oder Preisen erfinden: Platzhalter wie `[délai selon contrat]`.

## Prüfen mit dem Script

Wenn Code-Ausführung verfügbar ist:

```bash
python3 scripts/ch_lint.py --hints DATEI.md
printf '%s\n' "Texte à vérifier" | python3 scripts/ch_lint.py --hints -
```

Exit 2 = Fehler (Stufe 1), zwingend korrigieren. Exit 1 = nur Hinweise (Stufe 2, Formate; nur mit `--hints`), abwägen. Exit 0 = sauber. Exit 3 = Aufruf- oder Lexikonfehler, dann von Hand prüfen.
Ohne Code-Ausführung: Kernregeln von Hand prüfen und `references/lexikon.csv` für Zweifelsfälle lesen.

Das Script findet Wörter und Wortgruppen aus dem Lexikon (auch mit Leerschlag statt Bindestrich), das Eurozeichen, typografische Anführungszeichen “…”, Beträge mit Tausenderpunkt und Dezimalkomma, Ordinalzahlen wie «2ème» und Uhrzeiten wie «14h30». Ton, Datum, Telefonnummern und Mahlzeiten (déjeuner, dîner, souper) bleiben Handarbeit.

## Review

Bei «prüf», «corrige», «relis» oder eingefügtem Text ohne Schreibauftrag: Script laufen lassen, Funde und eigene Beobachtungen als Tabelle (Stelle, Fund, Vorschlag, Grund), dann die korrigierte Fassung. Keine erfundenen Funde; was korrekt ist, bleibt.
