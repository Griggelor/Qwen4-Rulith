# Wie kommen Muse und Nano auf 1.000 bis 2.000 Eingabetoken pro Sekunde?

20. Dezember 2026 · [Test39](TEST39.md) · [Studio](TEST39_STUDIO.md) · [Messbasis](TEST38_RESULTS.md) · [Frühere Analyse der Experten](TEST35_ARCHITECTURE_AUDIT.md)

**Der größte Hebel für einen neuen langen Prompt liegt im Zielmodell.** Bei einem weiteren Chatturn ist das Beibehalten des vorhandenen Kontexts schon heute wesentlich wirksamer als ein schnellerer Entwurf. Die alten Geräteprotokolle lassen beide Fälle getrennt messen. Alle Messwerte auf dieser Seite stammen aus Test38 auf der Radeon 8060S. Es gibt noch keinen Test39-Durchsatz auf dieser Hardware.

## Wo die Wartezeit entsteht

| Beobachtung | Muse INT4 mit DFlash-2 | Nano MXFP4 MoE mit MTP |
| --- | ---: | ---: |
| Prozesse | 3 | 2 |
| Prozessuhr bei der Meldung „listening“ | 8,11–8,23 s | 20,28–20,52 s |
| Hauptgewichte laut Loader | 14,6 GiB | 51,4 GiB |
| Neue Eingabetoken je kalter Anfrage | 11.335–16.124 | 23.288 |
| Gemessene Zeit der kalten Promptverarbeitung | 27,06–39,11 s | 70,14–70,48 s |
| Gesamtzahl neuer Token / gesamte kalte Zeit | 39.004 / 94,229 s | 46.576 / 140,619 s |
| Kalter Prefill | **413,93 tok/s** | **331,22 tok/s** |
| Spätere 2.048er-Schritte aus den Fortschrittsmeldungen | 4,73–5,00 s, 11 Intervalle | 5,93–6,38 s, 18 Intervalle |
| Folgeanfragen mit vorhandenem Präfix | 35 | 6 |
| Neu verarbeitete Token über alle Folgeanfragen | 12.319 | 95 |
| Median der Promptzeit einer Folgeanfrage | **1,090 s** | **0,166 s** |

Die Prozessuhr umfasst Initialisierung und Aufwärmen bis zur ersten Serverbereitschaft. Sie enthält keine spätere Wartezeit des Benutzers. Für die kalte Zeit zählen ausschließlich fertige Anfragen mit `cached=0`. Bei den Folgeanfragen unterscheiden sich Textmengen und Aufgaben stark. Große Cachetreffer machen eine kurze Frage schnell, liefern aber keinen Nachweis für hohen kalten Durchsatz. Die Zeit bis zum ersten **sichtbaren** Text muss der Client zusätzlich messen, besonders bei Reasoning und Streaming. Diese Zeit ist weder die Prozessuhr noch automatisch die Promptzeit.

Bei Muse nennt die erste Fortschrittszeile im ersten Prozess 862,44 tok/s, der Abschluss 418,88. Zähler und Fertigstellung können bei asynchroner Arbeit auseinanderliegen. Für die Zwischenschritte werden nur Differenzen aufeinanderfolgender Meldungen mit genau 2.048 neuen Token verwendet. Die absolute Rate kommt aus der letzten `Q4R_REQUEST`-Zeile der jeweiligen Anfrage. Eine mögliche parallele Last bei Muse bleibt in den Messwerten enthalten. Die Schätzung für Decode aus Test38 darf man nicht auf den Prefill übertragen.

**Konkrete Auswirkung.** Für denselben Nano-Prompt mit 23.288 Token würde die reine Promptverarbeitung bei 1.000 tok/s 23,29 s und bei 2.000 tok/s 11,64 s dauern. Muse mit 11.335 Token würde von 27,06 s auf 11,34 bzw. 5,67 s kommen. Auch dann bleibt beim echten Neustart der Aufwand für die Gewichte bestehen. Beim Chat deshalb das geladene Modell und den Slot behalten, sofern der Speicher reicht. Für einen kalten Vergleich muss nur der Promptcache leer sein. Einen Prozessneustart immer getrennt ausweisen.

## Notwendige Größenordnung

