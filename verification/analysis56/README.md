# Test56 reproduzieren

[Bedienung](../../docs/BUILD56.md) · [Status](../../docs/STATUS.md) · [Paketnachweise](../../docs/PORTABLE.md) · [Vorherige Matrix](../analysis55/README.md)

## Produktionsbau

[Windows x64 HIP](../../.github/workflows/test56.yml) bezieht die fixierten Test44-Eingaben, führt die früheren Overlays in der bisherigen Reihenfolge aus und prüft vor dem Test56-Patch das vollständige Test55-Inventar. [stage.py](../../research/test56/stage.py) vergleicht danach 128 Dateien. Acht Engine-DLLs werden neu gebaut. Der Studio-Launcher, Runtime, Lizenzen und die zugehörigen Kernelpakete stammen aus der gebundenen Distribution. Der Windows-Runner führt die im Workflow genannten CPU-Prüfungen mit dem Paket aus. Ein gestartetes HIP-Binary auf einem CPU-Runner ist kein HIP-Leistungsnachweis.

Der gesonderte [Archivprüfer](archive.py) erwartet das unveränderte GitHub-Archiv, seinen SHA-256-Wert aus den Artefaktmetadaten, den 40-stelligen Bau-Commit, den geprüften Quellbaum, die Test43-Laufzeit und die separat exportierten DLL-Hashes. Er kontrolliert alle Mitglieder, Herkunft, Testmarker, DLLs, lokale Imports und den Ausschluss der isolierten Testhaken. [compare.py](compare.py) verifiziert die äußeren und inneren Hashes und alle Manifestdateien, bevor es acht extrahierte Bauten vergleicht. Die historischen Inventare und Skripte bleiben erhalten.

## Kontrollumfang

| Prüfung | Was gemessen wird | Abgrenzung |
| --- | --- | --- |
| [Host](../../.github/workflows/test56-host.yml) | SHA-256 des Windows-Deltas, ältere Testreihen, Auswahl, Budget, Controller, Abbruch, Medienentscheidung und Routing | Linux/CPU und UBSan für die im Workflow markierten Tests |
| [Ziel-Sampling](../test56/sampling_exact.cpp) | Je 300 Zyklen für 3 Seeds, 3 Zustandsbedingungen und 2 Temperaturen mit Breiten 0 bis 7. Zusätzliche Endtoken- und Zeilenfälle. | Produktionssampler mit kontrollierten Logits. Die Zustandsbedingungen simulieren Masken. Kein Beleg für Bitgleichheit verschiedener GPU-Graphen. |
| [Präfix und Rücknahme](dual.py) | Alle Annahmelängen bei 1 bis 7 Vorschlägen, drei Rücknahmetiefen, sofortige und verzögerte Nachführung, Fehlerpfade | Echte Methoden gegen Kontext-Doubles |
| [Merkmalszeilen](rows.py) | 22.500 Zeilen in fünf Microbatch-Größen, permutierte Schichtreihenfolge, Originalpuffer überschrieben, volle Warteschlange, fehlende Eingaben, Decode-Fehler | Produktionsmethoden gegen kontrollierte Puffer und simulierte Kontextaufrufe |
| [Medien](media.cpp) | Echte MTMD-Blöcke für Bild und Ton, serialisierte Platzhalter, Text mit Projektor, zehn Übergänge einschließlich Speicherhysterese und Logprobs, belegter Slot und Fehlerzustand | Originale Auswahlmethoden, simulierter Treiberbesitz |
| [Windows-Fälle](../../.github/workflows/test56-field.yml) | EOG, Stop, Limit, Abbruch, Streaming, HC-Datentypen, Startargumente, Profile, [beide DFlash2-Digests](sidecars.py) | DFlash2-Dateien werden temporär geprüft. Die Ziel- und MTP-Header beim Starttest sind synthetisch. |
| [Windows-CPU](../../.github/workflows/test56-cpu.yml) | Muse, Nano, Kontext, Persistenz, Q8, Verzweigungen und frühere Leistungsregeln | Synthetische Modellgewichte |
| [ONNX](../../.github/workflows/test56-runtime.yml) | Ablehnung einer reinen CPU-Bibliothek im NPU-Pfad, numerische CPU-Referenz und Cache | Kein physischer NPU-Provider |
| [Isoliertes HTTP-Paar](../../.github/workflows/test56-tiny.yml) | Separater CPU-Server mit kleinem Hybridziel, MTP und DFlash2. Direkter Vergleich mit Temperatur 0 und 0,6. Eigener Test für einen PNG-Upload mit CLIP/MLP-Projektor. | [tiny_build.py](tiny_build.py) ändert ausschließlich die wegwerfbare Kopie. Geometrie, Typ, Tap-Indizes und Digest entsprechen den synthetischen Modellen. Die erzwungene Übergabe des Kandidaten ersetzt die Windows-Autosuche in diesem Test. Der echte Produktionsparser läuft im separaten Starttest. |
| [Archivvergleich](../../.github/workflows/test56-packages.yml) | Test45, 48, 49, 52, 53, 54, 55 und 56. Nano direkt und mit MTP bei F16/Q8, Muse direkt, F32-Kontrolle für 54 bis 56 je Aufmerksamkeitsmodus. | CPU-Ausführung der extrahierten Server, keine Simulation der Benutzerhardware |

