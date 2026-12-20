# Welche Architekturänderungen lohnen sich für Muse und Nano?

20. Dezember 2026 · [Messdaten aus 30 Anfragen](TEST40_RESULTS.md) · [Test41 für Flash Next](TEST41.md) · [Rechenmodelle und Tests](../verification/analysis41/)

## Entscheidung

| Priorität | Was die Daten nahelegen | Erster entscheidender Versuch |
| --- | --- | --- |
| 1 · Muse, Prefill | Drei dichte FFN-Produkte beanspruchen rund 79 % der hier gezählten Rechenoperationen. Der aktuelle Paarpfad spart eine Quantisierung. | Zielmodell ohne Draft gegen DFlash-2, dann GPU-Zeit für Gate, Up, Down und Datenkonvertierung. Kachelung und Gewichtslayout bei gleicher Arithmetik prüfen. |
| 1 · Muse, Ausgabe | Im kurzen Vergleich mit Flash erklärt die Ausgaberate mehr Zeit als der gesamte Prefill-Abstand. Bei Muse kostet eine vollständige Runde im Schnitt 98,01 ms. | Kosten und Ertrag der vierten Position getrennt für DFlash-2 und sichere Kopien messen. Zielprüfung für 2–5 Zeilen auf gemeinsame Gewichtsnutzung untersuchen. |
| 2 · Nano, Prefill | Weniger rechnerische Arbeit pro Token als Muse, aber längere Zeit pro Token. Viele kleine Expertenprodukte und die drei Zustandsupdates je Token machen die Ausführung komplex. | Zeitprofil pro Operation. Danach Projektionen und GDP zusammenfassen, W1 und W2 in Expertenreihenfolge verbinden und 48/64 Zeilen separat planen. |
| 2 · Nano, Ausgabe | Bei den tatsächlich gewählten Breiten fällt die beobachtete MTP-Rate mit der Breite. Exakte Kopien bleiben auch bei drei Token ergiebig. | Kurzes MTP 1/2 gegen Auto, exakte längere Fortsetzungen als gesonderter Pfad. |
| Flash Next | Exakte Suche bereits produktiv im Versuch. Der Zusatznutzen weiterer Quellen ist offen. | Test41 gegen denselben Build mit `Q4R_FLASH_CHAT41=0`. Text und Bildverläufe getrennt prüfen. |

Test41 ändert die Vorschlagsquellen von Flash Next. Die folgenden Architekturversuche für Muse und Nano sind Forschungsarbeit. Die CPU-Prototypen betreffen die Planung und mathematische Teilprobleme. Die portablen Binärdateien enthalten keine neue Quantisierung.

## 1. Was die gemessenen Zeitfenster wirklich zeigen

### Ausgabe

In der jeweils ersten Antwort wurden ausschließlich vollständige Serverfenster mit mindestens 25 Durchläufen, zwei bis vier Zeilen pro Durchlauf im Mittel, positiver Entwurfszeit und höchstens 100 ms Lücke betrachtet. Start, gemischte Fenster und unvollständige Enden bleiben draußen. Die Anteile sind über die gemessene Zeit gewichtet. Kleine Restanteile entfallen auf Verwaltung und Lücken.

| Modell | Durchläufe | Fenster s / gesamte erste Decode-Zeit s | Zielaufruf | Entwurf | Nachführen | Sampling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse, beide Läufe | 1.185 | 116,04 / 120,92 | 81,85 % | 12,27 % | 1,14 % | 2,81 % |
| Nano, beide Läufe | 1.500 | 78,77 / 83,76 | 81,89 % | 12,42 % | 1,43 % | 3,05 % |
| Flash kurz | 508 | 27,28 / 30,67 | 82,21 % | 10,61 % | 2,27 % | 3,84 % |

Die langen Flash-Eingaben mit nur 83 Ausgabetoken im ersten Durchlauf liefern kein passendes reines Ausgabefenster. `Q4R_SERVER_WINDOW` misst die verstrichene Zeit im Server. Darin können Wartezeiten auf zuvor gestartete Gerätearbeit stecken. Die 82 % begründen, warum wir die Zielprüfung untersuchen. Eine echte Aufteilung nach GPU-Kernel erfordert eine Zeitleiste auf dem Gerät.

