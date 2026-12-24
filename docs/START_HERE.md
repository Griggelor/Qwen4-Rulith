# Test72 · Ein Paket für Unsloth Studio

**[Test72-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51634116714/artifacts/17788845102)** · [SHA-256 und Prüfungen](PORTABLE.md) · [Änderungen und Log](TEST72.md) · [Zurück zu Test71](https://github.com/Griggelor/Qwen4-Rulith/tree/test71-strix)

**Für den ersten Test genügt ein Fast-Lauf.** Die neuen Wege sind experimentell. Bei einer Sicherheitswarnung abbrechen. Test71 separat behalten.

1. Den Server beenden und Test72 frisch entpacken. In Studio das neue `hip` wählen. Der Ordner `.kpack` bleibt daneben. Alte Testvorgaben entfernen und ohne gespeicherten Slot starten.
2. NemoChonk Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf und Bildprojektor laden. GPU-Offload, einen Slot, maximal drei MTP-Tokens, positives Temperatursampling und automatischen Seed beibehalten. Batch und Microbatch jeweils 2.048.
3. Im Log die Buildkennung `152e3837` und `Q4R_TEST72 profile=Fast requested=1 base=0 active=1 gdp=1 moe=1 copy=1 mtp=1 track=1 grid=0 dict=1 fixed=0` prüfen. Der Marker zeigt die angeforderten Optionen. Die [Ausführungsmarker](TEST72.md) belegen, was davon zum Einsatz kam.
4. Eine bekannte Passage wiederholen, dann leicht abwandeln. Anschließend den langen Werkzeugverlauf mit neun Bildern, Anschlussfrage und zwei weiteren Bildern testen. Nur isolierte Testdaten verwenden. Werkzeugwirkungen durch Rücklesen prüfen. Falls möglich, einen weiteren Turn nach Wiederladen des neuen Slots testen.
5. Ein durchgehendes Serverlog vom Modellstart bis zum Ende sichern. Vor Weitergabe auf private Inhalte prüfen. Bei falscher Bildzuordnung, Schleifen, Fehlern oder doppelter Werkzeugwirkung abbrechen.

Zur Rückkehr den Prozess beenden und das bisherige Test71-`hip` wählen. Für einen späteren Vergleich im **gleichen Build** wählt der äußere Ordnername `Test72-Base` die Test71-Fast-Vorgaben. `Test72-Check` prüft mit ausgeschalteten Graphen und bleibt außerhalb der Zeitwertung.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE72.md) · [Letzter Feldlauf](FIELD71.md)
