# Test45 · Wiederverwendeter Feature-Puffer

`Q4R_PREFILL45_BUFFER=1` aktiviert experimentell einen wiederverwendeten Host-Puffer im DFlash-Feature-Gather. Ohne exakt diesen Wert bleibt der bisherige Pfad aktiv. Voraussetzung ist der vorhandene zugelassene Batch-Getter für Muse DFlash2 oder für Flash Next mit `Q4R_DFLASH_FEATURE_BATCH=1` oder der bestehende `q4r_short_block_eligible`-Pfad. Alle anderen Fälle verwenden unverändert `std::vector`. Das Log `Q4R_PREFILL45_BUFFER active=1` belegt die tatsächliche Nutzung. Die Geschwindigkeit ist gesondert zu messen.

Der alte Vektor initialisiert beim Vergrößern neue `float`-Elemente mit Null. Nach einem kurzen Reststück kann das beim nächsten langen Chunk erneut auftreten. Der neue Puffer behält seine größte Allokation und initialisiert neu reservierten Speicher nicht vorab. Das vorhandene Gather überschreibt sämtliche Elemente, denn `n_embd_enc` ist die Zahl der Extraktionsschichten mal deren Breite. Reihenfolge, Datenquellen, Positionen, Dekodierung und Synchronisierung bleiben gleich. Die unveränderte Batch-Schnittstelle erhält denselben Zeileninhalt. Die Lebensdauer des Puffers reicht wie zuvor über den jeweiligen Aufruf von `llama_process`. Der Puffer kann bis zur Zerstörung des Drafters seinen Hochwasserstand behalten.

## Prüfung und Grenzen

Der [CPU-Mikrotest](../verification/test45/prefill.cpp) vergleicht die fünf Teilvektoren bei 1, 3, 127 und 256 Zeilen, wechselnden Offsets und beliebigen Float-Bitmustern. Bytegleichheit und Wiederverwendung des Puffers sind geprüft. Die Zeitwerte des isolierten Kopiertests erlauben keine Aussage über den Prefill des gesamten Modells. Die Menge der kopierten Daten bleibt gleich.

Für den Gerätevergleich kurze und lange Prefills mit denselben Gewichten, Parametern und Eingaben wiederholen. Logmarker, Ausgabe, Cache-Fortsetzung und Spitzenspeicher vergleichen. Den aktuellen Stand der Engine-Prüfungen enthält [Test45](TEST45.md).
