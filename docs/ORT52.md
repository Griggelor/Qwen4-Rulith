# ORT52: optionaler Vitis-AI-MatMul

`src/ort52.h` stellt `q4r52::ort_ready()` und `q4r52::ort_mm(x, w, out, k, m, n)` als C++17-Header bereit. `x` ist zeilenweise `[n,k]`, `w` zeilenweise `[m,k]` und `out` zeilenweise `[n,m]`; berechnet wird `X * W^T`. Die Gewichte werden für jeden Aufruf als konstanter ONNX-Initializer eingebettet. Alle Puffer müssen gültig und ausreichend groß sein; parallele Veränderungen an ihnen während des Aufrufs sind nicht zulässig. Der Rückgabewert `true` zeigt den erfolgreichen ORT-Aufruf an; bei `false` bleibt `out` unverändert.

Unter Windows mit dem C-Header `onnxruntime_c_api.h` (API-Version 21, ONNX Runtime 1.21) wird die Runtime dynamisch geladen, ohne Link-Abhängigkeit. `Q4R_ORT52_DLL` muss einen absoluten, lokalen Laufwerkspfad zu einer **vertrauenswürdigen** ONNX-Runtime-DLL angeben, beispielsweise `C:\trusted-ort\onnxruntime.dll`. Netzwerk- und relative Pfade werden abgelehnt. DLL und zugehörige Provider-Abhängigkeiten müssen vom Anwender installiert und vertrauenswürdig sein. Es findet weder ein Download noch eine Installation statt. Außerhalb dieser Windows-Konfiguration gibt die Schnittstelle stets `false` zurück.

Die Runtime muss den dedizierten C-API-Einstieg `SessionOptionsAppendExecutionProvider_VitisAI` und den passenden Vitis-AI-Provider unterstützen. CPU-EP-Fallback wird mittels `session.disable_cpu_ep_fallback=1` abgeschaltet; kann der Provider den Graphen nicht übernehmen, schlägt die Session-Erstellung fehl. `ort_ready()` prüft Laden und Providerregistrierung, nicht die tatsächliche Ausführbarkeit eines bestimmten Graphen oder die Verfügbarkeit einer NPU. Ob ein Provider intern die NPU verwendet, hängt von seiner Implementierung und Konfiguration ab; der erfolgreiche Aufruf allein belegt dies nicht. Mit einer kompatiblen AMD-Installation und ihren Diagnosetools muss die Hardware-Ausführung separat bestätigt werden. Nicht jede Installation unterstützt diesen FP32-MatMul oder die vorgegebenen Provider-Standardeinstellungen; dann erfolgt ein Fehler, keine CPU-Ersatzrechnung.

Jeder Aufruf erzeugt und zerstört eine eigene Session; es gibt keinen Session- oder Gewichtscache. Aufrufe werden serialisiert. Maximale Größen sind 4.194.304 Gewichte, je 1.048.576 Eingabe- und Ausgabewerte und 67.108.864 Skalarprodukte. Diese Grenzen beschränken die eigenen Datenmengen, garantieren jedoch weder ein Zeitlimit noch eine Obergrenze für Speicher oder Cache-Dateien innerhalb der Hersteller-Runtime. Session-Erstellung und Ausführung sind synchron und können lange dauern; für harte Zeit- und Ressourcenlimits ist Prozessisolierung erforderlich.

Test ohne Hardware, im Repository-Elternverzeichnis:

```sh
c++ -std=c++17 -Iwork/rulith/src/llama.cpp/src verification/test52/ort52.cpp -o ort52-test
./ort52-test
```

Für den Hardware-Test unter Windows mit gesetztem `Q4R_ORT52_DLL` das Programm mit `--npu` aufrufen. Der Test verlangt Registrierung und erfolgreiche Ausführung und vergleicht ein kleines Ergebnis mit einer Toleranz von 0,1. Ein Fehlschlag kann auf fehlende Provider-Unterstützung, Konfiguration oder nicht unterstützte Tensorformen hinweisen; ein Erfolg ersetzt nicht die separate Bestätigung der NPU-Ausführung.
