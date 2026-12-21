# Einstieg · Test59

**[Studio-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50874264991/artifacts/17473211172)** · [Arbeitszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test59-vram) · [Quellstand des Baus](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23) · [Anleitung](BUILD59.md) · [Prüfsummen](PORTABLE.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md)

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. In Unsloth Studio `hip` wählen. `.kpack` bleibt daneben. Alte Installation, Modelle und Projektor aufbewahren.
2. Im letzten gestarteten Prozess `Q4R_TEST59 build=87ce97c88191b11e1ff9f9b36cdf7aab7af29d23` prüfen. Die Automatik braucht keine neuen Schalter. Für Flash Next einen Slot, Temperatur 0,6, offenen Seed, passenden MTP-Kopf und eine zugelassene DFlash2-Datei verwenden.
3. Erst reinen Text testen. Für ein bestätigtes Paar zählen die wirksame [VRAM-Prüfung](VRAM59.md), beide erfolgreichen Platzierungsmeldungen und `Q4R_LOAD56 mode=dual`. Positive Vorschläge mit `owner=1` und `owner=2` belegen die Aktivität. Danach Bilder und einen separaten reinen Textverlauf vergleichen.
4. Den langen zurückgespulten Bildverlauf, die Nano-Wiederholung am Werkzeugergebnis und Muse getrennt prüfen. [Messplan](BENCHMARK_PROTOCOL.md) · [Optionale lokale Auswertung](../verification/analysis59/EXPERIMENTS.md). Rohlogs und Gesprächsinhalte bleiben privat.

Die [erste Studio-Serie](FIELD59.md) bestätigt beide Drafter im Textbetrieb. Für den Leistungsvergleich mit Einzel-MTP dient `Q4R_DUAL56=0` bei automatischer Auswahl. `Q4R_VRAM59=0` prüft die frühere Speicherregel. Beide hätten hier zugelassen. Der vorherige [Test58-Download](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50849218745/artifacts/17461365759) bleibt separat verfügbar.

Der [lange Agentenlauf mit Nano](AGENT59.md) und die [Strix-Recherche für Test60](STRIX60.md) ergänzen die erste Serie. Test59 bleibt das aktuelle Testpaket.

Für die Weiterentwicklung zuerst [Status](STATUS.md), [Roadmap](ROADMAP.md), [Baseline](BASELINE.md) und [Prüfabläufe](../verification/analysis59/README.md) lesen. Die späteren Nachweise und Dokumentationsänderungen lassen den gebauten Quellstand unverändert.
