# Einstieg · 20. Dezember 2026

Der Entwicklungszweig ist [test45-realtime-flash-muse-nano](https://github.com/Griggelor/Qwen4-Rulith/tree/test45-realtime-flash-muse-nano). Auf `main` bleiben die Engine-Quellen unverändert.

- [Test45 starten und prüfen](TEST45.md) · [Paket und Prüfsummen](PORTABLE.md) · [Chronik](STATUS.md)
- [Roadmap](ROADMAP.md) · [Entwicklungsregeln](../AGENTS.md) · [Vergleichsbasis](BASELINE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)
- [Quellstand und Toolchain](../research/test44/source-lock.json) · [Windows-Bau](../.github/workflows/test45.yml) · [Unabhängige Prüfungen](../verification/analysis45/README.md)

## Umgebung und Methode

Windows x64, AMD Strix Halo gfx1151, HIP und der vorhandene Custom-Engine-Dialog in Unsloth Studio. Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält den Ordner `hip` und das benachbarte `.kpack`. Beide bleiben zusammen. Keine Modellgewichte und kein zweiter DeepSeek-Server.

Der Nachbau verifiziert 96 Dateien aus Test44 und anschließend 100 Dateien aus Test45. Die Änderungen betreffen fünf bestehende Dateien und vier neue Header. Die vier GGML-Bibliotheken stammen aus dem erfolgreichen, fest gepinnten Test44-HIP-Build. Die übrigen vier Engine-DLLs werden neu gebaut. Tests mit veränderten Modellgrößen laufen in getrennten CPU-Kopien. Diese Kopien gelangen nie ins Paket.

## Nächste Entwicklungsaufgabe

Zuerst die [bisherigen Erweiterungen und Schalter](REGRESSION45.md) absichern. In Test45 verhindert `Q4R_COPY43=0` bei aktiver Echtzeitsteuerung den vorgesehenen Vergleich mit gekoppelten Kopien. Die [Roadmap](ROADMAP.md) führt die Korrektur und die Vergleichstests vor dem nächsten Standardwechsel auf.

## Nächster Nachweis

Greedy-Ausgabe gegen das Zielmodell allein vergleichen, dann Sampling, kalte und warme Anfragen sowie Ablehnungen messen. Bei Muse freie Antworten von entfernten Textkopien trennen. Bei Nano den 7.359-Token-Fall zuerst ohne MTP prüfen. Bei Flash Next zunächst MTP und DFlash2 einzeln, dann beide resident mit wechselnder Vorschlagsquelle testen. Reale Messungen sind für jede Aussage zu Tempo, Speicher und Gerätestabilität erforderlich. Die frühere [Test43-Engine](TEST43.md) bleibt Vergleichsbasis.
