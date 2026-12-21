# Einstieg · Test57

**[Test57 für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971/artifacts/17450841573)** · [Windows-HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971) · [Arbeitszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test57-nano-vision) · [Prüfstatus](STATUS.md) · [Studio-Einstellungen](BUILD57.md) · [Pakete](PORTABLE.md) · [Roadmap](ROADMAP.md)

Das Ziel ist eine portable Studio-Engine für Muse Glimmer 1.5, Mistral Nano und Flash Next. Sie soll große Kontexte verarbeiten und die Zeit bis zur Antwort sowie die Zeit pro Ausgabetoken senken. Der Ziel-Sampler prüft alle Vorschläge. Modellqualität, Quantisierung und Kontextverhalten bleiben eigene Abnahmekriterien.

## Stand nach dem ersten [Studio-Feldtest](FIELD57.md)

- **Nano** verarbeitet den großen Verlauf als Text. Die Folgeantwort wiederholte einen längeren Absatz bis zum Abbruch. Der separate kurze Bildtest mit geladenem Projektor gelang. Zuerst Lookup, MTP und Zielmodell im langen Fall voneinander trennen.
- **Flash Next** lieferte 16 Antworten. Die Speicherprüfung ließ nur MTP zu. Bei Bildhistorie fiel der Decode von 33,67 auf 30,18 t/s. Die neue Breitenwahl und das Speicherbudget getrennt prüfen.
- **Muse** blieb beim Prefill nahezu unverändert. Die lange Antwort erreichte 21,52 t/s. Die eigene Breitensteuerung und die zusätzlichen Pausen sind die nächsten Messpunkte.

Die [Roadmap](ROADMAP.md) beschreibt die Vergleichsversuche. Test57 bleibt experimentell. Ein neuer Bau ist mit dieser Auswertung nicht verbunden.

## Umgebung und Methode

Windows x64, AMD Strix Halo gfx1151, HIP und der vorhandene Custom-Engine-Dialog in Unsloth Studio. Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält `hip` und das benachbarte `.kpack`. Es enthält keine Modellgewichte und keinen zweiten DeepSeek-Server.

Der Test57-Bau setzt auf 128 geprüften Dateien aus Test56 auf. Zwei weitere Upstream-Dateien kommen hinzu. Zehn Dateien ändern sich. Alle acht Engine-DLLs werden neu gebaut. Die [reproduzierbaren Kontrollen](../verification/analysis57/README.md) trennen Quellprüfungen, synthetische Windows-Tests, Paketprüfung und Gerätetest. Der [Messplan](BENCHMARK_PROTOCOL.md) erklärt Cache, Prefill, Decode und die getrennten Vergleiche der Sampler.

[Entwicklungsregeln](../AGENTS.md) · [Ausgangsstand](BASELINE.md) · [Test56](BUILD56.md) · [Test55 im Feld](FIELD55.md) · [Test54](TEST54.md) · [Frühere Pakete](PORTABLE.md)
