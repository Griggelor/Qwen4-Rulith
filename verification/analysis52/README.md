# Test52 reproduzieren

Der [Windows-Bau](../../.github/workflows/test52.yml) spielt alle historischen Stufen bis Test49 in Reihenfolge ein, prüft das Elterninventar und übernimmt das [Test52-Delta](../../research/test52/engine.patch). Die Inventare und Startkennung müssen zusammenpassen. Die HIP-Distribution verwendet die festgeschriebenen GGML-Bibliotheken aus Test44, die Studio-Laufzeit aus Test43 und vier neu gebaute Engine-Bibliotheken. Die [CPU-Suite](../../.github/workflows/test52-cpu.yml) enthält getrennte synthetische Zulassungen. Keine ihrer Binärdateien wird geliefert.

## Prüfungen ohne Zielgerät

Auf Linux mit GCC, Python 3 und UBSan wird der wie im Workflow vorbereitete Quellbaum geprüft. Die Befehle sind Entwicklungstests und gehören nicht zum Start des Studio-Pakets.

```sh
ENGINE=work/rulith/src/llama.cpp
python3 verification/analysis52/replay.py "$ENGINE"
python3 verification/analysis52/test_trio.py
```

Der Durchlauf prüft das 109-Dateien-Inventar, die bisherigen Quellen und Grenzfälle, die sieben Sampling-Verteilungen mit je 200.000 Beobachtungen, die Host-Maske, die Zwei-Kontext-Projektion aus Test50 und den neuen GGML-Knoten. Bei einem absichtlich falschen Vergleichswert muss der Knoten die Referenz bitgenau erhalten. Die Speicherprüfung erzwingt die 4-GiB-Grenze mit dünn belegten Dateien in einem temporären Verzeichnis. Sie prüft auch den Sperrkonflikt mit einer zweiten Speicherinstanz, Abbruch vor dem Umbenennen, geändertes Modell, abweichende Einstellungen, Präfixänderung, Verkürzung, Manipulation, Verdrängung, fremde Dateien und Neuaufbau. Sie ersetzt nicht die Windows-Prüfung mit einem echten Modellzustand.

Der [isolierte ORT-Vergleich](../../.github/workflows/test52-runtime.yml) bezieht das [Windows-x64-Paket der Version 1.21.0](https://pypi.org/project/onnxruntime/1.21.0/#files) nur für den Prüflauf. Der Test entnimmt die DLL nach SHA-256-Prüfung ohne Installation. Die unveränderte NPU-Schnittstelle muss sie als reinen CPU-Anbieter ablehnen. Der unabhängige CPU-Lauf mit eigenen Sitzungsoptionen muss die generierte ONNX-Matrixmultiplikation ausführen und alle vier Ergebnisse liefern. Das [C-API-Headerfile](https://github.com/microsoft/onnxruntime/blob/v1.21.0/include/onnxruntime/core/session/onnxruntime_c_api.h) wird separat gegen SHA-256 geprüft. Das Paket führt den MIT-Hinweis mit.

## Unabhängige Auswertung

```sh
python3 verification/analysis52/evidence.py cpu-job.log
python3 verification/analysis52/archive.py Test52.zip "$OUTER_DIGEST" "$BUILD_COMMIT" "$ENGINE" test43.zip native44.zip
```

Die erste Prüfung liest das vollständige CPU-Jobprotokoll lokal und exportiert nur Zähler. Die zweite prüft den GitHub-Digest, alle Nutzlastdateien, Herkunft, Testmarker, Ausschluss der isolierten Testkennungen, Bibliotheken, Lizenz und PE-Importe. Für den Vergleich der vier ausgelieferten Versionen verwendet [compare.py](compare.py) die archivierten Prüfsummen und die unveränderten Test50-Methoden.

## Vorbereiteter Flash-Dualversuch

[trio.py](trio.py) ist ausschließlich für ein später freigegebenes Entwicklungsgerät mit lokalem Ziel, MTP-Kopf und zugelassenem DFlash2-GGUF gedacht. Es ist kein Teil des Studio-Pakets. Es startet nacheinander den direkten Zielpfad und beide Dualvarianten mit identischen Eingaben. Die Daten umfassen Wiederholungen mit einem geänderten Feld, einen entfernten Abschnitt, freie Codefortsetzung, kurze Begrenzung sowie warme und kalte Varianten. Geprüft werden beide tatsächlich verwendeten Modellarme, Kopien bis sieben, Ablehnung in einer breiten Runde und Tokenparität. Ein fehlender Treffer ist fehlende Abdeckung. Der Test meldet in diesem Fall keinen Erfolg. Die [Auswertungskontrollen](test_trio.py) prüfen nur den Parser. Sie belegen keine Ausführung der drei realen Modelle.

Vor einer Leistungsentscheidung sind zusätzliche Studio-Läufe bei identischen Einstellungen, drei wechselnde Reihenfolgen und die [Messvorgaben](../../docs/BENCHMARK_PROTOCOL.md) erforderlich. Die Tests veröffentlichen weder Eingaben aus privaten Sitzungen noch Gewichte oder lokale Benutzerpfade.