| Ziel | Muse Faktor | Muse nötige Zeitersparnis | Nano Faktor | Nano nötige Zeitersparnis |
| --- | ---: | ---: | ---: | ---: |
| 1.000 neue tok/s | 2,42× | 58,61 % | 3,02× | 66,88 % |
| 2.000 neue tok/s | 4,83× | 79,30 % | 6,04× | 83,44 % |

Für eine Komponente mit Anteil `p` und Beschleunigung `s` ist der Gesamteffekt im seriellen Modell `1 / (1 − p + p/s)`. Ein einzelner doppelt so schneller Kernel kann daher selbst mit 100 % Zeitanteil keines der beiden unteren Ziele erreichen. Für 1.000 tok/s müsste ein vierfach verbesserter Abschnitt bei Muse mindestens 78,14 % und bei Nano mindestens 89,17 % der bisherigen Gesamtzeit ausmachen. Diese Schwellen verhindern, dass lokale Prozentwerte als Prognose für das ganze Modell missverstanden werden.

## Muse · dichte Projektionen zuerst

Der [Muse-Graph](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/muse-glimmer.cpp) enthält 52 Schichten, Residualbreite 6.656, FFN-Breite 19.968, 32 Query-Köpfe und zwei KV-Köpfe mit je 128 Elementen. Eine aufgezeichnete 2.048er-Zielcharge enthält 417 Matrixoperationen und 52 Flash-Attention-Knoten, für diese Klassen vollständig auf der GPU. Die Zählung sagt noch nichts über Laufzeitanteile.

- Die drei FFN-Matrizen ergeben im vollen Graphen rechnerisch `52 × 3 × 6656 × 19968 = 20,733 Milliarden` Gewichte pro Position. Q, K, V, Ausgabe und Attention-Gate fügen rund 4,430 Milliarden hinzu. Das FFN stellt damit etwa **82,4 % dieser linearen Matrixarbeit**. Attention zwischen Positionen, Normalisierung, Logits, Entpacken, Wartezeiten und Assistent fehlen in dieser Schätzung. Die letzte Schicht kann bei ausgewählten Ausgaben weniger Zeilen verarbeiten.
- Bei zwei Operationen je Multiplikation mit Addition sind das rund 50,33 Milliarden äquivalente Operationen je Position. 1.000 bzw. 2.000 tok/s verlangen in diesem Modell rund 50,3 bzw. 100,7 Billionen dieser Operationen pro Sekunde allein für die genannten Projektionen. Das ist eine Größenordnung für die Arbeit im Modell, keine spezifizierte oder gemessene Chiprate.
- Im ersten 11.335er-Lauf erscheinen beim ersten Entwurf `fetch_us=25880415`, `gather_us=67645` und `inject_us=415837`. Der Abruf synchronisiert mit der noch laufenden Zielrechnung. Die 25,88 s sind somit keine isolierte Kopierzeit. Ein vollständiger Wegfall des gemessenen CPU-Zusammenstellens allein entspräche hier etwa 0,25 % der 27,06 s. Die Host-Zeit beim Einfügen begrenzt die asynchrone GPU-Arbeit nicht.
- Die neue Option `Q4R_MUSE_STORE39=1` beendet bei reinen Cache-Blöcken die letzte Schicht nach normalisierter, gegebenenfalls rotierter K/V-Ablage. Ohne Ausgabereihen entfällt auch der Ausgabeselektor. Sie erfasst nur einen Teil einer von 52 Schichten. Sie dient als begrenzter Test, während die volle FFN-Arbeit der übrigen Schichten weiter anfällt.

**Nächster Versuch G5.** Der [vorbereitete HIP-Vergleich](../verification/analysis39/dense39.py) lässt die normale MMQ-Auswahl zuerst laufen. Vor der Berechnung des Auffüllspeichers kann er für die zwei FFN-Matrixformen die bereits vorgesehenen Kachelbreiten 64, 96 und 128 prüfen. 96 nutzt in der [RDNA-3.5-Tabelle](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-config-rdna3-5.cuh) auch eine andere Anzahl Threads und eine andere Höhe. Ein breiterer Block gewinnt dadurch nicht automatisch. Das Experiment greift erst innerhalb des regulär gewählten MMQ-Pfades für Q4_K mit 512, 1.024 oder 2.048 Zeilen. Bei ungeeigneter Konfiguration oder fehlendem Shared Memory bleibt die ursprüngliche Auswahl erhalten. Erst die obere Projektion mit Gate isolieren, dann die untere. Falls die Zeit dort dominiert und die vorhandenen Kacheln kaum differieren, folgt eine eigene kombinierte Gate/Up-Ausführung mit einmaliger Aktivierungsquantisierung. Vorher mit der HIP-Zeitleiste prüfen, welche Ketten bereits zusammengefasst sind.