Bei unverändertem Token-Ertrag und identischer übriger Arbeit entspräche ein vollständig kostenloser Entwurf hier nur etwa Faktor 1,14 für Muse und Nano. Dagegen hilft jedes zusätzliche **tatsächlich akzeptierte** Token, wenn die längere Prüfung hinreichend wenig Mehrzeit braucht. Eine schnellere Entwurfsrechnung und bessere Entwürfe haben deshalb sehr unterschiedliche Wirkungen.

### Prefill

In acht reinen 2.048er-Fenstern von Muse stecken 39,974 s für 16.384 Zeilen, davon 98,45 % im Feld `catchup_us`. Die beiden gemischten Restblöcke von 614 Token sind ausgeschlossen. Bei Nano ergeben sechs volle und zwei 1.215er-Blöcke 44,251 s und 80,84 % im selben Feld. Diese Fenster und der Anfragetimer haben geringfügig unterschiedliche Grenzen.

Der Weg im gestagten Quelltext erklärt das Ergebnis.

1. `tools/server/server-context.cpp` reiht die Zielrechnung ein. `common/speculative.cpp` liest in der Nachführung die Zwischenstände für das Hilfsmodell.
2. `llama_get_embeddings_layer_inp_batch` für Muse und `llama_get_embeddings_nextn` für Nano rufen in `src/llama-context.cpp` zuerst `ctx->synchronize()` auf. Erst dort kann bereits eingereihte Zielarbeit sichtbar werden. Für Muse umfasst `fetch_us` diese Wartezeit. Auch `select_us` beim Lesen des DFlash-Gitters synchronisiert den Entwurfskontext.
3. Im ersten Muse-Zähler stehen 20,420 bzw. 21,286 s für das Abholen, lediglich 0,059 bzw. 0,053 s für das Zusammenstellen der fünf Zustandsreihen und 0,308 bzw. 0,319 s für die Einspeisung. Die letzten beiden Felder zusammen erklären im beobachteten Bereich unter 2 % des Prefills. Die Annahme, man spare durch Entfernen der Kopie über 20 Sekunden, ist damit unhaltbar.
4. Bei Nano wartet `get_h` in den vollen Blöcken etwa 5,83–6,03 s. Im letzten Teilblock ist der Wert nahezu null, während der Zielaufruf selbst etwa vier Sekunden beansprucht. Die Position der Synchronisation verändert die Zuordnung.

**Messaufbau für den nächsten Build.** Zuerst ein eigener Diagnoselauf ohne Graph-Wiedergabe, mit wiederverwendeten HIP-Ereignissen im tatsächlich ausführenden Stream. Pro Block die Gruppengrenzen vor und nach Zielprojektionen, Attention bzw. GDP, Routing, W1, W2, Ausgabekopf, Draft und Nachführung markieren. Erst am vorhandenen Abschluss auslesen. Keine Synchronisation nach jeder Schicht. Parallel laufende Streams anhand der Abhängigkeiten auswerten, überlappende Dauern nicht addieren. Danach echte Graph-Wiedergabe mit groben äußeren Marken und ein Zeitlauf ganz ohne Instrumentierung. Je Gruppe Form, Datentyp, Launchzahl, Ersatzausführung, übertragene Bytes soweit messbar, Register, LDS, Auslastung und Takt dokumentieren.

## 2. Muse Glimmer 1.5

### Warum 1.000 und 2.000 Token/s unterschiedliche Ziele sind

Der erste Prompt hat 8.806 Token. Aus beiden Durchgängen ergeben sich 404,05 Token/s. Die mittlere Prefillzeit müsste von 21,79 s auf 8,81 bzw. 4,40 s fallen. Das verlangt 59,6 % bzw. 79,8 % weniger Gesamtzeit. Selbst wenn ein einzelner Pfad 80 % der echten Zeit ausmacht, braucht dieser für 1.000 Token/s etwa Faktor 3,92. Bei 2.000 Token/s bliebe mit unverändertem Rest praktisch keine Zeit für diesen Pfad.

Der [Formrechner](../verification/analysis41/budget41.py) zählt eine Multiplikation mit Addition als zwei Operationen. Die Modellrechnung verwendet 52 Schichten, Residualbreite 6.656, FFN 19.968, 32 Query-Köpfe, zwei KV-Köpfe und 128 Dimensionen. Sie setzt 39 lokale Schichten mit Fenster 2.048 und 13 globale Schichten an.

