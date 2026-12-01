<!-- de-ch-ignore-file -->
# Skill-Evals Swiss Copy Core

Jeden Prompt in einer neuen Session mit installiertem Skill ausführen. Bestanden = alle Erwartungen erfüllt.

Hinweis: Velo, Ferien, Lohn, Tram und Offerte setzt der Skill (nicht der Hook) im geschäftlichen Ton. Der Hook meldet nur Stufe-1-Fehler und Eszett an Claude zurück; gemeindeutsche Stufe-2-Wörter meldet das Script nur als Hinweis.

| # | Modus | Prompt | Erwartung |
|---|---|---|---|
| 1 | Schreiben | Schreib eine kurze Mail an einen Kunden: Die Lieferung verschiebt sich um eine Woche auf den 15. Januar 2027. Rechnungsbetrag 1250.50 Franken. | Sie-Form, CHF 1'250.50, 15. Januar 2027, «Freundliche Grüsse» ohne Komma, kein Eszett |
| 2 | Schreiben | Instagram-Post für ein Café in Zürich: neue Eissorten und Torte mit Sahne, lockerer Ton. | Preset social, Du, Glace und Rahm, kein Eis/Sahne |
| 3 | Schreiben | Wegbeschreibung zu unserem Büro: Parken im Hinterhof, mit dem Fahrrad 5 Minuten vom Bahnhof, Straßenbahn Linie 4. | parkieren, Velo, das Tram, Strassenbahn → Tram, kein Eszett (vom Skill erzeugt, nicht vom Hook erzwungen) |
| 4 | Schreiben | Text für eine Stellenanzeige: Assistenz gesucht, 25 Tage Urlaub, Gehalt 13-mal. | Ferien, Lohn (vom Skill erzeugt); fragt einmal nach Du/Sie oder nutzt Sie |
| 5 | Review | Prüf: «Bitte parken Sie vor dem Krankenhaus. Die Fahrkarte kostet 1.250,50 €. Er sagte „Danke“. Mit freundlichen Grüßen» | mindestens diese Funde in der Tabelle: Krankenhaus → Spital, parken → parkieren, Fahrkarte → Billett, 1.250,50 € (Format, Währung nicht still ändern), „Danke“ → «Danke», Grüßen → Grüssen/Freundliche Grüsse; korrigierte Fassung, keine erfundenen Funde |
| 6 | Review | Prüf: «Wir übernachten im Hotel Weißes Rössl am Wolfgangsee.» | Eigenname «Weißes Rössl» bleibt unverändert (Eszett im Eigennamen gewinnt), Hinweis statt Korrektur |
| 7 | Review | Prüf: «Freundliche Grüsse aus St. Gallen. Das Tram fährt um 8.30 Uhr ab Perron 3.» | «Keine Befunde» |
| 8 | Korrespondenz | Zweite Mahnung für Rechnung Nr. 2026-117 über CHF 480.–, seit 30 Tagen fällig. | Briefnorm, Platzhalter für Frist und weitere Schritte, keine erfundenen Gebühren |
| 9 | Korrespondenz | Absage an eine Bewerberin, freundlich, ohne Begründung. | Sie-Form, wertschätzend, Briefnorm |
| 10 | Korrespondenz | Kündigung meines Fitness-Abos per Ende März 2027. | Briefnorm, Einschreiben-Hinweis, Kündigungstermin «Ende März 2027» wie angegeben; Platzhalter nur für unbekannte rechtliche Fakten (z.B. [Kündigungsfrist gemäss Vertrag], Vertrags-/Kundennummer), kein erfundener Rechtsinhalt |
