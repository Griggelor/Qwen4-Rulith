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
