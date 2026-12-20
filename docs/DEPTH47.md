# Test47 · Kopiertiefe im Einzelbetrieb

`Q4R_DEPTH47=1` erlaubt bei Greedy-MTP von Flash Next und Nano sowie einzelnem Flash-DFlash2 längere exakte Kopien. Die Modellrechnung behält ihre eigene Grenze. Bei den erweiterten Fällen werden nicht exakte Vorschläge auf die Modellgrenze begrenzt. Test43 muss unabhängige Kopien gestatten. Eine einzelne ausdrücklich zugelassene exakte Kopie darf im MTP-Treiber die Modellgrenze überschreiten.

Die tatsächliche Breite hängt von Ausgabeplätzen, Batch, Microbatch, beiden Kontexten, Restbudget und Rücknahmefähigkeit ab. Bei voller Wiederherstellung gilt höchstens drei. Flash und Muse sind auf sieben, Nano auf fünf begrenzt. Eine Null bei wirksamer Laufzeitgrenze, Tabelle, Konfiguration oder Initialisierung sperrt Vorschläge.

Flash Dual behält die Grenze drei mit der Diagnose `dual_catchup_unqualified`. Die [Hostprüfung](DUAL49.md) deckt den Ablauf ab. Der Nachweis, dass beide echten Köpfe nach einer langen Kopie und einer Rücknahme wieder genau denselben Präfix sehen, steht aus. Die acht internen DFlash-Zeilen beschreiben die Modellrechnung.

Der [Indextest](../verification/analysis49/copies.py) bestätigt die Kette bis sieben mit vorgegebener Annahme. Der [Grenztest](../verification/test47/depth47.cpp) prüft fehlenden Platz und Ablehnungen. Für die Modellabnahme sind tatsächlich geprüfte Positionen ab vier, Teiltreffer, Abbruch, Wiederaufnahme und Gleichheit der Greedy-Ausgabe erforderlich. Eine Reservierung oder der Startmarker allein genügt nicht.
