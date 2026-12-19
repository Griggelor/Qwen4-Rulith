# Test37 · Muse und Nano

19. Dezember 2026 · [Test36 als Ausgangspunkt](TEST36.md) · [Windows-Prüfung](../.github/workflows/test37.yml)

Test37 bündelt die kompakte DFlash-2-Ausgabe und die Einsparung der Ankerprojektion für Muse mit einem anfragebezogenen Chat-Lexikon für Nano. Die neuen Vorschläge bleiben der Prüfung durch das Zielmodell unterworfen. Die Tabellen lernen aus bestätigten Eingabetokens und bereits erzeugten Tokens im aktuellen Kontext. Sie werden bei der Freigabe des Slots entfernt.

[Quellpatch](../research/test37/engine.patch) · [Chat-Logik](../research/test37/chat37.h) · [Prädiktor](../research/test37/lex37.h) · [Tests](../verification/test37/). Native Prüfungen stehen aus. Das [Test36-Paket](TEST36_STUDIO.md) bleibt verfügbar. Geräteergebnisse stehen aus.