## Nano · zwei unterschiedliche Rechenpfade

Eine gemessene 2.048er-Zielcharge enthält 658 gewöhnliche Matrixoperationen, 56 über IDs ausgewählte Expertenprodukte, 32 Gated-Delta-Net-Operationen und acht Flash-Attention-Knoten. Die 56 Expertenprodukte tragen laut `Q4R_SHAPE36` MXFP4. Der Loader nennt insgesamt 414 Q8_0- und 58 MXFP4-Tensoren. Anzahl, Rechenarbeit und Zeitanteil sind drei verschiedene Größen.

1. **Dichte Matrizen im Test39-Paket.** Bei passendem lokalem Nano, einem Slot und GPU-Offload fordert `Q4R_NANO_MMB39=gfx1151` den vorhandenen [MMB-Pfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmb.cu) an. Ein bereits gesetztes `LLAMA_MMB` hat Vorrang. Relevant sind insbesondere zweidimensionale Q8_0-Gewichte, F32-Aktivierungen und F32-Ausgabe, zusammenhängende Tensoren, K durch 64 teilbar und regulär mindestens 512 Zeilen. MMB kann die Zwischenarithmetik verändern. Vor einer Empfehlung sind numerischer Vergleich, Qualität, Speicherbedarf und Zeit erforderlich. Der Startmarker belegt lediglich die Einstellung. Er belegt weder eine konkrete Kernelausführung noch eine Beschleunigung der MXFP4-Experten.
2. **Geroutete Experten im separaten Versuch N5.** Der [Nano-Graph](https://github.com/Griggelor/Qwen4-Rulith/blob/98f553ca59947b8c5631ac310d7b9402d9d1a833/research/test33/nemochonk.cpp) benutzt 512 Experten, zehn je Token, mit Projektionen von 768 auf 4.096 Dimensionen und zurück. Bei 2.048 Token entfallen im Mittel nur 40 Zeilen auf einen Experten. Viele Arbeitspakete im rechteckigen Raster können sofort zurückkehren. Die vorhandenen kompakten Formen passen nicht zu diesen beiden MXFP4-Projektionen. Das [N5-Experiment](../verification/analysis39/compact39.py) erweitert dasselbe Auswahlkriterium für Planung und Ausführung. Die bestehende Zuordnung der Experten, ihre Reihenfolge, Datenlayouts und Mathematik bleiben erhalten. Nur eine Richtung je Prozess, nur 512, 1.024 oder 2.048 Token und nur mit zehn Zuordnungen je Token. Varianten mit erzwungener Breite oder abweichendem Deskriptor-Scan bleiben ausgeschlossen.
3. **Weitere Entscheidung nach Messung.** Wenn `GATED_DELTA_NET` oder Attention dominieren, die entsprechenden Operationen isolieren. Bei hoher Zeit zwischen GPU-Gruppen zuerst Host-Synchronisation, Zustandsübergabe und Abhängigkeiten prüfen. Keine Zeitschätzung allein aus den 56 Knoten oder der Zahl früher Abbrüche ableiten.

## Was bereits geprüft wurde

G5 und N5 sind **separate Quellversuche außerhalb der ausgelieferten DLL**. Sie sind nicht per Schalter im Test39-ZIP verfügbar. Die [HIP-Planung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cu) und die Konfiguration wurden auf die gesperrte Revision geprüft, die veränderte Headerdatei auf den SHA-256-Wert des Test38- und Test39-Quellmanifests. Die Generatoren geben ausschließlich einen Diff aus. Sie verändern keine Installation.

| Prüfung | Stand |
| --- | --- |
| G5 auf dem Host | PASS für zwei Richtungen, drei Zeilenzahlen, positive und negative Bedingungen sowie ungültige Schalter. 540 simulierte Auswahlfälle mit Prüfungen der Kachel und Threadzahl. |
| N5 auf dem Host | PASS für Richtungswahl, Ausschlüsse, gemeinsam verwendetes Auswahlkriterium, ursprüngliche IQ-Form und [204 Verteilungen](../verification/analysis39/compact39.cpp) mit gleichmäßigen, konzentrierten und variierten Expertenzuordnungen. Jede zugeordnete Zeile wird im simulierten Lauf genau einmal erreicht. |
| Beide Diffs auf den gesperrten Quellständen | PASS für Anwendbarkeit und Leerzeichenprüfung. |
| HIP-Kompilierung dieser zwei abgetrennten Experimente, GPU-Synchronisation, echte Kernelwahl, numerische Gleichheit, Zeit und Speicher | NOT_RUN. Keine Freigabe zur Übernahme in die portable DLL. |

Für Entwickler nach dem regulären Staging in einem separaten Arbeitsverzeichnis. Die isolierten Hostprogramme benötigen C++17.

```bash
python verification/analysis39/dense39.py work/rulith/src/llama.cpp/ggml/src/ggml-cuda g++ > G5.patch
python verification/analysis39/compact39.py work/rulith/src/llama.cpp/ggml/src/ggml-cuda g++ > N5.patch
```

Für den nächsten nativen HIP-Bau pro Versuch einen eigenen Kandidaten mit denselben Bibliotheken erstellen. Erst auf identischen Eingabetensoren inklusive Randfällen Referenz und Kandidat ausführen. Für N5 Reihenfolge, Zielzeilen und Ergebnisse bitgenau vergleichen. Für G5 ebenfalls zuerst bitgenau prüfen und jede Abweichung vor einer weiteren Verwendung analysieren. Gesamtzeit inklusive Sortierung, Auffüllen und Zusatzkerneln messen. Der portable Vergleich folgt erst nach Speicherprüfung und bestandenem Ergebnisvergleich.

## Messung am Gerät

1. **Normaler Vergleich.** Test38 gegen Test39, G0 gegen G2 und N0 gegen N3. Jeweils dieselbe Eingabe mit zum Beispiel 2.048, 8.192 und 16.384 tatsächlich neuen Token. Erst drei abwechselnde Paare ohne zweite Inferenz, dann dieselbe Reihe unter kontrollierter zweiter Last. Ziel-Batch und physischer Batch zuerst 2.048, dann je Paar genau eine Änderung. Für lange Texte den gleichen Speicher- und Kontextbereich beibehalten.
2. **Zeitanteile separat.** Ein kurzer, separater Prozess mit `Q4R_GPU_TRACE39=1`, einem langen Prompt und nur wenigen Ausgabetoken. Große Mengen Diagnoseausgabe sind möglich. Die HIP-Zeitstempel und Synchronisation verändern die Laufzeit. `GPU_TIMELINE` gruppiert nach Zeilen des ersten Graphknotens und Anzahl der Ausführungen. Die Klasse einer Fusion folgt dem ersten Knoten. Einträge mit gleicher Zeilenzahl können unterschiedliche Teilgraphen betreffen. Nur vollständige Tabellen mit passender Summe und bestätigter Zuordnung auswerten. Bei fehlender Timeline separat `Q4R_PHASE38=1` für synchronisierte Hostabschnitte nutzen.
3. **Einen Versuch je Prozess.** G0 mit und ohne Cache-Abkürzung, N0 mit und ohne MMB. Anschließend den jeweils erfolgreichen Fall mit Assistent wiederholen. Keine zusätzlichen Traces im Geschwindigkeitslauf. Vergleich von Ausgabe, Zeit bis zur ersten sichtbaren Ausgabe, kompletter Antwort und Speichermaximum. Bei geänderten Greedy-Token die Abweichung untersuchen und nicht als gleichwertig freigeben.
4. **Rückmeldung.** [Auswerter](../verification/analysis39/evidence39.py) mit einer Prozessdatei pro Aufruf verwenden. Er gibt numerische Felder und feste Kategorien aus. `exclude_timing39` markiert unvollständige oder diagnostische Läufe. Gleichzeitige Modelllast muss extern gekennzeichnet werden. Die Software hat keine zuverlässige zweite Prozessuhr.

Das [Messprotokoll](BENCHMARK_PROTOCOL.md) bleibt maßgeblich. Eine hohe Rate aus wiederverwendeten Token, ein einzelnes Fortschrittsfenster oder eine schnellere Antwort durch eine kürzere Ausgabe erfüllt das Prefill-Ziel nicht.
