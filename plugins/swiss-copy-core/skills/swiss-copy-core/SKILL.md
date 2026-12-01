---
name: swiss-copy-core
description: Schreibt und prüft deutsche Texte in Schweizer Hochdeutsch – ss statt Eszett, Schweizer Wortwahl (z.B. Rahm, parkieren, Velo), Schweizer Formate (CHF 1'250.50, «…»), passende Tonalität und Geschäftskorrespondenz nach Schweizer Briefnorm. Verwenden für jede deutschsprachige Mail, jeden Brief, Post, Webtext, jede Offerte oder Bewerbung, wenn Schweiz, de-CH oder Schweizer Hochdeutsch erwähnt wird, und wenn ein deutscher Text geprüft, korrigiert oder lektoriert werden soll. Nicht verwenden, wenn der Text ausdrücklich für Deutschland oder Österreich bestimmt ist.
---

# Swiss Copy Core

Texte in Schweizer Hochdeutsch schreiben und prüfen.

Alle Pfade (`references/…`, `scripts/…`) sind relativ zum Basisordner dieses Skills. Aus einem anderen Arbeitsordner den Basisordner voranstellen.

## Geltungsbereich

Ist ein Text ausdrücklich für Deutschland oder Österreich bestimmt, gilt dieser Skill nicht: normale deutsche Rechtschreibung und Wortwahl des Ziellands verwenden. In Claude Code den Hook für solche Projekte mit einer Datei `.de-ch-ignore` abschalten.

## Kernregeln (immer)

1. Nie Eszett, immer «ss»: Strasse, gross, Grüsse.
2. Stufe-1-Wörter aus `references/lexikon.csv` nie verwenden, immer den Schweizer Ersatz (Rahm, parkieren, Spital, Metzger, Schreiner …). Das gilt auch in Zusammensetzungen, die das Script nicht findet: «Sahnetorte» → «Rahmtorte». <!-- de-ch-ignore -->
3. Stufe-2-Wörter gemäss Preset in `references/tonalitaet.md`. In `geschäftlich` und `behörde` die etablierten Schweizer Begriffe verwenden (Velo, Ferien, Lohn, Tram, Offerte), auch wenn das Script die gemeindeutsche Form nur als Hinweis meldet. Im Review die gemeindeutsche Form als Hinweis melden und in der korrigierten Fassung ersetzen.
4. Formate gemäss `references/formate.md`: CHF 1'250.50, 1. Dezember 2026, 8.30 Uhr (Tabellen 08.30), «…».
5. Nie ändern: Eigennamen, Marken, wörtliche Zitate, Familien- und Firmennamen, die einer Lexikonform entsprechen (z.B. «Herr Schaffner»), sowie deutsche Institutionen in deutschem Kontext (z.B. «das deutsche Finanzamt»). Marker nur als Kommentar setzen: in Markdown und HTML `<!-- de-ch-ignore -->` am Zeilenende. In `.txt` und `.eml` keinen Marker setzen (er wäre sichtbarer Text); bestätigte Eigennamen unverändert lassen und bei einer Hook-Meldung kurz festhalten, dass es ein Eigenname ist. Eigennamen mit Eszett (z.B. «Hotel Weißes Rössl») bleiben unverändert und gehen der Regel 1 vor: in Markdown und HTML die Zeile markieren, in `.txt` und `.eml` im Text festhalten. <!-- de-ch-ignore -->
6. Keine Fakten zu Recht, Fristen, Gebühren, Steuersätzen oder Preisen erfinden. Platzhalter in eckigen Klammern verwenden: `[Frist gemäss Vertrag]`, `[MWST-Satz]`.

Bei Zweifel, ob ein Wort in der Schweiz unüblich ist: in `references/lexikon.csv` nach der Wortform suchen; die Spalte `hinweis` nennt Ausnahmen.

## Modus wählen

| Anfrage | Modus | Anleitung |
|---|---|---|
| Text schreiben | Schreiben | unten |
| «prüf», «korrigier», «lektorier» oder eingefügter Text ohne Schreibauftrag | Review | `references/review.md` |
| Brief, Mahnung, Absage, Kündigung, Offertbegleitung, Anfrage, Dank, Entschuldigung | Korrespondenz | Ablauf wie Schreiben (Preset, Prüfen) plus `references/korrespondenz.md` |

## Schreiben

1. Preset bestimmen gemäss `references/tonalitaet.md`; Standard ist `geschäftlich`.
2. Text nach Kernregeln und Preset schreiben.
3. Prüfen (siehe unten), Funde korrigieren, dann abgeben.

## Prüfen mit dem Script

Wenn Code-Ausführung verfügbar ist (Pfade relativ zum Basisordner des Skills):

```bash
python3 scripts/de_ch_lint.py --hints DATEI.md
python3 scripts/de_ch_lint.py --hints - <<'EOF'
Text hier
EOF
```

Exit 2 = Fehler, zwingend korrigieren. Exit 1 = Hinweise (nur mit `--hints`; ohne `--hints` gibt es nur Exit 0, 2 oder 3), gemäss Preset abwägen. Exit 0 = sauber. Exit 3 = Aufruf- oder Lexikonfehler, Kernregeln dann von Hand prüfen.
Ohne Code-Ausführung: Kernregeln von Hand prüfen und das Lexikon für Zweifelsfälle lesen.

Das Script prüft nur ganze Wörter, Eszett, Beträge mit Dezimalkomma, das Eurozeichen und deutsche Anführungszeichen. Komposita, Datum, Uhrzeit, Telefon, Tonalität und HTML-Entitäten bleiben Handarbeit (Details in `references/review.md`).

In Claude Code prüft zusätzlich ein Hook jede geschriebene `.md`-, `.txt`-, `.html`- und `.eml`-Datei und meldet nur Fehler. Meldet er Fehler, sofort korrigieren. Ein Projekt schaltet den Hook mit einer Datei `.de-ch-ignore` ab. Eine einzelne Datei wird übersprungen, wenn in den ersten 5 Zeilen `de-ch-ignore-file` steht.
