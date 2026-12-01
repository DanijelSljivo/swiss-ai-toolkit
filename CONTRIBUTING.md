# Mitmachen

Das Lexikon (`plugins/swiss-copy-core/skills/swiss-copy-core/references/lexikon.csv`) lebt von Beiträgen. Pull Requests und Issues sind willkommen.

## Lexikon-Spalten

| Spalte | Inhalt |
|---|---|
| `formen` | Alle Flexionsformen des deutschen Worts, getrennt mit `\|` |
| `ch` | Schweizer Ersatz |
| `stufe` | `1` oder `2` (siehe unten) |
| `kontext` | Themenfeld, z.B. Küche, Verkehr, Büro |
| `hinweis` | Ausnahmen und Abgrenzungen (optional) |

## Stufe 1 oder 2

- **Stufe 1**: Das Wort ist in der Schweizer Standardsprache klar unüblich. Das Script meldet einen Fehler (Exit 2), der Hook meldet den Fund an Claude zurück (PostToolUse kann das Schreiben nicht rückgängig machen).
- **Stufe 2**: Das Wort ist in der Schweiz verständlich oder teils üblich, der Schweizer Begriff aber klar vorzuziehen. Das Script meldet nur einen Hinweis (Exit 1).
- Im Zweifel Stufe 2. Ein falscher Fehler stört mehr als ein fehlender.

## Regeln für Einträge

- Alle Flexionsformen erfassen (Singular, Plural, Genitiv, Zusammensetzungen nur, wenn sie eigene Wörter sind). Das Script prüft ganze Wörter.
- Mehrdeutige Wörter nicht aufnehmen (z.B. ein Wort, das in der Schweiz in anderer Bedeutung üblich ist). Alternativ Stufe 2 mit Hinweis.
- Der Ersatz darf selbst keine Form im Lexikon sein.
- Datei als UTF-8 speichern (mit oder ohne BOM).

## Vor dem Pull Request

```bash
python3 plugins/swiss-copy-core/skills/swiss-copy-core/scripts/de_ch_lint.py --check-lexikon
python3 -m unittest discover -s plugins/swiss-copy-core/tests -v
python3 -m unittest discover -s plugins/swiss-qr-bill/tests
```

Beide Befehle müssen ohne Fehler durchlaufen. Neue Markdown-Dateien prüfen Sie mit `de_ch_lint.py --hints DATEI`; Zeilen mit absichtlich falschen Beispielen tragen `<!-- de-ch-ignore -->`.

Texte im Repository: Schweizer Schreibweise, kein Eszett.
