# Review

Bestehende Texte auf Schweizer Hochdeutsch prüfen und korrigieren.

## Ablauf

1. **Script**: Ist Code-Ausführung verfügbar, `python3 scripts/de_ch_lint.py --hints DATEI` ausführen oder den Text über `-` auf stdin geben; der Pfad ist relativ zum Basisordner des Skills. Die Funde sind die Grundlage, nicht das Ende der Prüfung.
2. **Manuell prüfen**:
   - Wortwahl gemäss `references/lexikon.csv`, auch in Zusammensetzungen (siehe Grenzen des Scripts).
   - Formate gemäss `references/formate.md`: Datum, Uhrzeit, Telefon, Adresse, Abkürzungen prüft das Script nicht.
   - Tonalität und Preset gemäss `references/tonalitaet.md`: Anrede, Satzlänge, Stufe 2, Gruss.
   - Schweizer Grammatik-Varianten: «das Tram», «das E-Mail», «die Foto» sind in der Schweiz üblich, die gemeindeutschen Formen ebenfalls korrekt. Nur als Hinweis melden, nie als Fehler. Beim Schreiben die Schweizer Variante verwenden und im ganzen Text einheitlich halten.
3. **Mehrdeutige Wörter im Kontext prüfen**:
   - «Eis»: als Süssspeise → Glace; gefrorenes Wasser bleibt Eis.
   - «Sessel»: In der Schweiz ist ein Sessel ein Stuhl. Ist ein Polstersessel gemeint, «Fauteuil» verwenden.
   - Die Spalte `hinweis` im Lexikon nennt weitere Abgrenzungen (z.B. Gehalt im Sinn von Anteil, Urlaub im Militär). <!-- de-ch-ignore -->
4. **Nie ändern**:
   - Eigennamen, Marken, Firmennamen und wörtliche Zitate.
   - Familien- und Firmennamen, die einer Lexikonform entsprechen: «Herr Schaffner», «Tischler AG», «Frau Fleischer». <!-- de-ch-ignore -->
   - Deutsche Institutionen und Dokumente in deutschem Kontext: «das deutsche Finanzamt», «ihr deutscher Personalausweis». <!-- de-ch-ignore -->
   - Marker nur als Kommentar: in Markdown und HTML `<!-- de-ch-ignore -->` am Zeilenende. In `.txt` und `.eml` keinen Marker setzen (er wäre sichtbarer Text); bestätigte Eigennamen unverändert lassen. Meldet der Hook sie, kurz festhalten, dass es ein Eigenname ist, und nichts ändern.

## Grenzen des Scripts

- **Nur ganze Wörter**: Zusammensetzungen findet das Script nicht, z.B. «Sahnetorte» → «Rahmtorte», «Parkverbot» bleibt korrekt. Komposita deshalb selbst prüfen. <!-- de-ch-ignore -->
- **HTML-Entitäten** werden nicht aufgelöst: `&szlig;` meldet das Script nicht. In HTML-Dateien selbst nach Entitäten suchen und durch «ss» ersetzen. <!-- de-ch-ignore -->
- **Stufe 2 ist nur ein Hinweis**: Das Script entscheidet nicht über die Wortwahl, das Preset tut es. In `geschäftlich` und `behörde` die etablierten Schweizer Begriffe verwenden (Velo, Ferien, Lohn, Tram, Offerte): die gemeindeutsche Form als Hinweis melden und in der korrigierten Fassung ersetzen.
- **Kontext**: Das Script kennt keine Bedeutung. Ein Fund kann ein Eigenname oder ein Zitat sein; dann nicht korrigieren, sondern (in Markdown und HTML) markieren.
- **Formate**: Das Script meldet nur Beträge mit Dezimalkomma, das Eurozeichen und deutsche Anführungszeichen.

## Schwere

| Schwere | Was |
|---|---|
| Fehler | Eszett, Stufe-1-Wort |
| Hinweis | Stufe-2-Wort, Format, Grammatik-Variante |
| Stil | Tonalität, Anrede, Satzlänge |

## Ausgabe

1. Tabelle mit allen Funden:

| Fundstelle | Problem | Korrektur | Schwere |
|---|---|---|---|
| Absatz 1, «Straße» | Eszett | Strasse | Fehler <!-- de-ch-ignore -->
| Absatz 2, «parken» | Stufe 1 | parkieren | Fehler <!-- de-ch-ignore -->
| Absatz 2, «1.250,50 CHF» | Format | CHF 1'250.50 | Hinweis <!-- de-ch-ignore -->
| Absatz 3, Satz mit 34 Wörtern | Satzlänge über 20 Wörter | in zwei Sätze teilen | Stil

2. Vollständige korrigierte Fassung des Textes.
3. Höchstens 3 Hinweise zur Tonalität, nur wenn sie etwas verbessern.

Bei sauberem Text: nur «Keine Befunde», ohne Tabelle und ohne korrigierte Fassung. Keine Funde erfinden.
