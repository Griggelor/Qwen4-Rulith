# Test54b · Prefill von Nano auf gfx1151

[Test54](TEST54.md) · [Overlay](../research/test54/engine.patch) · [Experten](EXPERT54.md) · [GDP](GDP54.md) · [Frühere Sparse-Analyse](TEST44_SPARSE.md)

## Warum große Blöcke bisher auf den anderen Pfad fielen

Der Test49-Pfad für Q8_0 liest ausgewählte Schlüssel und Werte per `get_rows` in zwei F32-Bänke. Sein Planer begrenzt die Zwischenwerte je Streifen auf 64 MiB und den Graphen auf 32 Streifen. Bei 16.384 Cacheplätzen, 2.048 ausgewählten Zeilen und zwei Köpfen der Breite 256 für K und V sind das 4.276.224 Bytes pro Abfrage. In einen Streifen passen 15 Abfragen. 512 oder 2.048 neue Tokens überschreiten damit die Grenze von 480. Die Engine verwendet dann den bisherigen ungepackten Pfad. Ein Kontext von genau 2.048 Tokens reicht bei Top-k 2.048 generell nicht für eine Reduktion der Auswahl.

Die folgende Rechnung nutzt einen KV-Kopf, 24 Query-Köpfe als Planungsbeispiel, 2.048 neue Tokens und Top-k 2.048. Die Kopfzahl liest die Engine zur Laufzeit. 64 MiB sind das Budget der unten genannten Positionen, keine Obergrenze des gesamten VRAM-Bedarfs.

| Cacheplätze | Test49 maximal pro Streifen | Test54 pro Streifen | Test54 Streifen |
| ---: | ---: | ---: | ---: |
| 4.096 | 15 | 256 | 8 |
| 16.384 | 15 | 256 | 8 |
| 32.768 | 15 | 192 | 11 |
| 65.536 | 15 | 96 | 22 |
| 131.072 | 14 | Rückfall | über 32 |
| 262.144 | 12 | Rückfall | über 32 |

Die Beispielrechnung lässt sich mit [dem Planer](../research/test54/engine.patch) und [den Grenztests](../verification/analysis54/prefill54.cpp) nachvollziehen. Zwei explizite F32-Bänke hätten bei 2.048 Abfragen und 2.048 ausgewählten Positionen insgesamt 8 GiB Schreibvolumen je betroffener Schicht. Diese Zahl ist eine theoretische Gegenrechnung zur Materialisierung. Test49 lehnt gerade diese große Form bereits ab. Aus dem Volumen lassen sich weder ein gemessener Speichergewinn gegenüber Test53 noch Tokens pro Sekunde ableiten.

## Direkter Zugriff auf K und V

`Q4R_NANO_PREFILL54=1` verbindet die vorhandene GGML-Gather-Flash-Attention mit dem Nano-Prefill. Der Indexer bewertet weiterhin die gesamte Historie. Die Top-k-IDs und die tatsächliche Sichtbarkeit jedes ausgewählten Eintrags gehen zusammen in die Attention. Die K/V-Daten bleiben im Cache. Das gilt auch bei Lücken und bei weniger sichtbaren Positionen als Top-k. Die Q8_0- und F16-Formate werden beibehalten.

Der Planer reserviert rechnerisch je Abfrage `8 × Cacheplätze + 16 × Top-k + 8 × 256 × Query-Köpfe` Bytes für Scores, Maske, Auswahl und Query/Resultat. Er nimmt höchstens 256 Abfragen, rundet größere Streifen auf ein Vielfaches von 16 ab und akzeptiert höchstens 32 Streifen. Workspace der Backend-Kernel, dauerhaftes KV, vollständige Projektionen und zusammengefügte Ausgaben kommen hinzu. Bei weniger als sieben oder mehr als 8.192 Zeilen, unpassenden Dimensionen, nicht ausgerichteten Cache-Schritten, weniger als doppelt so vielen Plätzen wie Top-k oder unpassendem Gerätepfad gilt die frühere Auswahl. Lehnt das Gerät den erzeugten Operator ab, verarbeitet die dichte Attention denselben Streifen mit der aus den IDs aufgebauten Maske. Es entstehen keine für diesen größeren Streifen dimensionierten F32-Kopien der ausgewählten K/V-Bänke.

Zusätzliche Bedingungen sind eine einzelne Sequenz, GPU-Offload, aktive Flash Attention, Köpfe der Breite 256, gleiches K/V-Format, Top-k als Vielfaches von 256 und kein Softcap oder ALiBi. Die Schalter `Q4R_NANO34=0`, `Q4R_NANO_STRIP34=0` und `STRIX_FA_GATHER=0` sperren den neuen Direktpfad. `Q4R_NANO_Q849=0` sperrt seine Q8_0-Variante, `Q4R_NANO_PREFILL_GATHER44=0` seine F16-Variante. Für kleine Verifikationsrunden und reine Speicheraktualisierungen bleiben die bisherigen Pfade bestehen.

## Weniger Indexer-Arbeit bei kausalen Masken

