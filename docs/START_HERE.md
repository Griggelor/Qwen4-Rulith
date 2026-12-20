# Einstieg · Entwicklung vor dem Echtsystemtest

Der aktive Zweig ist [test53-profiles-npu-split](https://github.com/Griggelor/Qwen4-Rulith/tree/test53-profiles-npu-split). Die Engine auf `main` und die früheren Paketstände sind unverändert.

- [Test53](TEST53.md) · [Modellvorgaben](PROFILE53.md) · [NPU und GPU](NPU53.md) · [Reproduktion](../verification/analysis53/README.md)

- [Test52 und seine Schalter](TEST52.md) · [Prüfmatrix](CASES52.md) · [Reproduktion Test52](../verification/analysis52/README.md)
- [Aktueller Nachweisstand](STATUS.md) · [Roadmap mit offenen Aufgaben](ROADMAP.md) · [Erhalt bisheriger Erweiterungen](REGRESSION45.md)
- [Schalter für Test46 bis Test49](TEST48.md) · [Prüfserie Test50](TEST50.md) · [Zweigprüfung Test51](TEST51.md) · [Pakete und Prüfsummen](PORTABLE.md)
- [Entwicklungsregeln](../AGENTS.md) · [Vergleichsbasis](BASELINE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Reproduktion](../verification/analysis49/README.md)

## Umgebung und Methode

Windows x64, AMD Strix Halo gfx1151, HIP und der vorhandene Custom-Engine-Dialog in Unsloth Studio. Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält `hip` und das benachbarte `.kpack`. Es enthält keine Modellgewichte und keinen zweiten DeepSeek-Server.

Der Nachbau verifiziert 96 Dateien aus Test44, 100 aus Test45, 101 aus Test46, 102 aus Test47, jeweils 104 aus Test48 und Test49, 109 aus Test52 und 113 aus Test53. Die vier GGML-Bibliotheken stammen aus dem festgeschriebenen Test44-HIP-Bau. Die übrigen vier Engine-DLLs werden neu gebaut. Testkopien für kleine Modellgeometrien gelangen nie ins Paket.

## Nächste Arbeiten

Die offenen Forschungsaufgaben und die Modellabnahme stehen getrennt in der [Roadmap](ROADMAP.md). Flash Next mit MTP, DFlash2 und dem Dualversuch getrennt betrachten. Bei Muse zwischen freier Ausgabe und entfernten Kopien unterscheiden. Bei Nano den Fall mit 7.359 Tokens zuerst ohne MTP untersuchen. Das Echtsystem und die installierten Modelle bleiben während der Entwicklung unangetastet.
