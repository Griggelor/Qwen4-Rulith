# Test68 · Prefill auf gfx1151

[Einbau](hip68.py) · [HIP-Code](hip68.cuh) · [CPU-Prüfung](test_hip68.py) · [Bedingungen aus Test67](../test67/GPU_EXPERTS67.md)

Nur die vorbereitete Datei `ggml/src/ggml-cuda/mmq.cu` ändert sich gegenüber den vier [Test67-Quellständen](../test67/hip.json). Der Einbau prüft ihren SHA-256-Wert. Bei aktiven Test67-Versuchen schaltet `Q4R_HIP68=1` die neuen Varianten zu. Mit `Q4R_HIP68=0` bleiben die alten P1/P2-Varianten und ihre Schalter erhalten. `Q4R_TEST68=0` sperrt beide Änderungen. `Q4R_TEST67=0` sperrt bereits die Vorgängerpfade. Für jeden Wechsel einen neuen Prozess starten.

## P1 · Vier benachbarte Gruppen für einen Gewichtsblock

Das bisherige Raster hat 132 Gewichtsblöcke und je nach Prompt 4, 8 oder 16 Tokenblöcke. Der neue Aufruf startet 528 Gruppen entlang X und 1, 2 oder 4 entlang Y. Je vier aufeinanderfolgende X-Indizes bearbeiten denselben Gewichtsblock für vier verschiedene Tokenblöcke. Der logische Gewichtsindex ist `x >> 2`, der Tokenindex ist `4*y + (x & 3)`. Die getrennten Q-, K- und V-Matrizen sowie die Reihenfolge der Teilprodukte im Block bleiben unverändert.

Der Versuch zielt auf Gewichtswiederverwendung im Cache. Ein Gewichtsblock umfasst 128 × 3.072 Q8_0-Werte, also 408 KiB. Der neue Zugriff erhöht zugleich den Bedarf an verschiedenen Aktivierungsblöcken für benachbarte Gruppen. Die Hardware bestimmt die tatsächliche Ausführungsreihenfolge und Cache-Nutzung. Ein Gewinn muss gemessen werden.

## P2 · Zwei kompakte Listen für W1 und W2

Pro Experte berechnet eine Lane die Anzahl der 64er-Blöcke und einen Indikator für einen Rest von 1 bis 32 Zeilen. Zwei Präfixsummen teilen sich ein 32-Bit-Wort. Die untere Hälfte zählt höchstens 831 Blöcke, die obere höchstens 512 kurze Reste. Die Summen können sich bei erlaubten Eingaben weder durch Übertrag noch durch Ausleihe beeinflussen. Jede Wave32 berechnet ihre Summe mit fünf Shuffle-Stufen. Die erste Wave verarbeitet die 16 Zwischensummen. Der explizite gemeinsame Speicher für die Einteilung sinkt damit von 4.224 auf 64 Byte. Das sagt noch nichts über die Belegung der Matrixkernel aus.

W1 und W2 lesen unmittelbar dieselbe sortierte Liste mit zwei Zählern. Bei 2.048 Tokens und aktivem PAIR54 benötigt die Anforderung für die Liste 833 statt 1.664 Wörter, also 3.332 statt 6.656 Byte vor Rundung durch den Speicherpool. W2 überspringt die abschließende Barriere nur dann, wenn die Gruppe ihren lokalen Speicher nicht erneut verwendet. Die Entscheidung ist für alle Threads der Gruppe gleich. Andere Barrieren bleiben bestehen.

Bei aktiviertem Test67-Bitvergleich bleibt Platz für beide Listen. Nach den beiden neuen W2-Aufrufen baut der bisherige Kernel die ursprüngliche Reihenfolge erneut aus den unveränderten Expertengrenzen auf. Die Referenz rechnet beide Produkte erneut. Der Vergleich nutzt denselben Stream und alle `10 × Tokenzahl × 768` Ausgangswerte. P1 behält seine Referenz aus drei getrennten Produkten. Kein zusätzlicher Synchronisationspunkt für das neue Protokoll.

## Aussagekraft des Logs

`Q4R_TILE68` meldet je Pfad, Größenklasse und Grund das erste Auftreten im Prozess. 512, 1.024 und 2.048 bilden eigene Klassen. Andere Größen teilen sich eine vierte Klasse. Ein Start kann bereits beim Aufzeichnen eines Graphen protokolliert werden. Die Marker sind keine GPU-Abschlusszähler.

