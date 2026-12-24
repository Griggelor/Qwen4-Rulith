# Test67 · Geräteprüfung, Prefill und lange Suche

## Vergleich auf gfx1151

Den ursprünglichen Verlauf mit einem Slot und demselben Sampling einmal ohne neue Umgebungsvariablen laufen lassen. Für den Vergleich mit Test66 den alten Ordner getrennt lassen. `Q4R_TEST67=0` sperrt die neuen Wege im neuen Prozess. Das ist eine Funktionskontrolle. Für Zeitvergleiche zählt das originale Test66-Paket.

Für die erste Kernelprüfung im **neuen Prozess** `Q4R_TRIAL67=check` setzen. Das Profil gilt beim erkannten separaten Nano-Stamm unter Windows. Es fordert abgeschaltete HIP-Graphen, den vollständigen Entwurfskopf im Vergleich, E1/E2, P1/P2, die serielle GDP-Variante und I2/I3 an. P3 läuft als Beobachter. Konflikte mit gezielt gesetzten Werten der Profilvariablen stoppen den Start. Das Profil erzeugt keinen Drafter und verändert keine Modellgewichte. Eigene Profil- oder Kompatibilitätssperren sowie unpassende Formen können einzelne Aufrufe verhindern.

1. Kurzen Text mit einem bis drei MTP-Vorschlägen prüfen. Zehn Experten je Zeile, W1 und W2 separat kontrollieren.
2. Lange frische **Text**prompts mit 512, 1.024 und 2.048 Zeilen pro Block prüfen. Zusätzlich 2.047, 2.049, 4.097, 4.600, 5.632, 12.288 und 12.289 als Gesamtlängen. Kopf, Prefix-Wiederverwendung, Folgeantwort und Abbruch prüfen.
3. Über 65.536, dann über 131.072 belegte KV-Positionen gehen. Tatsächliche Spalten im Marker verwenden. Auffüllung kann die Grenze früher verschieben.
4. Den Bildlauf mit neun Bildern und anschließendem Zusatzbild wiederholen. Anzahl, Reihenfolge, erste gültige Textzeile, Bildantwort und Projektorfehler separat auswerten. Kein zusätzliches Verkleinern der Bilder.
5. Die langsamen Prüfungen wieder ausschalten. Erst nach bestandener Kontrolle einzeln und kombiniert mindestens drei abwechselnde Paare mit identischen Eingaben prüfen. Kalt- und Warmstarts getrennt halten. Für den Durchsatz zählen vollständiger Prefill und anschließende Generierung im selben Lauf.

`python3 verification/test67/gpu_report67.py LOG` berichtet die tatsächlich beobachteten Vergleiche. Ein Startmarker allein ist kein Erfolg. GDP und Index melden nach erfolgreicher Prüfung nur den ersten repräsentativen Fall je Klasse. Fehlende Klassen bleiben offen. Ein unvollständiges Log kann spätere Fehler verbergen. Vollständigen Abschluss und Rücknahmen separat prüfen. Zusätzliche Details in [Kopf](GPU_HEAD67.md), [Experten](GPU_EXPERTS67.md) und [Mischketten](mix67.md).

## P3 · Letzte zwei Textblöcke

Der [Planer](pp67.h) betrachtet ausschließlich 2.049 bis 4.095 verbleibende Tokens bei 2.048er-Grenzen. Zulässig sind zwei aufeinanderfolgende Stücke von je höchstens 2.048. Er minimiert die Summe aus gemessener Zeit für das erste und das letzte Stück. Gleiche Kosten lassen die längere erste Hälfte gewinnen. Eine fehlende Ausgangsmessung sperrt jede Änderung. Feste Schnittstellen, Medien, Kürzung, geteilte Prompts und Checkpoint-Grenzen werden konservativ ausgenommen. Die bestehende Schleife darf weiterhin früher stoppen.

