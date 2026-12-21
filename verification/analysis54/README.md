# Test54 reproduzieren

[Stand und Grenzen](../../docs/STATUS.md) · [Bedienung](../../docs/TEST54.md) · [Prefill](../../docs/PREFILL54.md)

## Quellstand und Windows-Bau

1. [Native Pipeline](../../.github/workflows/test54.yml) aus einem sauberen Checkout ausführen. Die Test44-Vorbereitung prüft die festgeschriebenen Quellen. Die Stufen 45, 48, 49, 52 und 53 bleiben unverändert. [Stufe 54](../../research/test54/stage.py) prüft das vollständige vorherige Inventar, wendet ein separates Overlay an und prüft das [Ergebnis](../../research/test54/expected.json).
2. Die bestehende SDK-Prüfung lädt nur den festgeschriebenen ORT-Header. Der Build verwendet das festgeschriebene ROCm-Werkzeug und den Studio-Launcher aus der historischen Lieferkette. Alle acht Engine-DLLs werden neu gebaut. `NATIVE54` meldet pro DLL Größe und SHA-256 vor der Verpackung. Die [Digest-Prüfung](../../.github/workflows/test54-digests.yml) liest nur den festgelegten Lauf mit passendem Commit. Bei einem Neubau sind dessen tatsächliche IDs zu verwenden.
3. [Paketprüfung](archive.py) mit dem äußeren GitHub-Archiv, dessen SHA-256, der vollständigen Build-SHA, dem geprüften Engine-Verzeichnis, dem Test43-Archiv und dem JSON der acht nativen DLL-Hashes ausführen. Die Prüfung kontrolliert das innere Archiv, alle Manifestwerte, den unveränderten Runtime-Anteil, die Importe, DLL-Nachweise und Lizenzen. Test- und Diagnostikprogramme werden nicht mitgeliefert.
4. Die [Windows-CPU-Pipeline](../../.github/workflows/test54-cpu.yml) verwendet den getrennten synthetischen Kontrollbau und frühere Regressionstests. [Auswertung](../analysis53/evidence.py) übernimmt nur Zähler aus dem Joblog. Die [ONNX-Prüfung](../../.github/workflows/test54-runtime.yml) ist ein isoliertes CPU-Orakel. Sie prüft auch die Ablehnung einer reinen CPU-Bibliothek im Produktionsweg.

Die [sechs archivierten Distributionen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772652598) werden durch [diesen Workflow](../../.github/workflows/test54-packages.yml) getrennt heruntergeladen und gegen ihre jeweiligen äußeren und inneren Pins sowie jeden Manifest-Eintrag geprüft. Für Test54 gelten [dieses Paket](package.json) und [diese Bau-Hashes](native.json). Der [Digest-Job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50772109272) hat alle acht Bibliotheken aus dem Windows-Protokoll verifiziert.

## Neue Tests

Der [Hostlauf](../../.github/workflows/test54-host.yml) überträgt den hashgeprüften Windows-Quellstand auf Linux und startet `python3 verification/analysis54/replay.py engine`. Darin liegen die bisherigen Test53-Kontrollen und die folgenden Ergänzungen.

- [Planer](prefill54.cpp) prüft Geometrie, Budget, Überläufe, Abdeckung und Masken. [GGML-Graph](prefill_graph.cpp) prüft Indexwerte und ausgewählte Zeilen bei F16 und Q8_0. Die CPU führt den Gather-Flash-Operator nicht aus.
- [Kernelauszüge](kernel_host.py) entnehmen dem Overlay die echten Bedingungen und Rechenabschnitte. [Hostsimulation](kernel_host.cpp) ersetzt GPU-Streams und Events durch Protokollierung, trennt zwei Barrieren in serielle Phasen und prüft Rangfolge sowie die Screening-Arithmetik mit exakt darstellbaren Werten. Sie simuliert keine tatsächliche GPU-Synchronisierung, Speicherkohärenz oder WMMA-Ausführung.
- [GDP](gdp54_host.py) prüft den realen GGML-Matcher. Weitere Kontrollen prüfen die Expertenverteilung, Sperrschalter, Nullgruppen, Router und die Ausgabegrenzen. [Trace-Test](profile_test.py) lehnt fehlende Marker, falsche Summen und unvollständige Listen ab.
- Die [Windows-Sonden](../../.github/workflows/test54-probes.yml) werden zu separaten Objekten übersetzt. Für den Gerätetest `prefill_graph.cpp` mit `PROBE54_HIP` und `gdp54_device.cpp` getrennt gegen die passenden Importbibliotheken von ggml-base und ggml-hip linken. Das eigenständige [Screening-Programm](screen54_probe.hip) hat eine eigene HIP-Kompilierung. Der Build auf einem Windows-Runner liefert keinen Nachweis über die Ausführung auf der Radeon.

## Gerätevergleich für die Entwicklung

Für die Prefill-Sonde `GGML_CUDA_DISABLE_GRAPHS=1`, `STRIX_FA_GATHER_CHECK=1` und `Q4R_NANO54_TRACE=1` setzen. Sechs Indexer- und sechs Gather-Meldungen sind zusätzlich zum erfolgreichen Prozessende erforderlich. Die Sonde vergleicht identische maskierte und unmaskierte Rechenwege, echte Top-k-Zeilen mit einem unabhängigen Dekoder und den Attention-Ausgang bei genau einer sichtbaren Zeile. Der integrierte Diagnosepfad vergleicht außerdem die vollständige Ausgabe mit der expliziten Referenz. Für GDP beide GDP-Schalter setzen. Die Sonde prüft ein absichtlich vorbelegtes Zwischenergebnis auf tatsächliche Fusion.

Die folgenden Beispiele gelten für die Entwicklungsumgebung. Zum normalen Laden in Studio sind keine Skripte nötig.

```powershell
python verification/analysis54/prefill_ab.py $exe --model $nano --cache q8_0 --tokens 7359 --batch 512 --features direct
python verification/analysis54/prefill_ab.py $exe --model $nano --cache f16 --tokens 7359 --batch 2048 --features pair tail
python verification/analysis54/profile_prefill.py $trace --require direct prune
```

Der Vergleich startet jeweils nur einen lokalen Server. Er benötigt eine lokale GGUF-Datei für Nano und nutzt keine externen Dienste. Für synthetische CPU-Kontrollen ersetzt `--cpu-fixture` die Option `--model`. Zeit- und Dispatchmessungen des echten Modells sind ausdrücklich getrennt zu bewerten.
