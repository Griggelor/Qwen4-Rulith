# Einstieg · Test57

**[Test57 im Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50826604971)** · [Arbeitszweig](https://github.com/Griggelor/Qwen4-Rulith/tree/test57-nano-vision) · [Prüfstatus](STATUS.md) · [Testplan](BUILD57.md) · [Roadmap](ROADMAP.md)


Vergleichszweig [test55-auto-media-replay](https://github.com/Griggelor/Qwen4-Rulith/tree/test55-auto-media-replay). [Windows-Paket](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50805586325/artifacts/17441606312) · [Prüfsummen und Entpacken](PORTABLE.md) · [Anwendung und Schalter](BUILD55.md) · [Prüfstatus](STATUS.md) · [Reproduktion](../verification/analysis55/README.md)

Flash Next mit einem Slot und geladenem Projektor starten. Für die automatische Wahl beide alten Drafter-Paare entfernen. MTP erhält bei zwei passenden Köpfen Vorrang. Der Server entscheidet je nach Text, Bild, Audio und wirksamer Historie über die Vorschläge. Der erste Blick ins Protokoll gilt `Q4R_ENGINE55` und `Q4R_MEDIA55`.

Die [sieben Arbeitspakete](TEST55.md) sind im Testbau vertreten. [Test54-Feldbefunde](FIELD54.md) und [sieben archivierte Bauten](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50810280763) liefern die Vergleichsbasis. Der [erste Feldtest mit 27 Antworten](FIELD55.md) dokumentiert einen Nano-Fehler nach dem Start, die Flash-Bildhistorie und die erreichten Kopiertiefen bei Muse.

- [Test54a und 54b](TEST54.md) · [Prefill](PREFILL54.md) · [Reproduktion Test54](../verification/analysis54/README.md)
- [Test53](TEST53.md) · [Modellvorgaben](PROFILE53.md) · [NPU und GPU](NPU53.md) · [Reproduktion](../verification/analysis53/README.md)

- [Test52 und seine Schalter](TEST52.md) · [Prüfmatrix](CASES52.md) · [Reproduktion Test52](../verification/analysis52/README.md)
- [Aktueller Nachweisstand](STATUS.md) · [Roadmap mit offenen Aufgaben](ROADMAP.md) · [Erhalt bisheriger Erweiterungen](REGRESSION45.md)
- [Schalter für Test46 bis Test49](TEST48.md) · [Prüfserie Test50](TEST50.md) · [Zweigprüfung Test51](TEST51.md) · [Pakete und Prüfsummen](PORTABLE.md)
- [Entwicklungsregeln](../AGENTS.md) · [Vergleichsbasis](BASELINE.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md) · [Reproduktion](../verification/analysis49/README.md)

## Umgebung und Methode

Windows x64, AMD Strix Halo gfx1151, HIP und der vorhandene Custom-Engine-Dialog in Unsloth Studio. Rulith 0.10.0, Engine `e71cd5c6`, ROCm `10.2.0a20260925`. Das Paket enthält `hip` und das benachbarte `.kpack`. Es enthält keine Modellgewichte und keinen zweiten DeepSeek-Server.

Der Nachbau verifiziert 96 Dateien aus Test44, 100 aus Test45, 101 aus Test46, 102 aus Test47, jeweils 104 aus Test48 und Test49, 109 aus Test52, 113 aus Test53, 120 aus Test54 und 126 aus Test55. Der Test55-Vollbau übersetzt alle acht Engine-DLLs einschließlich GGML neu. Testkopien für kleine Modellgeometrien gelangen nie ins Paket.

## Nächste Arbeiten

Die offenen Forschungsaufgaben und die Modellabnahme stehen getrennt in der [Roadmap](ROADMAP.md). Flash Next mit MTP, DFlash2 und dem Dualversuch getrennt betrachten. Bei Muse zwischen freier Ausgabe und entfernten Kopien unterscheiden. Bei Nano zuerst den Fehler im Tekken-Tokenizer eingrenzen und danach den 7.359-Token-Vergleich ohne und mit MTP nachholen. Das Echtsystem und die installierten Modelle bleiben während der Entwicklung unangetastet.
