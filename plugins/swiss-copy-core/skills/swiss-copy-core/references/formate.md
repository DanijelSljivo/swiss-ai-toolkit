# Formate

Schweizer Schreibweisen für Zahlen, Geld, Datum, Telefon, Adresse und Satzzeichen.
Zeilen mit «Falsch» zeigen absichtlich falsche Formen und tragen deshalb `de-ch-ignore`.

## Geld

- Währungskürzel vor dem Betrag: `CHF 1'250.50`.
- Tausendertrenner ab 1'000 ist der Apostroph ('), Dezimaltrenner der Punkt. Bei Geldbeträgen nie ein Dezimalkomma.
- Runde Beträge: `CHF 50.–` oder `Fr. 50.–` (Halbgeviertstrich nach dem Punkt).
- Im Schweizer Kontext kein `€`. Euro-Beträge nur, wenn der Sachverhalt sie verlangt, dann `EUR 1'250.50`. <!-- de-ch-ignore -->

- Falsch: 1.250,50 CHF · 1250,50 € · 50,00 Fr. <!-- de-ch-ignore -->
- Richtig: CHF 1'250.50 · EUR 1'250.50 · Fr. 50.–

## Mehrwertsteuer

- Abkürzung `MWST`, in Grossbuchstaben und ohne Punkt.
- Leerschlag vor dem Prozentzeichen, z.B. «inkl. 8.1 % MWST». Das Beispiel zeigt nur die Schreibweise, nicht den Satz.
- Dezimaltrenner bei Prozentangaben: Punkt ist der Standard dieses Skills; das Komma (8,1 %) ist ebenfalls korrekt und in amtlichen Texten des Bundes üblich. Im Text einheitlich.
- Den Satz nur verwenden, wenn ihn der User nennt. Sonst Platzhalter: «inkl. [MWST-Satz] MWST».

- Falsch: inkl. 8.1% MwSt. <!-- de-ch-ignore -->
- Richtig: inkl. 8.1 % MWST · inkl. [MWST-Satz] MWST

## Datum

- Fliesstext: `1. Dezember 2026`.
- Mit Wochentag: `Dienstag, 1. Dezember 2026` (ohne «den»).
- Tabellen, Formulare, Listen: `01.12.2026`.

- Falsch: Dienstag, den 01. Dezember 2026 · 2026-12-01 im Fliesstext <!-- de-ch-ignore -->
- Richtig: Dienstag, 1. Dezember 2026

## Uhrzeit

- Fliesstext: Stunden und Minuten mit Punkt, ohne führende Null: `8.30 Uhr`.
- Tabellen und Fahrpläne: zweistellig, ohne «Uhr»: `08.30`.
- Bereiche mit Halbgeviertstrich ohne Leerschlag: `8.30–12.00 Uhr`.
- `8:30` ist verständlich, aber nicht Schweizer Standard: als Hinweis melden, nicht als Fehler.

- Falsch: 8.30 - 12 Uhr <!-- de-ch-ignore -->
- Richtig: 8.30–12.00 Uhr · in Tabellen 08.30–12.00

## Telefon

- International: `+41 71 123 45 67`.
- National: `071 123 45 67`.
- Mobile: `+41 79 123 45 67` bzw. `079 123 45 67`.
- Gruppen 3-3-2-2 (national) mit Leerschlag, keine Klammern, keine Schrägstriche.

- Falsch: +41 (0)71 1234567 · 071/123 45 67 <!-- de-ch-ignore -->
- Richtig: +41 71 123 45 67 · 071 123 45 67

## Adresse

- Zeilen: «Frau» oder «Herr» (eigene Zeile, optional) / Vorname Name / Strasse Nr. / PLZ Ort. Bei Firmenadressen steht die Kontaktperson in einer Zeile unter der Firma: «Frau Anna Beispiel».
- Bei Firmen zuerst die Firma, dann allenfalls die Person.
- PLZ vierstellig vor dem Ort, ohne Länderkürzel davor.
- Länderzeile «Schweiz» nur bei Versand aus dem Ausland.

- Falsch: Seestraße 12, CH-8000 Zürich <!-- de-ch-ignore -->
- Richtig:

```text
Muster GmbH
Frau Anna Beispiel
Seestrasse 12
8000 Zürich
```

## Anführungszeichen und Apostroph

- Anführungszeichen: «…», innen ‹…›. Kein Leerschlag innerhalb der Zeichen.
- Apostroph: Standard dieses Skills ist das einfache ' (U+0027), im Text und in Zahlen: «geht's», 1'250.
- Das typografische ’ (U+2019) ist ebenfalls korrekt (in Zahlen der Standard für de-CH gemäss CLDR): «geht’s», 1’250. Im Text einheitlich, nie als Fehler melden.

- Falsch: „Willkommen“ · "Willkommen" <!-- de-ch-ignore -->
- Richtig: «Willkommen» · «Er sagte: ‹Willkommen›.»

## Abkürzungen

- Übliche Abkürzungen: z.B., usw., bzw., inkl., exkl., Nr., ca.
- Leerschlag-Regel im ganzen Text einheitlich: entweder «z.B.» oder «z. B.», nie gemischt. Standard in diesem Skill: «z.B.».
- Prozent mit Leerschlag: `5 %`.

- Falsch: z.B. im ersten Absatz, z. B. im zweiten · 5% <!-- de-ch-ignore -->
- Richtig: z.B. in beiden Absätzen · 5 %
