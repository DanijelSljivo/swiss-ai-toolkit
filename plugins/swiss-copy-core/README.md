# Swiss Copy Core

Schreibt und prüft deutsche Texte in Schweizer Hochdeutsch. Das Plugin bringt Claude bei, ss statt Eszett zu schreiben, Schweizer Wörter zu wählen (Rahm, parkieren, Spital, Velo), Schweizer Formate zu verwenden (CHF 1'250.50, 1. Dezember 2026, «Anführungszeichen») und Briefe nach Schweizer Briefnorm zu verfassen. Fünf Tonalitäts-Presets (geschäftlich, persönlich, behörde, social, werbung) steuern, wie stark Helvetismen eingesetzt werden. Ein Review-Modus prüft eingefügte Texte und liefert Funde, korrigierte Fassung und Hinweise zur Tonalität.

## Installation

```
/plugin install swiss-copy-core --marketplace DanijelSljivo/swiss-ai-toolkit
```

In claude.ai: `swiss-copy-core.zip` aus dem neusten [Release](https://github.com/DanijelSljivo/swiss-ai-toolkit/releases/latest) als Skill hochladen.

## Was das Plugin ausführt

- **Skill** `swiss-copy-core`: Anleitungen und ein Lexikon, die Claude beim Schreiben und Prüfen liest.
- **Hook** (nur Claude Code): Nach jedem Write, Edit oder MultiEdit startet Claude Code lokal `python3` mit dem Script `skills/swiss-copy-core/scripts/de_ch_lint.py`. Es liest die eben geschriebene Datei (nur `.md`, `.txt`, `.html`, `.eml`, höchstens 1 MB) und meldet Fehler an Claude zurück, damit Claude sie korrigiert.
- Das Script nutzt nur die Python-Standardbibliothek. Es sendet keine Daten, ruft kein Netzwerk auf, speichert nichts und ändert keine Dateien.
- Abschalten: leere Datei `.de-ch-ignore` im Projekt anlegen.

Voraussetzung für den Hook: `python3` (3.9 oder neuer) im PATH. Unter Windows in v0.1.0 nicht unterstützt.

## English

Writes and checks German text in Swiss Standard German: ss instead of Eszett, Swiss vocabulary, Swiss number and date formats, tone presets and Swiss business letter conventions. In Claude Code, a PostToolUse hook runs a local, standard-library-only Python script on files Claude writes (.md, .txt, .html, .eml) and reports errors back to Claude. It makes no network calls, stores nothing and never modifies files. Opt out per project with an empty `.de-ch-ignore` file.

Details, limits and the lexicon: see the [repository README](../../README.md). Licence: MIT.
