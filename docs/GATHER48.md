# Gather48: experimenteller DFlash2-Hostversuch

Der private Quellversuch in `prefill47/common` ergänzt für Muse und Flash DFlash2 `Q4R_GATHER48=1`. Die Option ist standardmäßig aus. Sie gilt nur für den bereits zugelassenen Fünf-Layer-Batch mit mindestens 128 Zeilen und passender Breite. Flash benötigt zusätzlich die bestehende Freigabe `Q4R_DFLASH_FEATURE_BATCH=1`. Sonst bleibt der bisherige Pfad erhalten. Der Versuch ändert weder Feature-Reihenfolge noch Token-Positionen oder Modellberechnung. Maximal vier Threads kopieren getrennte Zeilenbereiche; vor Rückkehr werden alle Threads beendet. Bei einem Fehler beim Start eines Threads kopiert der aufrufende Thread die übrigen Bereiche. Quellzeiger bleiben während des Gather-Schritts ausgeliehen.

Die Messung betrifft ausschließlich Host-Kopien. Der Test `verification/test48/gather.cpp` vergleicht die tatsächliche Funktion byteweise mit dem bisherigen layerweisen Gather, einschließlich Offsets, kurzer und langer Chunks sowie willkürlicher Float-Bitmuster. Er lässt sich aus dem Arbeitsverzeichnis des Versuchs mit `g++ -std=c++11 -O2 -pthread -I prefill47/common repo/verification/test48/gather.cpp -o gather48-test && ./gather48-test` ausführen.

- **PASS:** Host-Bytevergleich und UBSan auf dem verfügbaren Linux-Host.
- **Messung:** 20 Wiederholungen mit je 256 Zeilen, fünf Quellen und Breite 2560: bisher layerweise 74,88 ms, Gather48 174,85 ms. UBSan-Lauf: 158,41 ms gegenüber 204,01 ms. Ein einzelner synthetischer Lauf ist keine Gerätemessung; die Thread-Erzeugung und Speicherbandbreite können den Unterschied beeinflussen.
- **NOT_RUN:** Windows-Build, Windows-Hostmessung, vollständige Engine-Integration, echte Muse- und Flash-Modelle, GPU, Studio und End-to-End-Parität.
- **Entscheidung:** Keine Promotion oder automatische Aktivierung. Die gemessene Hostkonfiguration zeigt keine Beschleunigung. Weitere Messungen müssten tatsächliche Produktionsbreiten, Threadkosten und Gesamtlaufzeit getrennt ausweisen.
