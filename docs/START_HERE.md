# Einstieg · Auswertung Test54 und Planung Test55

[Echtsystembefunde Test54](FIELD54.md) · [Test55 planen](TEST55.md). Zuerst Flash-Replay und Nano-Hyper-Connections absichern, dann automatische Modellprofile qualifizieren. Test54 bleibt der aktuelle Bau.

Der aktive Zweig ist [test54-nano-decode-prefill](https://github.com/Griggelor/Qwen4-Rulith/tree/test54-nano-decode-prefill). Die Engine auf `main` und die früheren Paketstände sind unverändert.

- [Windows-ZIP für Studio](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048/artifacts/17425510678) · [Prüfsummen und Entpacken](PORTABLE.md) · [Paketvergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598)
- [Test54a und 54b](TEST54.md) · [Prefill](PREFILL54.md) · [Reproduktion Test54](../verification/analysis54/README.md)
- [Test53](TEST53.md) · [Modellvorgaben](PROFILE53.md) · [NPU und GPU](NPU53.md) · [Reproduktion](../verification/analysis53/README.md)

- [Test52 und seine Schalter](TEST52.md) · [Prüfmatrix](CASES52.md) · [Reproduktion Test52](../verification/analysis52/README.md)
- [Aktueller Nachweisstand](STATUS.md) · [Roadmap mit offenen Aufgaben](ROADMAP.md) · [Erhalt bisheriger Erweiterungen](REGRESSION45.md)
- [Schalter für Test46 bis Test49](TEST48.md) · [Prüfserie Test50](TEST50.md) · [Zweigprüfung Test51](TEST51.md) · [Pakete und Prüfsummen](PORTABLE.md)
- [Entwicklungsregeln](../AGENTS.md) · [Vergleichsbasis](BASELINE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Reproduktion](../verification/analysis49/README.md)

## Umgebung und Methode

Windows x64, AMD Strix Halo gfx1151, HIP und der vorhandene Custom-Engine-Dialog in Unsloth Studio. Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält `hip` und das benachbarte `.kpack`. Es enthält keine Modellgewichte und keinen zweiten DeepSeek-Server.

Der Nachbau verifiziert 96 Dateien aus Test44, 100 aus Test45, 101 aus Test46, 102 aus Test47, jeweils 104 aus Test48 und Test49, 109 aus Test52, 113 aus Test53 und 120 aus Test54. Der Test54-Vollbau übersetzt alle acht Engine-DLLs einschließlich GGML neu. Testkopien für kleine Modellgeometrien gelangen nie ins Paket.

## Nächste Arbeiten

Die offenen Forschungsaufgaben und die Modellabnahme stehen getrennt in der [Roadmap](ROADMAP.md). Flash Next mit MTP, DFlash2 und dem Dualversuch getrennt betrachten. Bei Muse zwischen freier Ausgabe und entfernten Kopien unterscheiden. Bei Nano den Fall mit 7.359 Tokens zuerst ohne MTP untersuchen. Das Echtsystem und die installierten Modelle bleiben während der Entwicklung unangetastet.
