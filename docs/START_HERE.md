# Test63 · Nano Complete R5 auf Strix Halo

[Test63-Nano-Complete-R5.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51391739180/artifacts/17686838405) · [SHA-256 und Größe](PORTABLE.md) · [Diagnose und Grenzen](TEST63R5.md)

[Der Bildtest ist gelungen](FIELD63R5.md). Bei Bild 3 übernimmt die CPU bis zum Ende dieser Anfrage. Das Zusatzbild läuft wieder auf der Radeon. [Nächste Arbeiten](ROADMAP.md) · Für diesen Befund ist kein erneuter Test nötig.

## Ablauf für eine Wiederholung

1. Das eine Windows-Archiv in einen frischen Ordner entpacken. Bei Sicherheitswarnung abbrechen. R2 bleibt gesperrt.
2. In Unsloth Studio die bisherige Instanz entladen und den neuen Ordner `hip` wählen. `.kpack` daneben lassen. Nano mit demselben separaten Q8_0-Kopf und Bildprojektor laden. Keine alten Slots übernehmen.
3. Den bisherigen langen Bildchat direkt im frischen Prozess öffnen, Sampling beibehalten. Keine produktiven Schreibtests. Bei einer Schleife abbrechen. Für die Rückkehr den bisherigen Engine-Ordner wählen.

Das Logging ist aktiv. Der Host bleibt bei `c3d33f94`. Erkennungszeichen der neuen Bildbibliothek ist `Q4R_PIXTRAL63R5 stage=graph`. Bei der Auswertung auf `down_in`, `down_out`, `overflow_f16`, `nonfinite`, `Q4R_VISION63R4`, `Q4R_IMAGE57` und `Q4R_END55` achten. Die Rohlogs können private Daten enthalten. [Lokale Auswertung](../verification/test63/metrics/README.md) für die Entwicklung.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Prüfprotokoll](../verification/test63/README.md) · [Backlog](NANO_BACKLOG63.md)
