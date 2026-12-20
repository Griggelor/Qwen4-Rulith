# Test48 · Parallele Übernahme der DFlash-Merkmale

`Q4R_GATHER48=1` verteilt die Kopie der Merkmale aus fünf Schichten bei Muse und Flash DFlash2 ab 128 Zeilen auf bis zu vier Threads. Flash benötigt zusätzlich `Q4R_DFLASH_FEATURE_BATCH=1`. Jeder Thread schreibt einen eigenen Zeilenbereich. Die Daten bleiben bis zum Abschluss der Kopie ausgeliehen. Kann ein Thread nicht starten, übernimmt der aufrufende Thread den verbleibenden Bereich.

Der [Hosttest](../verification/test48/gather.cpp) vergleicht die kopierten Bytes einschließlich versetzter Bereiche, verschiedener Längen und beliebiger Float-Bitmuster. Der Bytevergleich und UBSan sind bestanden. Im ersten uninstrumentierten Vergleich mit 20 Wiederholungen von je 256 Zeilen und Breite 2.560 dauerte die layerweise Referenz 74,88 ms und der Versuch 174,85 ms. Weitere instrumentierte Läufe ergaben ebenfalls höhere Zeiten. Diese Zahlen betreffen ausschließlich die Hostkopie.

**Der Versuch bleibt standardmäßig aus.** Ein Gewinn ist auf dem geprüften Host nicht erkennbar. Für eine Neubewertung wären Messungen mit Produktionsbreiten, Threadkosten, Speicherbandbreite und kompletter Antwortzeit unter Windows erforderlich.
