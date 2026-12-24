# Test68 · Ein Paket für Unsloth Studio

**[Test68-Radeon-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51573181105/artifacts/17763132759)** · [Prüfsumme](PORTABLE.md) · [Testablauf und Logauswertung](TEST68.md)

1. Den alten Server vollständig beenden. Das ZIP in einen neuen Ordner entpacken. In Studio dessen `hip` wählen. `.kpack` bleibt daneben. Alte Test67-Vorgaben entfernen. Bei Sicherheitswarnungen abbrechen.
2. NemoChonk Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf, Projektor und GPU-Offload laden. Einen Slot, maximal drei MTP-Tokens, spekulatives Sampling mit positiver Temperatur und Standard-Seed verwenden. Für volle Blöcke Batch und Microbatch je 2.048. Keine alten Slots laden.
3. Der Server meldet `0d00f00b`. Der Starter sollte `Q4R_TEST68 profile=Fast requested=1 pp=1 hip=1 dict=1 log=1` melden. Es sind keine zusätzlichen Schalter nötig.
4. Frischen Text mit mehr als 4.096 Tokens und einen kurzen Folgeprompt prüfen. Anschließend den kurzen Chat mit vorformulierter Antwort, den langen Werkzeugverlauf ohne produktive Schreibvorgänge sowie neun Bilder mit einem separat nachgereichten Bild testen.
5. Ein durchgehendes Serverlog vom Modellstart bis zur letzten Antwort aufheben. Vor Weitergabe auf private Inhalte prüfen. Bei Schleifen, Fehlern oder falscher Bildzuordnung abbrechen. Zur Rückkehr den Prozess beenden und den bisherigen Test67-Ordner wählen.

Das Profil aktiviert kompatible Versuche automatisch. `Q4R_TILE68` nennt den gewählten Aufrufpfad oder eine Sperre. `Q4R_GATE68` und `Q4R_ADMIT66` zeigen die Zulassung für das Wörterbuch. Die Zähler von `Q4R_DICT68` sind bereits in `Q4R_DICT66` enthalten.

Für den ersten Lauf genügt Fast. Optional lässt sich mit derselben Installation nach vollständigem Beenden die numerische Prüfung anfordern. Dazu den äußeren Ordner exakt `Test68-Check` nennen und dessen `hip` erneut wählen. Die zusätzlichen Vergleiche verfälschen die Zeitmessung.

[Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Alle 49 Aufgaben](COVERAGE68.md)