`Q4R_NANO_PRUNE54=1` markiert den Nano-Indexer bei vier Köpfen mit je 128 Werten. Der bestehende RDNA3.5-WMMA-Kernel prüft je 16 × 64 Kachel alle tatsächlich vorhandenen F16-Maskenelemente. Nur wenn alle den Wert minus unendlich mit Bitmuster `0xfc00` tragen, schreibt er direkt minus unendlich. Es entfallen die Abfrage- und Schlüsselrechnung dieser Kachel. Eine einzige sichtbare Position, ein endlicher großer negativer Wert oder ein NaN in der Maske erzwingen die normale Berechnung. Die Laufzeit hängt vom Anteil vollständig verdeckter Kacheln ab. Bei langem Präfix kann die Zusatzprüfung mehr kosten als sie spart. Für nicht endliche Projektionsergebnisse kann die ursprüngliche Addition mit minus unendlich ein NaN erzeugen. Das verlangt gesonderte Geräteprüfung.

Der Indexer schreibt weiterhin die Score-Matrix. Top-k bleibt unverändert. Die [Gufo-Experimente](https://github.com/gufo-org/gufo/blob/360a72a1462a43c08fa9a17caffe5874ece1e629/docs/internal/models/nemochonk-nano/EXPERIMENTS.md) zeigen auch Fehlversuche mit reduzierter Präzision, größeren temporären Puffern und gefilterten Langkontextkandidaten. Für Rulith wurden weder reduzierte Scores noch eine verkürzte Historie oder eine heuristische Kandidatengrenze eingeführt.

## Experten und GDP

`Q4R_NANO_PAIR54=1` erweitert die gemeinsame Up-/Down-Verarbeitung auf 17 bis 2.048 Zeilen. Die Sortierung der Experten-IDs und die gepackten Aktivierungen werden gemeinsam genutzt. Der gruppierte Präfixlauf erzeugt die Arbeitsliste. Ein begrenztes Grid verarbeitet sie in Schritten bis zum letzten gültigen Eintrag. Kurze Reste behalten ihre schmalen Rechenkerne. Die Aktivierungsquantisierung und der Bedarf an Zwischenspeicher müssen auch bei stark schiefen Expertenverteilungen geprüft werden. Der [GDP-Ausgang](GDP54.md) kombiniert bei `Q4R_NANO54_GDP_PREFILL=1` SiLU, Multiplikation, RMS-Normalisierung und Gewichtung. Der rekurrente Zustand und die drei Updates je Token bleiben unter der bisherigen Kontrolle.

## Messung und Abbruch

1. Erst das reale 7.359-Token-Beispiel mit einem Slot ohne MTP nachstellen. Dann F16 und Q8_0, Batch 512, 1.024 und 2.048, kaltes KV und einen geänderten Suffix getrennt prüfen. Belegte Historie unter und über 2.048 und 4.096 sowie 32K, 100K und 200K unterscheiden. Die tatsächlich verwendete physische Batchgröße protokollieren.
2. Gleichen Test54-Bau zunächst ohne neue Schalter, dann je einen Schalter, schließlich die Kombination vergleichen. `Q4R_NANO54_TRACE=1` trennt Planung und Dispatch. Für den direkten Vergleich zusätzlich `GGML_CUDA_DISABLE_GRAPHS=1` und `STRIX_FA_GATHER_CHECK=1` verwenden. Der eingebaute Prüfer materialisiert die Zeilen zur Kontrolle und vergleicht die Attention-Ausgabe byteweise. Er verbraucht zusätzlichen Speicher und synchronisiert. Fehlende Dispatch-Belege gelten als offen.
3. [Entwicklervergleich](../verification/analysis54/prefill_ab.py) verwendet feste künstliche Token-IDs, keine Gewichte im Repository, einen eigenen Loopback-Server, eine Aufwärmanfrage und eine kalte Anfrage je Prozess. Der erste Paarlauf prüft Marker und Gleichheit. Anschließend wechseln drei Vergleichspaare die Reihenfolge. Die Zeitwerte stammen aus dem Prompt-Zähler des Servers. Die Diagnose mit abgeschalteten Graphen belegt für sich keinen Dispatch im späteren Graph-Replay. Abbruch bei gekürzter Eingabe, KV-Wiederverwendung, fehlendem Marker oder abweichenden Greedy-Tokens.
4. Zur getrennten Phasenanalyse nur im Diagnoselauf `STRIX_NODE_TIMING=1`, `STRIX_NODE_TIMING_LIST=100000`, `STRIX_NODE_TIMING_LIST_T=512` für die gewünschte reale Zeilenzahl und `GGML_CUDA_DISABLE_GRAPHS=1` setzen. [Auswertung](../verification/analysis54/profile_prefill.py) prüft vollständige Listen, Zeitensumme und verlangte Marker. Sie summiert GPU-Ereignisse nach erstem Operator einer Dispatch-Gruppe. Fusionen und interne HIP-Starts erscheinen zusammen. Die Bytezahl beschreibt logische Tensor-Ausgaben bestimmter Typen, weder DRAM-Verkehr noch Gipfelspeicher. Für die Aufteilung innerhalb einer fusionierten Expertengruppe ist eine gesonderte Kernelaufzeichnung nötig.
5. Ohne Gegenrechnung und Timing-Hooks erneut messen. Median, Streuung, Speichermaximum, Zeit bis zum ersten sichtbaren Token, Prompt- und Decode-Durchsatz getrennt ausweisen. Reale Ausgabe, vollständige Logits, K/V-Fortsetzung, Rollback und Graph-Wiedergabe prüfen. Bei Abweichung die Variante isolieren und Test53 als Referenz behalten.
