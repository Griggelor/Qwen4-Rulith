# Test54a · Nano GDP nach dem letzten Update

Die beiden Versuche sind standardmäßig aus und werden vor dem Prozessstart einzeln eingeschaltet. Ein neuer HIP-Bau einschließlich GGML ist erforderlich. Das Test53-Rezept mit den wiederverwendeten GGML-Bibliotheken enthält diesen Kernel nicht.

| Schalter | Auswahl für eine Sequenz |
| --- | --- |
| `Q4R_NANO54_GDP=1` | 1 bis 4 Zeilen, etwa direkter Decode und kurze Verifikation |
| `Q4R_NANO54_GDP_PREFILL=1` | 5 bis 32.768 Zeilen, einschließlich längerer Verifikation und Prefill |

Die Zeilenzahl bezeichnet die Originaltokens vor der Aufteilung in drei Updates. Nur der exakte Wert `1` aktiviert einen Bereich. Die Auswahl unterscheidet keine Anfragetypen gleicher Länge.

## Abgrenzung und Rechenweg

[Gufo #2263](https://github.com/gufo-org/gufo/pull/2263) fasst in der [untersuchten Revision](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/src/models/nemochonk_nano/hip/nemochonk_mega_gdp.hip) auch Projektionen, Faltung und Rekurrenz zusammen. Die hiesige Eigenimplementierung beschränkt sich auf den GDP-Ausgang nach Auswahl des dritten Updates. Jeder Block liest unabhängig einen Kopf mit 64 Werten. Damit entfallen Wartebedingungen zwischen Blöcken. Die Quelltexte von Gufo wurden nicht übernommen.

Ein HIP-Aufruf berechnet SiLU der Gate-Projektion, multipliziert sie mit dem kompakten GDP-Ergebnis und führt die RMS-Normierung pro Kopf mit anschließender Gewichtung aus. Die zwei Umformungen sind reine Sichten. Der bisherige HIP-Pfad kann SiLU und Multiplikation schon zusammenfassen. Die neue Fusion entfernt außerdem die Zwischenausgaben vor und nach RMSNorm. Sie verwendet den vorhandenen SiLU-Helfer, die skalare FP32-Reduktion aus GGML mit 256 Threads, das Epsilon des Graphen und dieselbe Reihenfolge bei der Multiplikation. Die 64 Gewichte werden für alle 24 Köpfe wiederverwendet.

Der vorhandene Pfad verantwortet weiterhin Projektionen, Faltung, die drei Zustandsupdates, Snapshot-Abstände, Rücknahme und Wiederherstellung. [Test40](TEST40_GDP.md) bleibt separat schaltbar. Das neue Geräteteil erhält ausschließlich Gate, kompakten Ausgang, Normgewichte, Ziel und Epsilon.

## Rückfall und Nachweis

Der Graph markiert die Gate-Operation ausschließlich bei der Nano-Geometrie 128/64 mit 24 Köpfen, drei Updates und einer Sequenz. Der HIP-Pfad verlangt gfx1151, Wave32, lokale Gerätepuffer, zusammenhängende FP32-Daten und den vollständigen privaten Teilgraphen. Zusätzliche Leser oder Ausgaben der Zwischenwerte, konkurrierende Stream-Ereignisse, Vektor-RMS, deaktivierte Backend-Fusion sowie unzulässige Adressüberschneidungen behalten die bisherige Ausführung. Ein exakt deckungsgleicher Eingang ist zulässig, weil jeder Block seinen eigenen Abschnitt vor dem Schreiben liest. Das gemeinsame Normgewicht darf sich nie mit dem Ziel überschneiden.

**Host PASS.** [gdp54.cpp](../verification/analysis54/gdp54.cpp) baut echte GGML-Graphen auf und verwendet den produktiven Graph- und Speicherprüfer. Geprüft wurden 1, 2, 3, 4, 5, 64, 7.359, 32.768 und 32.769 Zeilen, beide Schalter, fremde Markierung, zusätzlicher Leser, sichtbares Zwischenergebnis, Datentyp, Gewichtslänge, Epsilon und Speicherüberlappungen. GCC prüfte auch die geänderte Modellquelle und die Gerätesonde syntaktisch. Der [Linux-Nachbau](../verification/analysis54/gdp54_host.py) mit `python3 verification/analysis54/gdp54_host.py STAGED_ENGINE` verwendet GCC und aktiviert UBSan für die Prüfung und den eingebundenen Graphprüfer.

**Gerät und Modell NOT_RUN.** [gdp54_device.cpp](../verification/analysis54/gdp54_device.cpp) gegen den neuen HIP-Backend-Bau und `ggml-base` linken. Mit beiden Schaltern auf 1 in einem frischen Prozess auf Gerät 0 ausführen. Die Sonde vergleicht den markierten und den unmarkierten Zweig desselben Graphen für 1, 2, 3, 4, 5, 64 und 7.359 Zeilen bitweise. Ein mit NaN vorbelegtes Zwischenergebnis muss im Referenzzweig überschrieben werden und im Versuch unverändert bleiben. Eine reine Rückkehr zum Standardpfad würde diesen Test nicht bestehen. Zusätzlich die Meldung `Q4R_NANO54_GDP launch` für die vier kurzen Längen und einmal für den längeren Bereich kontrollieren. Diese Meldung allein belegt bei Graphaufzeichnung keine Ausführung.

Vor einer Freigabe mit dem echten Nano-Modell Prefill, direkte Fortsetzung, Teilannahme, Verwerfung, Präfixwiederverwendung und Wiederanlauf prüfen. Aus- und Einschalten bei gleicher KV-Präzision, Eingabe und belegtem Kontext vergleichen. Ausgaben und Folgezustand kontrollieren, dann GPU-Zeit und Zeit je ausgegebenem Token messen. Es gibt keinen gemessenen Geschwindigkeitsgewinn für diesen Pfad.

[Integration und Schalter](TEST54.md) · [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50766448048) · [Aktueller Nachweisstand](STATUS.md)
