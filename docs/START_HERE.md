# Test69 · Ein Paket für Unsloth Studio

**[Test69-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51581827107/artifacts/17766921058)** · [SHA-256 und Prüfungen](PORTABLE.md) · [Testablauf und Logauswertung](TEST69.md)

**Der erste [Feldlauf](FIELD69.md) ist ausgewertet.** Für die weitere Entwicklung mit der [Gesamtroadmap](ROADMAP.md) beginnen. Der nächste geplante Stand ist Test70. Der bestehende Fast-Lauf muss für diese Diagnose nicht wiederholt werden.

## Test69 wiederholen oder vergleichen

1. Den bisherigen Server beenden. Frisch entpacken und in Studio den neuen Ordner `hip` wählen. `.kpack` bleibt daneben. Alte Testvorgaben entfernen. Bei Sicherheitswarnungen abbrechen.
2. NemoChonk Nano UD-Q4_K_XL, separaten Q8_0-MTP-Kopf, bisherigen Bildprojektor und GPU-Offload laden. Einen Slot, maximal drei MTP-Tokens, spekulatives Sampling mit positiver Temperatur und Standard-Seed verwenden. Batch und Microbatch je 2.048. Keine alten Slots laden.
3. Der Server meldet `0654fa3f`. Im Starter auf `Q4R_TEST69 profile=Fast requested=1 base=0 pack=1 stripe=1 d2=1` achten. Bei geeignetem Embedding folgt `embedding=1 shadow=1`. Die Startwerte sind Anforderungen. Mit probabilistischem Sampling erreicht Test69 den kompakten D2-Pfad nicht. Das Profil für einen Vergleich unverändert lassen.
4. Den kurzen Chat mit vorformulierter Antwort, eine Folgerunde, den langen Werkzeugverlauf ohne produktive Schreibvorgänge, frischen Text mit mehr als 4.096 Tokens und neun Bilder mit nachgereichtem zehntem Bild prüfen.
5. Ein durchgehendes Serverlog vom Modellstart bis zur letzten Antwort aufheben. Vor Weitergabe auf private Inhalte prüfen. Bei Schleifen, Fehlern oder falscher Bildzuordnung abbrechen. Zur Rückkehr den Prozess beenden und den bisherigen Test68-Ordner wählen.

Für die erste Diagnose genügt Fast. Optional kann dieselbe Installation nach dem Beenden über den äußeren Ordner `Test69-Check` die numerischen Vergleiche anfordern. `Test69-Base` wählt die bisherigen Fast-Pfade. In beiden Fällen erneut das enthaltene `hip` wählen. Die Zeitwerte von Check getrennt halten.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Gufo und JIT](GUFO69.md) · [49 Aufgaben](COVERAGE69.md)