Der verbindliche Ausgang jedes Versuchs steht im [Status](../../docs/STATUS.md). Ein vorhandenes Prüfprogramm allein belegt kein bestandenes Ergebnis.

## Feldmessung

[report.py](report.py) liest lokale Logs als UTF-8 und gibt nur ausgewählte Zähler und bekannte Modusnamen aus. Es übernimmt keine Prompts, Benutzernamen oder Pfade. `Q4R_DUAL_CYCLE` wird begrenzt ausgegeben. Die Zeilen sind Beispiele. Aus ihrer Summe lässt sich weder der Gesamtanteil eines Kopfes noch der Durchsatz des Servers berechnen. Kumulative Nachführwerte je Prozess als Differenzen lesen. Für die Endtokenbilanz die vollständigen Abschlusszähler verwenden.

[device.py](device.py) verwendet einen privaten Windows-Server auf Loopback. Das Messwerkzeug gehört zur Entwicklung. Die Studio-Nutzung benötigt nur das Paket. Beispiele für die lokale Abnahme mit Variablen für die vorhandenen Dateien folgen hier.

```powershell
python verification/analysis56/report.py --test
python verification/analysis56/report.py $log
python verification/analysis56/device.py $exe --model $flash --projector $projector --context 131072 --tokens 130000 --pairs 4096/4096 --policies auto eager --temperature 0.6 --route auto --require-dual --interrupt
python verification/analysis56/device.py $exe --model $flash --context 131072 --tokens 130000 --pairs 4096/4096 --policies auto --temperature 0.6 --route draft-mtp --draft $mtp --interrupt
```

Der automatisierte Benchmark sendet Text mit reproduzierbaren Token-IDs. Ein mitgeladener Projektor ist kein Bildtest. Das Prüfprogramm verlangt bei `--require-dual` tatsächlich beobachtete Vorschläge beider Köpfe. Kurze Antworten und reine Wörterbuchtreffer können für diesen Nachweis unzureichend sein. Ein fehlender Beleg ist als solcher zu dokumentieren. Auch mit Seed 1937 kann geänderte Gleitkommaarithmetik eine Abweichung verursachen. Die erste abweichende Position prüfen und keine Messreihe stillschweigend verwerfen.

Im Studio zusätzlich je drei gepaarte Durchläufe mit freiem Text, Code, Nummerierung und Bildhistorie. Jeweils reiner Text, Bild, Folgefrage mit demselben Bild, danach eigenständiger Text ohne Bild. Den Ablauf mit Stop und manuellem Abbruch wiederholen. Die Vergleichsgruppe umfasst Test55, Test56 mit Einzel-MTP, Einzel-DFlash2, Zielmodell, Dual mit sofortiger und mit verzögerter Nachführung. Kontextanker sind kurz, 16k, 64k, 130k und, soweit das Gerät zulässt, 200k. Gleiche KV-Typen, Seeds, Sampling-Kette, Prompts und Ausgabelimits verwenden. Kalten Prefill, Zeit bis zur ersten sichtbaren Ausgabe, Median und schlechtesten Durchsatz, Speichermaximum, ausgegebene Tokens und erfolgreiche Folgeanfrage separat melden. Für die bisherigen Nano- und Muse-Fälle gilt das [Test55-Verfahren](../analysis55/README.md).
