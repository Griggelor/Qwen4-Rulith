# D1/H0: CPU-Vorschlagsorakel

Nur ein begrenzter Offline-Numerikversuch, kein Engine-Schalter und kein GPU-Test. Python 3 und NumPy werden benötigt. Vom Repository-Hauptverzeichnis aus:

```powershell
py -3 verification/test63/head/oracle.py --mode sign_selected --columns 1536 --local 8 --cap 2048
py -3 verification/test63/head/oracle.py --mode sign_full --local 16 --cap 512
py -3 verification/test63/head/oracle.py --mode two_bit_full --local 32 --cap 8192
py -3 -m unittest discover -s verification/test63/head -v
```

Standarddaten sind synthetisch und reproduzierbar. Optional `--input 'C:\private\probe.npz'`: `q` ist eine int8-Matrix `[Zeilen, Spalten]`; `scales` enthält nichtnegative Q8_0-Skalen `[Zeilen, Spalten/32]`, `query` den Eingabevektor `[Spalten]`, optional `present` ein int-Array mit Zeilen-IDs. Keine Pfade oder IDs erscheinen in der Ausgabe. Private Matrizen lokal behalten; das Werkzeug lädt, exportiert oder beschafft keine Modellgewichte. Höchstens 16 Millionen Matrixwerte, Spaltenzahl durch 32 teilbar. Der reale 262.144 × 3.072-Kopf wird damit nicht vollständig ausgeführt.

Das Orakel dekodiert Q8_0-Blockskalen, wählt bei `sign_selected` die energiereichsten Spalten (Gleichstand: kleinere Spalten-ID), bildet eine 1-Bit- oder 2-Bit-Näherung mit Gruppenskalen und nimmt je Zeilengruppe (`--group`, Standard 2048) die besten `--local` Kandidaten. Dann begrenzt `--cap` die globale Kandidatenliste. Gleichstände werden nach Original-ID geordnet. Die ausgewählten Zeilen werden mit den ursprünglichen Q8_0-Werten vollständig nachgerechnet. Das Modell verwendet keine tatsächlich gepackten GPU-Daten, Q8_1-Eingabequantisierung oder HIP-Akkumulationsreihenfolge.

`--penalty` und optional `present` testen eine einmalige Präsenzkorrektur je verschiedener ID. Berichtet werden Maximum-Treffer vor und nach Korrektur, Übereinstimmung der nachgerechneten Auswahl, abgedeckte Softmax-Masse und Summe der Minima zwischen voller und auf die Auswahl renormalisierter **Draft**-Verteilung. Das ist keine Übereinstimmung mit der Zielmodellverteilung und kein Beweis des spekulativen Samplervertrags. Temperatur ist ausdrücklich per `--temperature` wählbar. Kein RNG-Zug des Inferenzsystems wird verändert.

Die angegebenen CPU-Zeiten umfassen NumPy- und Referenzarbeit und sind keine GPU-Latenz, Bandbreite, Y/C-Prognose oder Aussage über ISA, Register, LDS, Auslastung und tatsächlichen Dispatch. Aufbau-, Such- und Nachrechnungsaufwand auf echter Hardware, Speicherreserve, Gewichtsposition, Adapterfreiheit und Sampler-Vertrag bleiben separat zu prüfen. Produktionsparität und Hardwaretests: `NOT_RUN`.

## Blockweises Orakel für große Formen

`stream.py` verarbeitet Q8_0 auch in voller D1-Geometrie ohne vollständige Float-Matrix. Ein Energiepass liest Zeilenblöcke; ein weiterer berechnet Referenz- und Näherungswerte, danach werden die ausgewählten Originalzeilen erneut eingelesen und vollständig nachgerechnet. Der Speicherbedarf umfasst Zeilenpuffer und Arrays proportional zur Zahl der Zeilen; nur die aktuelle Blockmatrix wird dekodiert. Synthetische Daten werden blockweise deterministisch erzeugt. Die `--block-rows`-Einstellung gehört zur Identität dieser synthetischen Stichprobe.

```powershell
py -3 verification/test63/head/stream.py --rows 262144 --cols 3072 --block-rows 256 --mode sign_selected --columns 1536 --local 8 --group 2048 --cap 2048
py -3 verification/test63/head/stream.py --q 'C:\private\q.npy' --scales 'C:\private\scales.npy' --query 'C:\private\query.npy' --present 'C:\private\present.npy' --mode two_bit_full --local 32 --cap 8192 --temperature 1 --top-k 20 --top-p 0.95 --min-p 0.005 --penalty 1.5
```

Die drei lokalen `.npy`-Arrays entsprechen `q`, `scales` und `query` oben; `present` ist optional. Sie werden, soweit möglich, lesend speicherabgebildet. Keine Gewichte oder Dateinamen werden ausgegeben. Ein Eingabevektor und eine Position je Lauf; das Werkzeug ist kein GGUF-Parser und ändert kein Modell. Die CPU-Referenz multipliziert Q8_0-Blockwerte und Skalen in Float32 und akkumuliert mit Float64. Das ist keine bitgenaue Nachbildung der HIP-Reihenfolge.

Filterfolge ist explizit: Temperatur, Top-k, Top-p mit einschließender Grenzzeile, Min-p, jeweils notwendige Renormalisierung. Präsenzabzug wirkt einmal je ID vor der Auswahl und vor der Referenz. Die Filter werden getrennt auf den vollständigen Kopf und die nachgerechnete Kandidatenliste angewendet. Ausgegeben werden abgedeckte **gefilterte Referenzmasse**, Überlappung `Σmin(p,q)` der beiden gefilterten Draft-Verteilungen und Maximum-Treffer. Damit ist p hier die vollständige Draft-Referenz, nicht das Zielmodell; der produktive Samplervertrag und eine möglicherweise andere Filterfolge bleiben unabhängig zu prüfen.

Ein einzelner synthetischer Vollformatlauf steht in `full_scale_synthetic.json`: 1.536 ausgewählte Spalten, acht Kandidaten pro 2.048 Zeilen, 1.024 Kandidaten insgesamt; das volle Maximum wurde verfehlt und die ausgewählten Zeilen stimmten bei der Nachrechnung überein. Zufallsdaten und CPU-Zeiten belegen weder Modellqualität noch GPU-Leistung. Für die Kombinationen 8/16/32 und 512/2.048/8.192 sind getrennte Läufe nötig; eine Obergrenze von 2.048 bedeutet nicht, dass die vorgeschalteten Gruppen tatsächlich so viele Kandidaten liefern.

## D1/H0 · Ein synthetischer Fall in voller Größe

`stream.py` verarbeitet den 262.144 × 3.072 großen Kopf blockweise. Für die Dateien `synthetic_2048_*.json` gilt je Modus `--rows 262144 --cols 3072 --columns 1536 --local 16 --group 2048 --cap 2048`. Bei nur 1.536 Vorzeichenspalten fehlt das Maximum, trotz korrekter Nachrechnung der 2.048 Kandidaten. `sign_full` und `two_bit_full` treffen es bei dieser Eingabe. Auch die 1.024 Kandidaten der ersten Teilspaltenprobe verfehlen es. Der Standardfilter dieser Einzelprobe ist kein Feldprofil. Ein einzelner synthetischer Vektor erlaubt keine Aussage zur Trefferquote mit Nano. Zielkopf, Modellsampling und KV bleiben unverändert.
