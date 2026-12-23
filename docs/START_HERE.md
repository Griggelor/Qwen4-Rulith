# Test65 · Nano Complete für Strix Halo

[Test65-Nano-Complete.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51455446385/artifacts/17713264213) · [SHA-256](PORTABLE.md) · [Prüfprotokoll](TEST65.md)

1. Das ZIP in einen neuen Ordner entpacken. Den alten Server beenden und in Unsloth Studio den neuen Ordner `hip` wählen. `.kpack` bleibt daneben. Bei einer Sicherheitswarnung abbrechen.
2. NemoChonk Nano UD-Q4_K_XL mit dem bisherigen separaten Q8_0-MTP-Kopf und passendem Bildprojektor laden. Für den direkten Vergleich denselben Projektor wie bei Test64 verwenden. F16-Matrizen werden beim Laden in BF16 umgerechnet. Ein nativer BF16-Projektor ist direkt nutzbar. Es ist kein zusätzlicher Schalter erforderlich.
3. Im frischen Prozess mit unverändertem Sampling, Kontext und Batch den bisherigen Verlauf mit neun Bildern testen, dann das Zusatzbild senden. Keine alten Slots importieren. Bei einer Schleife abbrechen und auf produktive Schreibtests verzichten.

`Q4R_PROJECTOR65` meldet die Herkunft der Gewichte, `Q4R_GRAPH65` die markierten Produkte. `Q4R_HIP65 route=bf16 acc=f32` meldet eine Übergabe oder Graphaufzeichnung. Im Log darf der alte Serverbezeichner `789f6c7d` erscheinen. Für den Gesamterfolg zählen zehn fehlerfreie Bildübergaben ohne CPU-Rettung und eine inhaltlich korrekte Antwort. Private Logs vor Weitergabe prüfen.

Bei Problemen den Server beenden und den bisherigen [Test64-Ordner](PORTABLE.md) wieder auswählen. Test63 R2 bleibt gesperrt.

[Status](STATUS.md) · [Roadmap](ROADMAP.md)
