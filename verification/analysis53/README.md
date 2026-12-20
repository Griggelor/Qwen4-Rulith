# Test53 reproduzieren

Der [HIP-Bau](../../.github/workflows/test53.yml) übernimmt die verifizierten Test52-Quellen und wendet ausschließlich das [Test53-Delta](../../research/test53/engine.patch) an. Die [113 Dateihashes](../../research/test53/expected.json), die feste Herkunft des GGML-Backends und die Studio-Laufzeit bleiben prüfbar. Die [Windows-CPU-Suite](../../.github/workflows/test53-cpu.yml) baut einen separaten Kontrollserver. Die Testmakros sind im portablen Paket verboten. Die [ONNX-Prüfung](../../.github/workflows/test53-runtime.yml) bezieht nur für den Test die per SHA-256 geprüfte unveränderte CPU-DLL aus dem offiziellen 1.21.0-Paket.

## Entwicklungsprüfungen

Der [Hostlauf](../../.github/workflows/test53-host.yml) bereitet die ältere Quellkette unter Windows vor. Eine direkte Linux-Vorbereitung scheiterte am Test40-Inventar. Der Workflow übernimmt die Quelldifferenz nach SHA-256-Prüfung auf die gepinnte Linux-Arbeitskopie und verifiziert jede inventarisierte Datei. Für einen bereits vorbereiteten Baum gelten die folgenden Befehle.

```sh
ENGINE=work/rulith/src/llama.cpp
python3 verification/analysis52/test_trio.py
python3 verification/analysis53/replay.py "$ENGINE"
```

Der Durchlauf wiederholt das Test52-Prüfprogramm. Zusätzlich prüft er die Profil- und Zweigregeln sowie die tatsächliche GGML-Ausführung auf CPU. Die [Graphprüfung](../test53/projection.cpp) zählt die von der verbleibenden Multiplikation erzeugten Spalten. Sie verlangt das Fehlen der vollständigen Multiplikation in den aufgeteilten Graphen und vergleicht die gesamte Ausgabe. Die [Kodierungsprüfung](encoded.cpp) erzwingt die Wiederherstellung mit F16, Q8_0 und Q4_0, geänderte Ausgabeanzahl, nicht endliche Werte und erneute Freigabe. Die Zeitwerte in den isolierten Reglerprüfungen sind gesteuerte Eingaben.

```sh
python3 verification/analysis53/evidence.py cpu.log
python3 verification/analysis53/archive.py Test53.zip "$OUTER_DIGEST" "$BUILD_COMMIT" "$ENGINE" test43.zip native44.zip
```

Das erste Programm gibt nur aggregierte Zähler aus. Das zweite prüft das GitHub-Archiv und alle Nutzlastdateien, Herkunft, Testmarker, Ausschluss der isolierten Testkennungen, Bibliotheken, Lizenz und PE-Importe. Für die spätere Geräteprüfung gelten [Modellfälle](../../docs/CASES52.md) und [NPU-Bedingungen](../../docs/NPU53.md). Weder die CPU-Kontrolle noch der Start einer HIP-Distribution auf einem Windows-Runner belegen GPU- oder NPU-Ausführung.

## Vergleich der archivierten Distributionen

Der [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50696824391) lud alle fünf Originalarchive über ihre festen IDs, verglich die äußeren und inneren Hashes und prüfte den Inhalt jeder Manifestdatei. [compare.py](compare.py) verwendete für alle dieselben erzeugten Gewichte und dieselben Test50-Methoden. Muse direkt und Nano direkt sowie mit MTP bei F16 und Q8_0 stimmten überein. Für Test53 wurden zusätzlich die kompakte Q8_0-Auswahl, die Wiederherstellung und neun Profilfälle erneut am heruntergeladenen Paket geprüft. Die synthetischen CPU-Modelle erreichen die realen GPU-Headerbedingungen nicht. Die neun Profilfälle prüfen deshalb zusätzlich die Auswahl am tatsächlichen Launcher anhand synthetischer Header.

## Lokale Auswertung eines Gerätelaufs

[Die Auswertung](npu.py) liest die Zähler eines einzelnen lokalen Serverprotokolls und gibt keine Originalzeilen aus. Sie trennt Vergleichsfehler von Wiederherstellungsversuchen und aggregiert Graphzeiten pro Phase. Ein fehlender Geräteaufruf, eine CPU-Kontrolle oder ein kurzer Ausschnitt dürfen nicht als Nachweis eines NPU-Gewinns interpretiert werden. Die [Parserprüfung](test_npu.py) prüft ungültige Zeilen, Modusvermischung und den Ausschluss von Originaltext.

```sh
python3 verification/analysis53/test_npu.py
python3 verification/analysis53/npu.py server.log
```
