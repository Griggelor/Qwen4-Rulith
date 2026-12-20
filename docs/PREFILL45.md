# Test45: wiederverwendeter Feature-Puffer

`Q4R_PREFILL45_BUFFER=1` aktiviert experimentell einen wiederverwendeten Host-Puffer im DFlash-Feature-Gather. Ohne exakt diesen Wert bleibt der bisherige Pfad aktiv. Voraussetzung ist der vorhandene zugelassene Batch-Getter für Muse DFlash2 oder den bestehenden `q4r_short_block_eligible`-Pfad; alle anderen Fälle verwenden unverändert `std::vector`. Das Log `Q4R_PREFILL45_BUFFER active=1` belegt die tatsächliche Nutzung, nicht die Geschwindigkeit.

Der alte Vektor initialisiert beim Vergrößern neue `float`-Elemente mit Null. Nach einem kurzen Reststück kann das beim nächsten langen Chunk erneut auftreten. Der neue Puffer behält seine größte Allokation und initialisiert neu reservierten Speicher nicht vorab. Das vorhandene Gather überschreibt sämtliche Elemente: `n_embd_enc` ist die Zahl der Extraktionsschichten mal deren Breite. Reihenfolge, Datenquellen, Positionen, Dekodierung und Synchronisierung bleiben gleich. Die unveränderte Batch-Schnittstelle erhält denselben Zeileninhalt; die Lebensdauer des Puffers reicht wie zuvor über den jeweiligen Aufruf von `llama_process`. Der Puffer kann bis zur Zerstörung des Drafters seinen Hochwasserstand behalten.

## Prüfung und Grenzen

CPU-Mikrotest, aus dem Arbeitsverzeichnis mit dem getesteten Header im Include-Pfad:

```sh
g++ -std=c++17 -O2 -I<engine>/common verification/test45/prefill.cpp -o prefill45-test
./prefill45-test
```

PASS: Bitvergleich des simulierten fünfteiligen Gathers bei 1, 3, 127 und 256 Zeilen, verschiedenen Offsets und wechselnden Größen; darunter beliebige Float-Bitmuster. Der Test kontrolliert zusätzlich die Wiederverwendung des Puffers. Die synthetische CPU-Zeit für zwölf Folgen aus 256 und einer Zeile mit Breite 6656 war in zwei Einzelläufen 216,1 gegenüber 184,3 ms und 181,0 gegenüber 137,2 ms. Diese ungepaarten Einzelmessungen sind keine stabilisierte Geschwindigkeitsangabe und betreffen nur Allokation und Kopie; sie messen keinen echten Engine-Prefill. Die Änderung reduziert nicht die Menge der kopierten Feature-Daten.

NOT_RUN: kompletter Engine-Build, echtes Modell, Ausgaben-/KV-Parität, HIP-Gerät und Studio; insbesondere keine GPU- oder End-to-End-Beschleunigung nachgewiesen. Vor Freigabe mit identischem Modell und identischen Einstellungen A/B auf echten langen und kurzen Prefills ausführen, Logmarker und exakte Ausgabe sowie Cache-Wiederaufnahme prüfen und mindestens drei Wiederholungen mit Median und Streuung berichten. Auch die mögliche Speicherretention beobachten.
