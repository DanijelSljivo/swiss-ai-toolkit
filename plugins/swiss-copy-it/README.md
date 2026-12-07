# Swiss Copy IT

Italienisch für das Tessin und Italienischbünden schreiben und prüfen: Schweizer Begriffe statt der Begriffe des Nachbarlands, Schweizer Formate und Geschäftskorrespondenz. Gegenstück zu Swiss Copy Core (Deutsch).

## Installation

```
/plugin install swiss-copy-it@swiss-ai-toolkit
```

In claude.ai: `swiss-copy-it.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen.

## Was ausgeführt wird

Claude startet `skills/swiss-copy-it/scripts/ch_lint.py` lokal mit `python3` (3.9 oder neuer), nur beim Prüfen. Kein Hook. Das Script nutzt nur die Standardbibliothek, liest nur die angegebenen Dateien oder stdin, schreibt nichts und ruft kein Netzwerk auf. Es ist in swiss-copy-fr und swiss-copy-it identisch; die Sprache ergibt sich aus dem Skill-Ordner oder aus `--sprache`.

```bash
python3 plugins/swiss-copy-it/skills/swiss-copy-it/scripts/ch_lint.py --hints text.md
printf '%s\n' "Inviare la patente di guida." | python3 plugins/swiss-copy-it/skills/swiss-copy-it/scripts/ch_lint.py -
```

| Exit | Bedeutung |
|---|---|
| 0 | sauber |
| 1 | nur Hinweise (mit `--hints`) |
| 2 | Fehler: Begriff, der in der Schweiz falsch ist |
| 3 | Aufruf- oder Lexikonfehler |

## Lexikon

`skills/swiss-copy-it/references/lexikon.csv` mit denselben Spalten wie in Swiss Copy Core: `formen` (mit `|` getrennt, Wortgruppen erlaubt), `ch`, `stufe` (1 = Fehler, 2 = Hinweis), `kontext`, `hinweis`. Prüfen mit `--check-lexikon`.

## Grenzen

- Findet nur Formen aus dem Lexikon und einige Formatmuster; Ton, Grammatik und Stil bleiben beim Skill.
- Regionale Unterschiede innerhalb der Schweiz meldet das Lexikon nur als Hinweis.

## English

Write and check Italian for Switzerland (Ticino): Swiss institutional terms (licenza di condurre, permesso di dimora, Sagl, AVS, pigione), Swiss formats and business correspondence. Local, standard-library-only script; no hook, no network, no files written.

Licence: MIT.
