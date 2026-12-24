# Test70 · Ein Paket für Unsloth Studio

**[Test70-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51599502077/artifacts/17773727265)** · [SHA-256 und Prüfungen](PORTABLE.md) · [Änderungen und Log](TEST70.md)

1. Den bisherigen Server beenden. Frisch entpacken und in Unsloth Studio den neuen Ordner `hip` wählen. `.kpack` bleibt daneben. Alte Testvorgaben entfernen und keine alten Slots laden. Bei Sicherheitswarnungen abbrechen.
2. NemoChonk Nano UD-Q4_K_XL, den separaten Q8_0-MTP-Kopf und den bisherigen Bildprojektor mit GPU-Offload laden. Einen Slot, maximal drei MTP-Tokens, eine positive Temperatur und den bisherigen probabilistischen Entwurf mit automatischem Seed beibehalten. Batch und Microbatch je 2.048.
3. Der Server meldet `221d09dc`. Bei automatischer Wahl erscheint `Q4R_TEST70 profile=Fast requested=1 base=0 active=1 media=1 observer=1 yield=1 d2=1 p1=1 gdp=1 wide=1`. Das bedeutet, dass die Versuche angefordert sind. Die tatsächliche Nutzung steht in den [Pfadmarkern](TEST70.md).
4. Den kurzen Chat mit vorformulierter Antwort plus Folgerunde, dann den großen Werkzeugverlauf ohne produktive Schreibvorgänge sowie neun Bilder und das nachgereichte Bild prüfen. Für die Restblockmessung, falls möglich, einen frischen Text von etwa 6.000 Tokens im selben Prozess ohne Cachetreffer wiederholen.
5. Ein durchgehendes Serverlog vom Modellstart bis zur letzten Antwort sichern. Private Inhalte vor der Weitergabe prüfen. Bei falscher Bildzuordnung, Schleifen, Fehlern oder doppelter Werkzeugwirkung abbrechen. Zur Rückkehr den Prozess beenden und den bisherigen Test69-Ordner wählen.

**Für die erste Diagnose genügt Fast.** Die optionalen Vergleiche verwenden dasselbe Paket. Nach dem Beenden den äußeren Ordner exakt `Test70-Check` für numerische Kontrollen oder `Test70-Base` für die früheren Profilvorgaben nennen und das enthaltene `hip` neu auswählen. Zeiten von Check ausklammern. 4.096/4.096 ist nur ein späterer Versuch mit mehr Speicherbedarf.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [49 Aufgaben](COVERAGE70.md) · [Ausgangslauf](FIELD69.md)
