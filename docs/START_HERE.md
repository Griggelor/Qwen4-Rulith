# Test63 · Nano Complete R3 auf Strix Halo

[Ein Komplettpaket für Windows herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51363914699/artifacts/17674024881) · [SHA-256 und Größe](PORTABLE.md) · [Diagnose und Grenzen](TEST63R3.md)

**[Feldlauf ausgewertet](FIELD63R3.md).** R3 stoppt den Bildlauf kontrolliert. Kein erneuter Versuch mit identischem Aufbau erforderlich. Text ohne Projektor lief erfolgreich, dabei fehlen die Bildinhalte. [Nächster Vergleich](ROADMAP.md).

## Bisheriger Testaufbau

1. Das GitHub-Artefakt `Test63-Nano-Complete-R3.zip` in einen neuen Ordner entpacken. Bei Sicherheitswarnung abbrechen. R2 bleibt gesperrt.
2. In Unsloth Studio die bisherige Instanz entladen und den neuen Ordner `hip` wählen. `.kpack` daneben lassen. Nano mit demselben separaten Q8_0-Kopf und Projektor laden. Keine alten Slots übernehmen.
3. Einmal den bisherigen langen Bildchat direkt im frischen Prozess öffnen, mit unverändertem Sampling. Die Diagnose ist eingeschaltet. Keine produktiven Schreibtests. Bei einer Schleife abbrechen und wieder den bisherigen Engine-Ordner wählen.

Im Serverlog stehen `Q4R_ROUTE63R3`, `Q4R_CTX63R3` und bei aktivem MTP die Prüfungen `Q4R_HIDDEN63R3` und `Q4R_CARRY63R3`. Bei einem Abbruch sind der erste Fehler mit vorherigem Block und `Q4R_END55` wichtig. Private Rohlogs lokal behalten. Kein weiterer Paketvergleich nötig.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Prüfprotokoll](../verification/test63/README.md) · [Backlog](NANO_BACKLOG63.md)
