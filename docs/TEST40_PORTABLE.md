# Test40 · portables HIP-Paket

Test40 wird aus dem auf beide ZIP-Ebenen gepinnten Test39-Artefakt gebaut und in einem neuen Ordner bereitgestellt. `hip` und `.kpack` bleiben Geschwister. Das Verzeichnis `ds41` und die darin nur für die separate DeepSeek-Engine mitgelieferten Laufzeitkopien entfallen. Die historischen Lizenz- und Herkunftsbelege bleiben erhalten. Installierte Engines und ältere Pakete werden nicht verändert.

Der HIP-Einstieg verwendet den aus exakt gepinnten Test26-Quellen neu gebauten Profil-Launcher. Er startet den vorhandenen lokalen PathFix und benötigt kein `ds41`. Das Paket prüft Windows-x64-PE-Dateien einschließlich regulärer und verzögerter lokaler Importsymbole, die unveränderten beiden `.kpack`-Dateien, Lizenzdateien, Quell- und Paketbestände sowie Größen und Hashes. Zusätzlich starten `--version` und `--help` bei absichtlich falschem externem ROCm-Katalog aus einem fremden Arbeitsverzeichnis. Die vorhandenen 50 Profilfälle laufen ebenfalls ohne `ds41`. Dynamisches Nachladen ist damit nicht vollständig geprüft.

`source40.json` wird gegen den im verifizierten Test39-Paket enthaltenen Quellnachweis verglichen. Jede gestagte Datei wird erneut anhand ihrer Größe und ihres Hashes geprüft. Das Paketmanifest dokumentiert den Elternhash, den Quellnachweis und die Hostprüfung. GPU- und Unsloth-Studio-Prüfungen sind gesondert durchzuführen. Aus einem erfolgreichen Hosttest folgt keine Aussage über Geschwindigkeit oder Modellqualität.

## Nachweis vom 20. Dezember 2026

[Build 46d483c7145b](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676) · [Geprüftes Artefakt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963) · [Beide Prüfsummen](TEST40.md#download-prüfen)

Der unabhängige [Vergleich](../verification/analysis40/portable.py) prüft den Download gegen den von GitHub gemeldeten SHA-256-Wert und [das bytegenau festgelegte Test39](TEST39.md). Er prüft die x64-Kennungen noch einmal und sucht nach den vier früheren DeepSeek-Routermerkmalen im Starter. Alle vier sind in Test39 enthalten und in Test40 entfernt. `Q4R_TEST26_PROFILE`, der Aufruf von `q4r-pathfix.exe` und das Profil `auto-mtp` sind erhalten.

| Nachweis | Ergebnis |
| --- | --- |
| ZIP-Einträge | 328 einschließlich Manifest, darin 50 Lizenz- und Herkunftsdateien |
| Entfernt | Ausschließlich 273 Dateien unter `ds41/` |
| Neu | `licenses/test39-manifest.json` und `licenses/test40-source.json` |
| Geändert gegenüber dem Inventar | `START_HIER.txt`, `hip/llama-server.exe`, `hip/ggml-hip.dll`, `hip/llama-server-impl.dll`, `hip/llama-common.dll`, `hip/llama.dll`, `hip/mtmd.dll` |
| Archivgröße | 150.564.618 Byte außen, 150.564.410 Byte innen |
| Summe der entpackten Dateien | 419.204.877 Byte gegenüber 795.745.498 Byte in Test39 |

Für die Wiederholung im vollständigen gestagten Quellbaum von Test40 die beiden GitHub-Archive als `outer40.zip` und `outer39.zip` verwenden.

```bash
python3 verification/analysis40/portable.py outer40.zip outer39.zip work/rulith/src/llama.cpp 37e0b8f71315b14bc210cdbff91691f04b4aafbb8a649cc45032ad6f3410703c 46d483c7145bb14ca8613cf7b1de06c3a350d1e3
```

Dieser Stand bleibt ein GitHub-Actions-Testpaket. Es gibt keinen Release-Tag. Die installierte Engine wird durch den Bau nicht verändert.