| Feld | Bedeutung |
|---|---|
| `path=p1 state=enqueue reason=swizzle group=4` | Neues QKV-Raster angefordert |
| `path=p2 state=enqueue reason=scan storage=N` | Kompakte Listen angefordert, N ist die verlangte Zahl an 32-Bit-Wörtern |
| `state=bypass reason=shape` | Zeilenzahl außerhalb der vorgesehenen Menge |
| `state=bypass reason=config` | P1-Kachelkonfiguration oder gemeinsamer Speicher unpassend |
| `state=bypass reason=override` | Vorgänger deaktiviert oder inkompatible explizite Vorgaben |
| `state=bypass reason=layout` | Geometrie, Typ, Gerät oder Fusion passen an diesem Aufruf nicht. Auch eine eigenständige Projektion derselben Größe kann den Marker erzeugen. |
| `check=1` | Vergleich angefordert. Das Ergebnis folgt getrennt über `Q4R_CHECK67`. |

Fehlende Marker lassen keinen Schluss auf die Ursache oberhalb der MMQ-Auswahl zu. Ein Bypass und ein erfolgreicher Aufruf können beim selben Lauf auftreten.

## Prüfung und offene Grenzen

`python3 verification/test68/test_hip68.py` führt den Kern der Listenbildung unter C++20 als 512 kooperierende CPU-Coroutinen mit simulierten Shuffle-Operationen und Barrieren aus. Die reale HIP-Bibliothek bleibt bei C++17. Lokal bestanden unter UBSan alle drei P1-Raster und 2.049 P2-Fälle einschließlich jeder Zeilenzahl von 17 bis 2.048, extremer Schieflagen und Restgrenzen. Geprüft werden Reihenfolge, Adressgrenzen, Abdeckung und die letzte persistente Iteration. Echte GPU-Synchronisation, Registerbedarf, numerische Gleichheit, Folgezustand und Laufzeiten auf der Radeon benötigen getrennte Gerätenachweise.

## Statische Compilerprüfung

Der [Prüfer](hip68_isa.py) liest die echte Bibliothek aus dem internen HIP-ZIP oder dem vollständigen Studio-ZIP. Unter Linux mit Python, msgpack und libLLVM-19 verwenden. Der Standardsollwert stammt aus hip.json neben dem Prüfer. Über `--pin` kann stattdessen eine gesondert verifizierte JSON-Datei angegeben werden. Sie muss unter `images` für `ggml-hip.dll` die Felder `sha256` und `bytes` enthalten.

```sh
python3 verification/test68/hip68_isa.py Test68-Radeon-Complete.zip
```

Die JSON-Ausgabe enthält `hip` mit dem Dateinachweis, `target` mit der Architektur, `pairs` mit den zugehörigen Symbolnamen für QKV, Listenbildung und beide W2-Varianten sowie `kernels` mit den Daten pro Symbol. `code_bytes` und `sha256` betreffen den einzelnen Maschinencode. Die Compilerangaben zu VGPR und SGPR, Wave-Größe und privatem Speicher sind statisch. `group_segment_fixed_size` erfasst nur den festen Teil des gemeinsamen Speichers, nicht den beim Start dynamisch reservierten Bereich. `aligned_sites` verwendet dieselbe Suche an Vierbytegrenzen wie [Test67](../test67/isa67.py). Diese Fundstellen belegen weder durchlaufene Instruktionen noch erreichte Belegung. Das Feld `device_execution` bleibt bei dieser Prüfung `NOT_RUN`.

### Resultat für den Windows-Bau vom 24.12.2026

[HIP-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51568784223) · [Bibliothek und Quellstände](hip.json) · [Maschinencode und Metadaten](hip68_isa.json)

| gfx1151, je Referenz → Versuch | Code in Byte | VGPR | Fester gemeinsamer Speicher in Byte | WMMA-Fundstellen |
|---|---:|---:|---:|---:|
| QKV | 8.076 → 8.132 | 213 → 213 | 0 → 0 | 32 → 32 |
| Einteilung der Experten | 2.692 → 1.020 | 61 → 14 | 4.224 → 64 | 0 → 0 |
| W2, volle Gruppen | 12.812 → 12.844 | 173 → 173 | 0 → 0 | 28 → 28 |
| W2, kurze Gruppen | 9.816 → 9.848 | 151 → 151 | 0 → 0 | 12 → 12 |

Alle acht Kernel melden Wave32 und null VGPR- und SGPR-Spills. Der Registerbedarf fällt allein bei der Listeneinteilung. Die QKV-Belegung bleibt eine offene Messfrage. Die dynamischen LDS-Anforderungen der Matrixprodukte sind in der Spalte für festen Speicher nicht enthalten. Die Compilerdaten belegen, dass die Varianten separat im Codeobjekt enthalten sind. Sie erlauben keine Aussage über Zeit oder tatsächlich ausgeführte Kacheln.