- `Q4R_PP_TIME67=1` synchronisiert beide Kontexte vor dem Ziel und nach der MTP-Nachführung. So enthält die Zeit auch Warteschlangen, Prüfung und Übernahme. Die Synchronisation selbst kann das Ergebnis beeinflussen. Ausschließlich zur Kalibrierung verwenden.
- `python3 verification/test67/calibrate67.py < LOG` erstellt eine lokale Tabelle `Q4R_PP_COST67` aus mindestens drei gemessenen Blöcken je Länge und Endlage. Das Format ist `Zeilen:Zwischenzeit_us:Endzeit_us`, mit Komma zwischen Einträgen. Null bedeutet unbekannt. Nur homogene Messungen mit gleicher Hard- und Software, ähnlicher Kontextlänge und Vorgeschichte verwenden. Die Tabelle wird nicht automatisch übertragen.
- `Q4R_PP67=shadow` meldet den errechneten Plan. `Q4R_PP67=1` erlaubt den Plan ausschließlich mit Messprofil. Vor einer Übernahme müssen Text, Zustand nach der nächsten Ausgabe und Wiederaufnahme mit und ohne Cache geprüft sein.

## G1 und G2 · Abhängigkeiten

[GDP](gdp67.cuh) nutzt für T von eins bis vier eine Q8_1-Eingabe und drei unveränderte Q8_0-Matrizen. Die drei Ergebnisse beginnen bei 0, 3.072 und 12.288, mit 16.896 Werten je Zeile. Der Graph muss die fünf erwarteten Produkte und Verkettungen ohne weitere Verbraucher enthalten. Erst die fertige Ausgabe gelangt in die ursprüngliche Faltung. T=5 bleibt Kontrollfall.

`Q4R_GDP67=1` aktiviert diesen Versuch. `Q4R_GDP_PARALLEL67=1` überlappt K mit Q und V bei abgeschalteten Graphen. Ein Ereignis sichert die gemeinsame Eingabe, das zweite die Zusammenführung vor der Faltung. `Q4R_NANO_CHECK67=1` verlangt mit `GGML_CUDA_DISABLE_GRAPHS=1` drei unabhängig quantisierte Referenzprodukte und liefert diese zurück. Bei Abweichung sperrt die Bibliothek den Kandidaten.

Der [G2-Prototyp](early67.h) trennt davon den Frühstart von Router und Latent-down. Der Quellvergleich in `src/models/nemochonk.cpp` zeigt den Shortcut vor GDP/MQA und den gemeinsamen Experten hinter dem Mixer. Die Variante kopiert den Shortcut in eigenen Speicher, startet Router und Latent-down unabhängig, führt den gemeinsamen Experten nach dem Mixer aus und wartet vor dem ersten Verbraucher. Bei vier Zeilen benötigen Shortcut, Logits und latente Werte zusammen 69.632 Byte zuzüglich Arbeitsbereich. [CPU-Test](test_early67.cpp) mit echter Nebenläufigkeit, synthetischen dünn besetzten Produkten und 56 Sperrfällen. Die Anbindung an die Speicherplanung des Live-Graphen, Abbruch auf der GPU und Graph-Replay sind offen. Der Frühstart ist in der DLL nicht aktiv.

## I2 und I3 · Exaktes Top-2048

[Die neue Auswahl](index67.cuh) erfordert `Q4R_NANO_TOPK62=1` oder `2` für die Kennzeichnung im Modell. `Q4R_I2_67=1` teilt 131.073 bis 262.144 Spalten in zwei benachbarte Teile. Pro Teil bleiben die 2.048 besten ursprünglichen Indizes. Jede verworfene Position hat bereits im eigenen Teil 2.048 bessere oder bei Gleichstand frühere Positionen. Deshalb genügt eine zweite Auswahl aus 4.096 IDs. Die Zwischenliste braucht 16 KiB je Zeile, bei vier Zeilen 64 KiB, bei 2.048 Zeilen 32 MiB.