| Teil des Zielmodells | Rechnung je Token bei 8.806 | Gigaoperationen |
| --- | --- | ---: |
| Gate, Up, Down | 2 × 52 × 3 × 6.656 × 19.968 | 41,47 |
| Q, K, V, Gate und Ausgabe der Attention | 2 × 52 × 6.656 × (3 × 4.096 + 512) | 8,86 |
| Kausale Scores und gewichtete Werte | Summe der zulässigen Paare je Schicht, geteilt durch Promptlänge, mal 4 × 32 × 128 | 2,09 |
| Summe | Ohne Normierungen, Softmax, Konvertierung, Ausgabekopf und Draft | **52,42** |

Die letzte Schicht kann durch Zeilenauswahl weniger Arbeit haben. Die Zahlen sind ein Formmodell, kein Hardwarezähler. Der erste Lauf meldet rund 14.226 MiB Zielgewichte und 1.784 MiB Draftgewichte auf dem Gerät. Reservierte Puffer sagen nichts über die tatsächlichen Speichertransfers.

**Bedingte Machbarkeitsrechnung.** [AMD für den PRO 395](https://www.amd.com/de/products/processors/laptop/ryzen-pro/ai-max-pro-300-series/amd-ryzen-ai-max-plus-pro-395.html) und [AMD für die 8060S auf Halo](https://www.amd.com/de/products/processors/desktops/ryzen/ryzen-ai-halo/ryzen-ai-max-plus-395.html) liefern die Eckdaten. Als optimistisches Rechenbeispiel dienen 40 CUs × 2,9 GHz × 512 Operationen je Takt. Der letzte Faktor ist eine Übertragung aus der [RDNA-3-Beschreibung von GPUOpen](https://gpuopen.com/learn/wmma_on_rdna3/) auf RDNA 3.5. Er ist auf unserem Gerät für diese Kernel ungeprüft. 59,392 TOPS im ersten Fall und das Doppelte bei idealen IU4-Produkten im zweiten Fall werden gleichmäßig ausgelastet angenommen. Diese Näherung ignoriert bereits jede Konkurrenz um Bandbreite, thermische Grenzen, Umwandlungen und andere Arbeit.

| Neue Token | Gezählte GOP/Token | Ideal mit 59,392 TOPS | Nur FFN ideal doppelt schnell | Alle linearen Produkte ideal doppelt schnell |
| --- | ---: | ---: | ---: | ---: |
| 8.806 | 52,42 | 1.133 Token/s | 1.874 Token/s | 2.179 Token/s |
| 32.768 | 55,09 | 1.078 Token/s | 1.729 Token/s | 1.985 Token/s |
| 131.072 | 65,58 | 906 Token/s | 1.324 Token/s | 1.469 Token/s |

Für 1.000 Token/s bei 8.806 müssten allein die gezählten Produkte und Attention rund 52,4 TOPS erreichen, 88 % des ersten Idealfalls. Bei 2.000 wären es rund 104,8 TOPS. Ein serienmäßiger Sprung auf 2.000 mit unveränderter W4A8-Arithmetik ist auf dieser Basis kein belastbares Planungsziel. Bei längerem Kontext steigt die Arbeit der globalen Attention. Messungen mit gespartem Präfix gehören in eine andere Kategorie.

### Was im Vier-Bit-Pfad passiert

Das vorliegende Q4_K ist ein Speicherformat. Die [Laderoutine](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-load-tiles.cuh#L731-L805) expandiert Vier-Bit-Werte für die Berechnung, legt Skalen und Minimumkorrekturen ab. Für 32 Werte verknüpft das [Skalarprodukt](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-vec-dot.cuh#L313-L367) die ganzzahlige Summe mit der Skala von Q8_1 und der gespeicherten Teilsumme für die Minimumkorrektur. Der [AMD-Matrixpfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mma.cuh#L1474-L1481) benutzt die 8-Bit-Operation. Der tatsächliche Maschinenbefehl und die Auslastung des ausgelieferten Kernels sind separat nachzuweisen.

Die [CPU-Referenz](../verification/analysis41/compression41.py) zerlegt jede vorzeichenbehaftete 8-Bit-Aktivierung exakt als `x = 16 × floor(x / 16) + (x & 15)`. Alle 4.096 Einzelprodukte und 4.096 zufällige 32er-Summen stimmten ganzzahlig überein. Das Ergebnis muss vor der Skalierung wieder zusammengesetzt werden. Die DS4-Korrektur braucht weiterhin die ursprüngliche Teilsumme. Der Ansatz braucht zwei Vier-Bit-Produkte. Bei doppelt so hohem nominellen Durchsatz ist der Rechenvorteil damit bereits aufgebraucht. Der Test beweist keine Gleitkomma- oder HIP-Parität.

### Umsetzung in sinnvoller Reihenfolge

1. **Bestehende Pfade trennen.** [Gate/Up](TEST40_MUSE.md) quantisiert einmal und startet zwei vorhandene MMQ-Kernel. Beide Matrizen bleiben vollständig. [Down](TEST40_DOWN.md) spart in der Formrechnung für 2.048 Token rund 15,84 GiB logisches Schreiben und Lesen. Bei 256 GB/s entsprechen diese Bytes rund 66 ms gegenüber etwa fünf Sekunden pro Block. Reale Daten können im Cache liegen oder mehrfach gelesen werden. Down ist ein kontrollierter Versuch mit überschaubarem Potenzial.
2. **Gewichte für die tatsächlich genutzte Wellen- und Kachelanordnung vorbereiten.** In `mmq.cu` und den Ladefunktionen eine separate, auf gfx1151 und die zwei FFN-Formen begrenzte Variante. Gewichtsblöcke und Skalen verlustfrei so anordnen, dass zusammen lesende Lanes fortlaufende Adressen bekommen. Zuerst auf wenige Schichten begrenzen. Speicherzuwachs und einmaligen Umbau separat messen. Kein dauerhafter zweiter Modellsatz im gemeinsamen Speicher, keine Änderung des GGUF- oder Direktlesepfads. Split-K und die Reihenfolge der Skalierung bleiben in der ersten Variante gleich.
3. **Gate und Up bis zur Ausgabe der Zwischenaktivierung koppeln.** Eine Kachel hält beide Akkumulatoren, schließt die Reduktionen ab, verwendet dieselbe F32-SiLU, Multiplikation und Q8_1-Gruppierung wie das Original. Danach den vorhandenen Down-Kernel aufrufen. Das könnte im günstigsten Fall die beiden Gate-/Up-Zwischenwerte und den SwiGLU-Puffer sparen. Bei mehr Registern, Auslagerungen oder reduzierter Belegung kann der Vorteil verschwinden. Vor dem Versuch Split-K, andere Verbraucher, Ansichten und überlappende Speicherbereiche ausschließen. Getrennt messen, ob die GPU Rechenzeit oder Speicherzeit verliert.
4. **Eine echte W4A4-Variante als eigene Qualitätsstufe.** Aktivierungsgruppen kalibrieren, Ausreißer und empfindliche Schichten auf W4A8 zurückführen, zunächst nur FFN. Den Aufwand für Klassifikation, zusätzliche Starts und Reste einbeziehen. Gegen unveränderte Gewichte Logits, KL-Divergenz, Perplexität, Rechnen, Code, strukturierte Ausgaben, lange Rückfragen und exakt kopierte Bezeichner prüfen. Erst ein eigener freigegebener Modus darf bewusst abweichende Ergebnisse liefern. Test41 ist unverändert W4A8 im beschriebenen Pfad.
5. **Ausgabe separat optimieren.** Ein logischer kompletter Lesedurchlauf der Projektionen plus Ausgabekopf im Q4_K-Modell ergibt rund 14,91 GB, bei idealisierten 256 GB/s etwa 58 ms. Das ist eine Größenordnung unter der Annahme eines einmaligen Durchlaufs, kein gemessener DRAM-Wert. Bei 98,01 ms Gesamtrunde ist die erste Frage, ob Zielgewichte bei zwei bis fünf Prüfzeilen mehrfach gelesen werden. In `mmvq.cu` und dem MMQ-Umschaltpunkt nachweisen, welche Form wirklich gewählt wird. Für mehrere Zeilen dieselbe Gewichtskachel laden, getrennte Akkumulatoren verwenden und gegen Einzelzeilen vergleichen. Eine zusätzliche Zeile darf keinen unbemerkten Sprung auf eine deutlich langsamere Form auslösen.

[Weiter zu Nano, längeren Vorschlägen und Messplan](TEST41_VERFAHREN.md)
