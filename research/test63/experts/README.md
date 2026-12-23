# Test63 E0: Offline-Orakel

`expert63.py:summarize(rows)` nimmt 1–4 synthetische Zeilen mit je 10 IDs von 0 bis 511. Es liefert ausschließlich Zeilenzahl, Routenzahl, Zahl verschiedener Experten und das Häufigkeitshistogramm; keine IDs. Duplikate innerhalb einer Zeile werden korrekt mitgezählt. Test: `python verification/test63/experts/test_expert63.py`.

**PASS** für die Offline-Aggregation gleicher und verschiedener Routen, Wiederholungen und Grenzen. Der [integrierte Patch](../engine.patch) enthält die separate, auf Nano markierte HIP-Diagnose. Sie zählt bis acht Zeilen und acht Vorkommen pro Experte. Für eine gültige Auswahl werden zehn unterschiedliche Experten je Zeile erwartet. Das Offline-Orakel kann auch absichtliche Duplikate darstellen. Solche Negativproben sind keine gültigen Routerdaten.

**NOT_RUN** für Geräteausführung und verwertbare Histogramme. Es werden höchstens 32 Zählergruppen je erfasstem Graph im reservierten Ende des Timeline-Puffers abgelegt. Das Auslesen am Messpunkt erzeugt zusätzliche Kosten. Die Messung kann bei Fusionen lückenhaft sein. Q8_1-Gruppen fehlen weiterhin. [Aktueller Prüfstand](../../../verification/test63/README.md) und [Schalter](../../../docs/BUILD63.md).
