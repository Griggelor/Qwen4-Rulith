# Test73 · Zwei QKV-Zeilen mit kürzerer innerer Schleife

[Generator](hip73.py) · [Test72](../test72/gdp72.md) · [Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648836920) · [Gerätecode](gfx1151.md)

## Ziel und Vergleichsbasis

Die drei GDP72-Kernel benötigen laut Compiler 37, 49 und 62 Vektorregister. Die Einzeilenkontrolle GDP70 liegt bei 28, 35 und 43. Das kann bei den vier Waves einer Gruppe die Auslastung begrenzen. Zu prüfen ist, ob der Compiler mit weniger gleichzeitig vorgehaltenen Daten auskommt. Ein kürzerer Schleifenkörper kann zugleich weniger unabhängige Speicheroperationen anbieten.

Der Kernel entsteht direkt aus der geprüften GDP72-Quelle. Außer dem Symbol ändert sich nur die Vorgabe für die äußere Schleife über die 96 Q8-Blöcke. Der Faktor fällt von zwei auf eins. Die inneren Schleifen über die beiden Nachbarzeilen, 2–4 Tokens und die zwei gepackten Werte je Lane bleiben unverändert. Es bleiben 2.112 Gruppen mit je 128 Threads, getrennte Akkumulatoren, dieselben Skalen und dieselbe Reduktionsreihenfolge. Die 3.072, 9.216 und 4.608 Ausgabewerte der drei Projektionen füllen pro Token denselben Stride von 16.896. Keine neue Quantisierungsart und kein Wechsel des Kopfes.

## Ausführung

Der Test73-Pfad setzt GDP72 voraus. Dazu gehören die bisherigen Geräte-, Form- und Speicherprüfungen. Fast reicht nur das gewählte Produkt ein. Die aktive Version erhält einen eigenen Aufrufzähler je Zeilenzahl. Die Ausgabe zu Zweierpotenzen ist ausgedünnt. Aufnahme ist keine bestätigte Wiedergabe. Die Zeitmarke 16 ist in der gemeinsamen, größenabhängigen Tabelle dem Namen `gdp73` zugeordnet. Die vorhandenen Zuordnungen bleiben bestehen.

Check läuft ohne Graphen. Der Prüfpuffer enthält drei gleich lange Bereiche für GDP73, GDP70 und GDP72. Die drei unabhängigen Referenzprodukte quantisieren ihre Eingabe separat und schreiben über zweidimensionale Kopien in die reguläre Ausgabe. Nach der Synchronisation vergleicht der Host jeden Kandidaten byteweise mit der Referenz. Im Marker `Q4R_CHECK73` stehen `equal`, `gdp72` und `gdp70` für die drei einzelnen Vergleiche. Nur dreimal eins bei `reference=1 disabled=0` zählt als Erfolg. Bei einem Fehler bleibt die Referenz erhalten. Weitere Aufrufe im selben Prozess gehen zu GDP72 zurück. Ist auch GDP72 fehlerhaft, bleibt GDP70. Eine fehlerhafte GDP70-Kontrolle sperrt den gesamten fusionierten Weg. Fast führt keine Vergleichsrechnung oder zusätzliche Synchronisation aus. Eine Sperre aus Check überlebt keinen Neustart.

## Lokal nachgewiesen

- [gdp73_test.py](gdp73_test.py) simuliert mit GCC und UBSan alle 152.064 Werte der drei Formen gegen den separaten GDP70-Zeilenkernel. Die simulierten Skalen und Dot-Produkte bilden die Indizierung und Reduktion nach. Die Probe erkennt eine absichtlich doppelt verwendete Gewichtszeile. Dazu kommen 34 Auswahlkonfigurationen, alle acht Vergleichsergebnisse und am generierten Code neun zusätzliche Fälle für die Graphzulassung. Die unabhängigen drei Geräteprodukte bleiben offen.
- [project_test.py](project_test.py) extrahiert die vollständige erzeugte Hostfunktion aus `mmvq.cu`. Nur Startsyntax und Gerätebibliothek werden durch instrumentierte Aufrufe ersetzt. Jede Ausgabezelle besitzt einen überprüfbaren Positionswert. Eine Fehlerinjektion ändert die letzte Zelle jeder beliebigen Teilmenge der drei Produkte. In 24 getrennten Prozessen wurden 264 Aufrufe einschließlich Aufnahme, Kontrollformen 1/5/6, Überlappung, erneuter Auswahl und anderer Folgeform geprüft. Fast hatte keine Hostkopien oder Synchronisationen. Getrennte Gegenproben auf Wegwerfkopien vor Festschreibung der Binärpins erkannten zwei statt drei Prüfpuffer sowie die falsche Leseposition für GDP72.
- Der lokale Adress- und UB-Sanitizer-Test lief mit `ASAN_OPTIONS=detect_leaks=0`, da LeakSanitizer in der überwachten Laufumgebung beim Beenden abbricht. Es gibt keinen Lecknachweis. Die Gerätesimulation ist synchron und kann keine Streamrennen nachweisen.

Für die Wiederholung im Verzeichnis `verification/test73` den Pfad zur erzeugten Datei `ggml/src/ggml-cuda/mmvq.cu` als erstes Argument beider Skripte übergeben. Ohne Argument prüft nur das erste Skript den Kernel und die Regeln. Das zweite gleicht nach Veröffentlichung zusätzlich die Quellen mit [hip.json](hip.json) ab.

## Abnahme auf gfx1151

Alle drei Formen im Check gegen die drei Referenzen abdecken. Danach Fast mit `Test73-QKV72` auf denselben Aufgaben vergleichen. Immer Auftragsergebnis, tatsächliche Intervalle, Verteilung der Zielgrößen, Präfixtiefen und ganze Antwortzeit prüfen. Dauer bei Graphaufnahme und Wiedergabe gesondert beurteilen. Ein kleinerer Registerbedarf oder eine erfolgreiche Ausführung allein begründet keine Übernahme.
