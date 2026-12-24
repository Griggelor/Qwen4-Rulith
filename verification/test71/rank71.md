# Test71 · Dichte D2-Zeilen schneller prüfen

[Einbau](rank71.py) · [Vergleich und Zeitmessung](rank71_test.py) · [Test70-Sampler](../test70/d2/README.md)

## Eingriff

Die bisherige D2-Vorauswahl sucht die zehn größten Logits und den ersten ausgeschlossenen Wert in einer Zeile mit 262.144 Einträgen. Test70 überspringt dabei je acht unauffällige Werte. Test71 prüft mit SSE2 jeweils 16, bei bereits für AVX2 übersetzten Builds jeweils 32 Werte. Die Auswahl der Architektur erfolgt beim Kompilieren. Es gibt keine zusätzlichen Anforderungen an die CPU.

Vor dem Fließkommavergleich verschiebt die Prüfung jedes 32-Bit-Muster um ein Bit nach links. Dadurch steht der Exponent im höchsten Byte. Das vorzeichenlose Byte-Maximum über vier Vektoren bewahrt jeden Exponenten 255. Damit lösen auch negative Unendlichkeit, stille und signalisierende NaNs zuverlässig den bisherigen Rückfall aus. Erst danach wird das Maximum der endlichen Logits mit Rang elf verglichen. Enthält der Block einen höheren Wert, verarbeitet die bisherige Einfügelogik alle Werte des Blocks in ursprünglicher Reihenfolge. Sonst kann der Block die ersten elf Ränge nicht verbessern. Bei Gleichständen unter den ersten elf Rängen einschließlich +0 und −0 entscheidet weiterhin der vollständige Sampler.

Der Schalter `Q4R_RANK71=1` wirkt nur, wenn der bisherige Pfad eine dichte Zeile bereits zur Prüfung zugelassen hat. Ein explizit gesetztes `Q4R_TEST71` muss den Wert `1` haben. Die Auswahl gilt für den Prozess. Bei deaktiviertem Versuch oder fehlendem SSE2 bleibt die vorherige Suche erhalten. Unverändert bleiben komprimierte Kandidatenlisten, Bias, Temperatur, Ziehung, Verifikation und Zufallszustand.

Beim ersten Aufruf des neuen Pfads erscheint einmal pro Prozess beispielsweise `Q4R_RANK71 impl=sse2 block=16 count=262144`. Bei AVX2 sind die entsprechenden Werte `impl=avx2 block=32`. Der Marker zeigt den Prüfversuch an. Ob die Auswahl tatsächlich verwendet wurde, zeigen `Q4R_D269`, `Q4R_D270` und `Q4R_DIST70`. Bei ausschließlich komprimierten Zeilen ist kein Marker zu erwarten.

## Lokale Prüfung

`python verification/test71/rank71_test.py` prüft unter Linux x86-64 den aus dem bisherigen D2-Quelltext erzeugten Code. Ein optionaler Pfad zur generierten Test70- oder Test71-Datei `common/speculative.cpp` prüft den eingebauten Code. Mit diesem Pfad und zusätzlich `--engine PFAD_ZUR_ENGINE` läuft die bisherige Test70-Probe mit den auf ihre Prüfsummen geprüften Vorschlags- und Ablehnungsroutinen.

- Pro Befehlssatz bestanden 4.280 Vergleiche gegen die bisherige Funktion mit UBSan sowie im optimierten Build. Geprüft wurden Rückgabewert, IDs und Bitmuster von Logits und Wahrscheinlichkeiten, einschließlich Restblöcken, versetzten Zeilen, Gleichständen, vorzeichenbehafteter Null und Sonderwerten an jeder Position einer 131 Werte langen Zeile.
- Sieben Schalterkombinationen in getrennten Prozessen prüfen Aktivierung, Sperren und die einmalige Ausgabe des Markers.
- Die Test69-Probe gegen eine unabhängige Teilsortierung und die Test70-Probe mit 3.096 Zeilen und Vergleich des Zufallszustands bestanden. Der zusätzliche Lauf mit den festgelegten Samplingroutinen ergab 131 Annahmen und 901 Ablehnungen.

## Isolierte CPU-Messung

Ein lokaler Durchlauf auf dem Linux-Testhost, C++17 mit GCC und `-O3`, ohne Sanitizer. Je elf Serien à 64 Aufrufe mit wechselnder Reihenfolge beider Funktionen, Median pro Aufruf. Eingabe war dieselbe gemischte Zeile mit 262.144 eindeutigen Werten.

| Kompilierung | Test70 | Test71 | Zeitersparnis |
|---|---:|---:|---:|
| SSE2 | 37,20 µs | 29,91 µs | 19,6 % |
| AVX2 | 36,71 µs | 18,54 µs | 49,5 % |

Die Messung betrifft ausschließlich die Rangsuche auf der CPU. Die tatsächliche Häufigkeit dichter Zeilen, die Kosten der Übertragung und die Gesamtzeit auf dem Windows-Radeon-System müssen im Feld gemessen werden.
