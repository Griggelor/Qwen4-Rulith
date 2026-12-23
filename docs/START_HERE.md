# Test63 · Nano Complete R6 auf Strix Halo

[Test63-Nano-Complete-R6.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51410885721/artifacts/17695656875) · [SHA-256 und Größe](PORTABLE.md) · [Diagnose und Grenzen](TEST63R6.md)

**Ziel des einen Feldtests.** Den [erfolgreichen R5-Bildchat](FIELD63R5.md) mit denselben Einstellungen wiederholen. Bild 3 und die folgenden Bilder sollen diesmal auf der Radeon bleiben. R5 brauchte 134,58 s für den CPU-Projektor.

1. Das Windows-Archiv in einen frischen Ordner entpacken. Bei Sicherheitswarnung abbrechen. R2 bleibt gesperrt.
2. In Studio die bisherige Instanz entladen und den neuen Ordner `hip` wählen. `.kpack` daneben lassen. Nano mit demselben separaten Q8_0-Kopf und Bildprojektor laden. Keine alten Slots übernehmen.
3. Den bisherigen langen Chat mit neun Bildern im frischen Prozess laden. Danach das gleiche Zusatzbild zur Inhaltskontrolle verwenden. Sampling und Kontext beibehalten. Keine produktiven Schreibtests. Bei einer Schleife abbrechen.

Logging ist bereits aktiv. Serverkennung `f9f11fd5`, GPU-Marker `Q4R_HIP63R6 route=sgemm_f32`. Die [lokale Auswertung](../verification/test63/metrics/README.md) prüft unter anderem die zehn Übergaben und meldet, ob Bild 3 den kritischen Wertebereich erreicht. Rohlogs können private Daten enthalten. Für die Rückkehr den bisherigen R5-Ordner wählen.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Prüfprotokoll](../verification/test63/README.md) · [Offene Punkte](COVERAGE63R6.md)
