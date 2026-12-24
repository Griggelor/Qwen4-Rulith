# G1 · Zwei QKV-Ausgabezeilen je Wave32

[Roadmap](../../docs/ROADMAP.md) · [Generator](gdp72.py) · [CPU-Prüfung](gdp72_test.py) · [Test71-Referenz](../test71/hip71_isa.json)

## Auswahl und Rückweg

Die [integrierte HIP-Erzeugung](hip72.py) kombiniert den Expertenpfad und den GDP-Abschnitt der festgeschriebenen Test71-Unit. Der neue Pfad verlangt gleichzeitig `Q4R_TEST72=1`, `Q4R_GDP72=1` und die vollständige GDP70-Zulassung. Eine vorhandene Test71-Vorgabe muss ebenfalls exakt 1 sein. Schalter werden beim Prozessstart bzw. ersten Aufruf gelesen. Für den Einzelvergleich im selben Build nur `Q4R_GDP72=0` setzen und neu starten.

| Fall | Pfad |
|---|---|
| 2, 3 oder 4 Tokens, gültige GDP70-Form und beide neuen Schalter | GDP72 |
| GDP70 zugelassen, GDP72 gesperrt oder abgewählt | GDP70 |
| 1 Token, abgeschaltete Fusion GDP70 oder gesetztes `STRIX_MMVQ_SK` | bisherige Einzelprodukte bei gültiger GDP67-Zulassung |
| `Q4R_GDP_PARALLEL67=1` bei abgeschalteten Graphen und gültiger GDP67-Zulassung | bisherige parallele Einzelprodukte |
| 5 oder 6 Tokens, ungültige Strides oder gescheiterte GDP67-Zulassung | regulärer Graph ohne diese GDP-Fusion |

Die alte Prüfung der fünf zusammengehörigen Knoten, lokaler Gewichte, Ausgabebereiche, Geräteeigenschaften und Streams bleibt vor der Auswahl. Die Aufteilung von 16.896 Zeilen in Q, K und V endet bei 3.072, 12.288 und 16.896. Jede Grenze ist ein Vielfaches von acht. Eine Gruppe aus vier Waves bearbeitet acht Zeilen. Die 2.112 Gruppen ersetzen 4.224 Gruppen.

Jede Lane verarbeitet pro Schritt zwei gepackte Wörter je Gewichtszeile und zwei gemeinsame Aktivierungswörter je Token. Vier Lanes teilen einen 32er-Block auf. Jede Lane verarbeitet zwölf von 96 Blöcken in der bisherigen Reihenfolge. Gewichtsskalen und FP32-Akkumulatoren bleiben getrennt. Das Eingabepadding, der Abstand von 16.896 Ausgabewerten, das Q8-Dot-Produkt und die Wave32-Reduktion bleiben erhalten. Im CPU-Modell halbiert sich die Zahl der gelesenen Aktivierungswörter bei unveränderter Zahl der Gewichtswörter. Die reale Zahl der Speicherzugriffe hängt vom erzeugten Gerätecode und den Caches ab.

## Prüflauf und Messung

- `Q4R_GDP72 rows=… enqueue=1` zählt Einreihungen je Breite bei Zweierpotenzen. `capture=1` markiert eine Aufnahme. `Q4R_SAMPLE72 path=gdp72` ordnet das Intervall dem beobachteten Graphen zu. Ein aufgezeichneter Start allein belegt kein Replay. Ein Intervall mit der Form 3072/3072 kann alle drei Projektionen umfassen.
- Bei `Q4R_NANO_CHECK67=1` und `GGML_CUDA_DISABLE_GRAPHS=1` laufen GDP72 und GDP70 auf derselben Q8_1-Eingabe. Zusätzlich werden drei getrennte Projektionen mit jeweils eigener Eingabequantisierung berechnet. Deren Ergebnis bleibt im Ausgabepuffer. Für GDP70 kommen bis zu 264 KiB auf Gerät und Host hinzu. Fast benötigt diese Vergleichspuffer und die Synchronisation der Prüfung nicht.
- `Q4R_CHECK72 path=gdp` meldet einmal pro Breite und bei jedem Konflikt. `equal=1` verlangt Bitgleichheit mit beiden Kontrollen. `gdp70` vergleicht GDP72 gegen GDP70, `previous_native` GDP70 gegen die getrennten Produkte. Jede Abweichung sperrt GDP72 prozessweit. Bei gültigem GDP70 folgt ab dem nächsten Aufruf GDP70. Weicht GDP70 von der unabhängigen Kontrolle ab, sperrt die bestehende GDP67-Sperre die gesamte Fusion.
- Eine Abweichung sperrt die Freigabe. Für die Abnahme auf gfx1151 je Breite erst Bitvergleich, anschließend Aufnahme und Replay mit gleichem Folgezustand prüfen. Ohne Check mindestens drei alternierende Paare über das gesamte QKV-Intervall und den vollständigen Zielschritt messen. Register, Auslagerungen, aktive Waves und Speichermaximum mitführen. Die statische Test71-Referenz für GDP70 meldet 28/35/43 VGPR und keine Auslagerungen. Der Nutzen bleibt bis zur Geräteprüfung offen.

## Lokale Gegenprobe

Unter Linux mit Python 3, g++ 14.2, C++17 und UBSan aus dem Repository ausführen. Das Argument zeigt auf die durch Test71 erzeugte Datei mit benachbarter `ggml-cuda.cu`.

```sh
python verification/test72/gdp72_test.py "$TEST71/ggml/src/ggml-cuda/mmvq.cu"
```

Der integrierte Lauf bestand in 7,75 s ohne Warnungen. Er prüft 24 Schalterkombinationen, neun zusätzliche Graphkonfigurationen, Stride- und Geräteabweichungen, Parallelbetrieb und Breiten 1–6. Die beiden Kernelkörper liefern bei 2/3/4 Tokens alle 152.064 FP32-Ausgaben bitgleich. Der Einzeilenkernel verwendet dafür ein separat berechnetes Skalarprodukt aus vorzeichenbehafteten Bytes. Die erzwungene Wiederholung der ersten Gewichtszeile anstelle der zweiten fällt auf. Drei Konflikte über das Vorzeichen von Null prüfen die Sperren einschließlich eines gemeinsamen Fehlers beider fusionierter Varianten. Ohne Argument entfällt die Prüfung der erzeugten Übersetzungseinheiten und des Graphwächters.

Die Simulation ersetzt die Gerätefunktionen, die parallele Reduktion, Tensorhilfen und Laufzeit durch CPU-Code. Sie nutzt synthetisch quantisierte Werte mit exakt darstellbaren Skalen. HIP-Ausführung, tatsächliche Halbpräzisionskonvertierung, Gerätesynchronisation, Geräteparität und Geschwindigkeit bleiben gesondert nachzuweisen.
