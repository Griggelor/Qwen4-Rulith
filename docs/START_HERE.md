# Test73 · Ein Paket für Unsloth Studio

**[Test73-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51653072747/artifacts/17794854184)** · [SHA-256 und Prüfungen](PORTABLE.md) · [Änderungen und Log](TEST73.md) · [Test72](https://github.com/Griggelor/Qwen4-Rulith/tree/test72-strix)

**Für die erste Diagnose genügt ein Fast-Lauf.** Die neuen Wege sind experimentell. Bei einer Sicherheitswarnung abbrechen. Die bisher funktionierende Installation separat behalten.

1. Server beenden und Test73 frisch entpacken. In Studio das neue `hip` wählen. Der Ordner `.kpack` bleibt daneben. Alte Testvorgaben entfernen und ohne gespeicherten Slot starten.
2. NemoChonk Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf und Bildprojektor laden. GPU-Offload, einen Slot, maximal drei MTP-Tokens, positives Temperatursampling und automatischen Seed beibehalten. Batch und Microbatch jeweils 2.048.
3. Im Log die Buildkennung `8929bf9a` und `Q4R_TEST73 profile=Fast requested=1 base=0 active=1 gdp=1 copy=1 mtp=1` prüfen. Der Marker zeigt die angeforderten Optionen. Die [Ausführungsmarker](TEST73.md) zeigen, was tatsächlich zum Einsatz kam.
4. Eine bekannte Passage wiederholen, dann leicht abwandeln. Anschließend den langen Werkzeugverlauf mit neun Bildern, Anschlussfrage und zwei weiteren Bildern testen. Nur isolierte Testdaten verwenden. Werkzeugwirkungen durch Rücklesen prüfen. Falls möglich, einen weiteren Turn nach Wiederladen des neuen Slots testen.
5. Ein durchgehendes Serverlog vom Modellstart bis zum Ende sichern. Vor Weitergabe auf private Inhalte prüfen. Bei falscher Bildzuordnung, Schleifen, Fehlern oder doppelter Werkzeugwirkung abbrechen.

Zur Rückkehr den Prozess beenden und wieder die bisherige Installation wählen. Für einen Vergleich im **gleichen Build** wählt der äußere Ordnername `Test73-Base` die Fast-Pfade aus Test72. `Test73-Check` prüft ohne Graphen und bleibt außerhalb der Zeitwertung.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE73.md) · [Letzter Feldlauf](FIELD71.md)
