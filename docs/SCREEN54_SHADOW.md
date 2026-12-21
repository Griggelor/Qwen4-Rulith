# Test54a · Schattenprüfung des Nano-Ausgabekopfs

Die Diagnose ist als eigener Schalter in Test54 integriert. Ein normaler vollständiger GGML-Ausgabekopf läuft zuerst und bleibt für alle Aufrufer maßgeblich. Die Prüfung verändert weder dessen Logits noch das ausgewählte Token. Sie ist langsam, synchronisiert den HIP-Stream und dient ausschließlich der Forschung. Sie ist keine Beschleunigung.

## Aktivierung und Grenzen

Die Prüfung ist standardmäßig aus. Der Graph markiert ausschließlich den direkten Q8_0-Ausgabekopf eines Nano-Trunks mit einem Token, einer Ausgabespalte und einer einzelnen Sequenz, ohne Training oder MTP-Draft. Ein zusätzliches LoRA-Ergebnis wird nicht markiert. Voraussetzung ist `Q4R_NANO_SCREEN54_SHADOW=1`. Die GPU-Prüfung läuft nur bei `GGML_CUDA_DISABLE_GRAPHS=1`, tatsächlich nicht laufender Stream-Capture, gfx1151, direkt auf demselben Gerät liegenden normalen GPU-Puffern, zusammenhängenden Q8_0/F32-Tensoren, passenden Dimensionen und dem erwarteten `output.weight`. Die Einzelheiten stehen in `src/screen54-shadow-gate.h` und `ggml/src/ggml-cuda/screen54-shadow.cuh` im erzeugten Quellbaum. Nicht erfüllte Bedingungen überspringen die Prüfung und erhalten den normalen Pfad.

Die Prüfung bildet die grobe Darstellung und die Restnorm direkt je Zeile, statt sie vorzubereiten. Sie wählt mit einer L2-Schranke Kandidaten aus und rechnet deren Skalarprodukte in FP64 erneut aus. Anschließend vergleicht sie den vollständigen GGML-FP32-Sieger sowohl mit der Kandidatenmaske als auch mit dem FP64-Kandidatensieger. Die Meldung `Q4R_NANO_SCREEN54_SHADOW` enthält nur Größen, Kandidatenzahl und drei Diagnosefelder: `finite`, `retained`, `exact_match`. `finite=0` macht das Ergebnis unentscheidbar. `retained=0` oder `exact_match=0` zeigt einen Fehlschlag des jeweiligen Vergleichs. Token-IDs und Logits werden nicht protokolliert. Ein übereinstimmender Einzelfall beweist keine allgemeine Korrektheit.

Die Schwelle stammt aus dem bereits berechneten GGML-FP32-Wert der ersten Zeile, während die Schranke und die Nachrechnung FP64 verwenden. Der Rundungsaufschlag ist empirisch, die Gleichheit der Rechenreihenfolgen nicht bewiesen. Diese Unsicherheit ist gerade der Grund für den Schattenvergleich und schließt produktive Auswahl aus. Die Prüfung darf auch bei Sampling, Grammatik oder Logprobs laufen, da die vollständige Ausgabe immer unverändert bleibt. Sie trifft keine Aussage über deren Sampling-Semantik.

## Bisherige Prüfung

- **PASS, Host:** reine Syntaxprüfung von `src/models/nemochonk.cpp` mit dem vorhandenen C++-Compiler. Separate Assertions prüfen die Graph-Zulassung einschließlich ausgeschaltetem Zustand und aller einzelnen Ausschlüsse.
- **PASS, Host:** [ganzzahlige Screening-Prüfung](../verification/analysis54/screen54_host.py), siehe [SCREEN54](SCREEN54.md).
- **NOT_RUN:** tatsächlicher Backend-Dispatch und Schattenmeldungen, gfx1151, echte Nano-Gewichte, Tokenparität und Windows/Studio. Es liegen keine Leistungsmessungen vor.

Die Host-Zulassung lässt sich mit `c++ -std=c++17 -Iengine/src verification/analysis54/screen54_gate_test.cpp -o screen54_gate_test` und anschließendem Aufruf von `screen54_gate_test` aus dem gemeinsamen Arbeitsverzeichnis prüfen. Insbesondere müssen positive und negative Zulassungen, Capture-Ausschluss, nicht endliche Eingaben, Gleichstände und unterschiedliche GGML-Ausführungswege anhand echter Dispatch-Nachweise und unveränderter vollständiger Logits geprüft werden. Der eigenständige [Geräteprototyp](../verification/analysis54/screen54_probe.hip) ersetzt diese Prüfung nicht.

[Integration und Schalter](TEST54.md) · [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) · [Aktueller Nachweisstand](STATUS.md)
