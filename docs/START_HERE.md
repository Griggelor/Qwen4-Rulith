# Test63 · Ein Paket für den nächsten Nano-Lauf

**[Test63-Nano-Complete-R1 herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51342436724/artifacts/17667695504)** · Windows x64, HIP, gfx1151 · [Prüfsumme](PORTABLE.md)

R1 ersetzt die fehlerhafte erste Ausgabe. [Startfehler und Reparatur](FIELD63.md). Die eingebettete Vorlage beibehalten.

1. Das GitHub-ZIP einmal vollständig in einen neuen Ordner entpacken. `hip` und `.kpack` müssen nebeneinander liegen.
2. Den bisherigen Server beenden und in Unsloth Studio den neuen Ordner `hip` auswählen. Das bisherige Nano-Modell mit denselben Einstellungen laden.
3. Zuerst eine kurze Nachricht senden. Nach einer normalen Antwort den bisherigen Langchat ausführen. Für die spätere Auswertung das vollständige Serverlog dieses Prozesses ab Start privat aufbewahren. Keine Skripte oder weiteren Downloads erforderlich.

Der Starter meldet `Q4R_VARIANT63 profile=Complete`. Die Vorwahl kombiniert gruppierten Prefill, adaptive MTP-Breite, gepackten Indexer und direkten Gather. Mit dem separaten Q8_0-Kopf bleibt die adaptive Breite gesperrt. MTP kann trotzdem laufen. Ausführliche Diagnose ist voreingestellt und kann den Durchsatz senken.

Bei wiederholten Schleifen, unplausiblen Antworten, fehlerhaften Werkzeugaufrufen oder neuer Speicherauslagerung abbrechen und wieder den bisherigen Engine-Ordner wählen. Schreibtests nur mit isolierten Daten durchführen.

[Funktionsumfang und Grenzen](BUILD63.md) · [Prüfnachweise](../verification/test63/README.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Offene Arbeiten](NANO_BACKLOG63.md)
