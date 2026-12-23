# Test63 · Nano Complete R4 auf Strix Halo

[Test63-Nano-Complete-R4.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551/artifacts/17685700104) · [SHA-256 und Größe](PORTABLE.md) · [Diagnose und Grenzen](TEST63R4.md)

## Ein Test mit Bildern

1. Das eine Windows-Archiv in einen frischen Ordner entpacken. Bei Sicherheitswarnung abbrechen. R2 bleibt gesperrt.
2. In Unsloth Studio die bisherige Instanz entladen und den neuen Ordner `hip` wählen. `.kpack` daneben lassen. Nano mit demselben separaten Q8_0-Kopf und Bildprojektor laden. Keine alten Slots übernehmen.
3. Den bisherigen langen Bildchat direkt im frischen Prozess öffnen, Sampling beibehalten. Keine produktiven Schreibtests. Bei einer Schleife abbrechen. Für die Rückkehr den bisherigen Engine-Ordner wählen.

Das Logging ist aktiv. Am wichtigsten sind die erste Projektion mit `Q4R_VISION63R4`, ein eventueller `stage=retry`, die nachfolgenden `Q4R_IMAGE57`-Zeilen und der Abschluss `Q4R_END55`. Bei einem Abbruch den ersten Fehler mit vorherigem Block sichern. Rohlogs können private Daten enthalten. [Lokale Auswertung](../verification/test63/metrics/README.md) für die Entwicklung.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Prüfprotokoll](../verification/test63/README.md) · [Backlog](NANO_BACKLOG63.md)