`Q4R_I3_67=1` aktiviert zusätzlich eine Untergrenze und den Versuch für 65.536 bis 131.072 Spalten. Jede der 1.024 Lanes betrachtet in jeder vierten Kachel ein Element. Das Minimum ihrer jeweils zweitbesten Schlüssel liegt höchstens beim 2.048.-besten Schlüssel. Strikt kleinere Werte können im Histogramm entfallen. Kein Schlüssel stammt aus einer früheren Anfrage oder einem anderen Schritt. Eine zu kleine Stichprobe reduziert die Untergrenze auf null. Ein Filter spart keine vollständige erste Lektüre.

Wert `2` schaltet die jeweilige Kontrolle an. Sie erfordert deaktivierte Graphen und vergleicht sortierte ID-Mengen gegen die bisherige Auswahl. Die Referenz bleibt maßgeblich. Eine andere interne Reihenfolge kann die nachfolgende Attention numerisch ändern. Der Vergleich der IDs ersetzt die Prüfung von Logits, KV-Zustand und Folgetokens nicht. Der [CPU-Test](test_index67.cpp) prüft 180 Fälle gegen vollständige Schlüsselordnung, darunter Gleichstände über Partitionsgrenzen, ungültige Rand-Lanes, beide Nullvorzeichen und NaN-Bitmuster.

## Statische Analyse der erzeugten Bibliothek

[Compiler-Metadaten und Code-Hashes](isa67.json) aus dem [Windows-Bau](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51550081545). Der [Prüfer](isa67.py) liest die eingebetteten AMDGPU-ELFs aus der per SHA-256 gebundenen DLL. Unter Linux mit LLVM 19 und Python msgpack reproduzierbar über `python3 verification/test67/isa67.py Test67-Nano-Complete.zip`. Alle untersuchten Symbole melden Wave32. Die letzte Spalte zählt an Vierbytegrenzen einzeln dekodierbare Fundstellen von `v_dot4_i32_iu8` oder `v_wmma_i32_16x16x16_iu8`. Diese Suche liefert weder einen vollständigen Kontrollfluss noch dynamische Instruktionszahlen.

| Funktion | Code in Byte | VGPR | SGPR | privater Bereich in Byte | statische Fundstellen |
|---|---:|---:|---:|---:|---|
| Voller Entwurfskopf | 1.532 | 76 | 10 | 0 | 24 Dot4 |
| Nachrechnung | 1.560 | 76 | 14 | 0 | 24 Dot4 |
| Rangfolge mit 1 bzw. 2 Bit | 1.708 / 2.164 | 23 / 37 | 10 / 10 | 0 | je 24 Dot4 |
| W1, zwei bzw. vier Treffer | 1.924 / 3.344 | 24 / 32 | 19 / 25 | 0 | 8 / 16 Dot4 |
| W2, zwei bzw. vier Treffer | 2.320 / 4.136 | 24 / 32 | 20 / 27 | 0 | 8 / 16 Dot4 |
| P1, gemeinsame QKV-Kachel | 8.076 | 213 | 24 | 0 | 32 WMMA |
| P2, W2 voll bzw. kurz | 12.812 / 9.816 | 173 / 151 | 40 / 40 | 0 | 28 / 12 WMMA |
| I2, Hauptauswahl | 37.548 | 162 | 107 | 516 | – |
| I2, Zusammenführung | 4.288 | 45 | 39 | 0 | – |
| Alte Zeilenauswahl mit 128 Werten je Lane | 64.028 | 192 | 107 | 764 | – |

Die QKV-Kachel spart zwei Starts gegenüber drei getrennten Produkten, braucht aber 213 Vektorregister. Auch ohne gemeldete Spills kann das die Belegung einschränken. Dynamisches LDS kommt bei den Matrixprodukten zur festen Belegung hinzu. Bei I2 verbleiben 184 gemeldete skalare Spills im ersten Durchlauf. Die Zusammenführung meldet keine Spills. Die letzte Tabellenzeile dient als Strukturvergleich bis 131.072 Spalten. Oberhalb dieser Grenze war der bisherige Pfad ein paralleles Radix-Verfahren. Aus der Tabelle lässt sich für diesen Fall keine Beschleunigung ableiten. Vor einer Freigabe auf der Radeon gerade diese drei Punkte messen.
