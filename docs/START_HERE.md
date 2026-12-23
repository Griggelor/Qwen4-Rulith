# Test63 · Ein Paket für den nächsten Nano-Lauf

**[Test63-Nano-Complete-R2 herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51346861973/artifacts/17667713112)** · Windows x64, HIP, gfx1151 · [Prüfsumme](PORTABLE.md)

R2 enthält die [Vorlagenreparatur](FIELD63.md) und einen [Schutz gegen ungültige MTP-Vorschläge](FIELD63R1.md).

1. Das GitHub-ZIP einmal vollständig in einen neuen Ordner entpacken. `hip` und `.kpack` müssen nebeneinander liegen.
2. Den bisherigen Server beenden und in Unsloth Studio den neuen Ordner `hip` auswählen. Das bisherige Nano-Modell mit denselben Einstellungen laden.
3. Einmal den bisherigen langen Bildchat mit MTP ausführen. Im Log bestätigt `Q4R_MTP63R2 guard=1` den Schutz. Bei `pause=1` setzt der Server weitere MTP-Vorschläge für diese Antwort aus. Für die spätere Auswertung das vollständige Serverlog dieses Prozesses ab Start privat aufbewahren. Keine Skripte oder weiteren Downloads erforderlich.

Der Starter meldet `Q4R_VARIANT63 profile=Complete`. Die Vorwahl kombiniert gruppierten Prefill, adaptive MTP-Breite, gepackten Indexer und direkten Gather. Mit dem separaten Q8_0-Kopf bleibt die adaptive Breite gesperrt. MTP kann trotzdem laufen. Ausführliche Diagnose ist voreingestellt und kann den Durchsatz senken.

Bei wiederholten Schleifen, unplausiblen Antworten, fehlerhaften Werkzeugaufrufen oder neuer Speicherauslagerung abbrechen und wieder den bisherigen Engine-Ordner wählen. Schreibtests nur mit isolierten Daten durchführen.

[Funktionsumfang und Grenzen](BUILD63.md) · [Prüfnachweise](../verification/test63/README.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Offene Arbeiten](NANO_BACKLOG63.md)
