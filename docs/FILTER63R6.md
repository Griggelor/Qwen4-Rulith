# R6 · Grenzen der Q8_0-Auswahl

[CPU-Referenz](../verification/test63/head/filter_r6.py) · [Regressionen](../verification/test63/head/test_filter_r6.py)

Der Schattenversuch für D0/D2/D5/H1 liest echte Q8_0-Blockformate mit synthetischen Werten. Die Positivliste gilt für einen mathematischen Modellfall mit Temperatur 1, Top-p 1, Top-k aus und Min-p exakt 1/200 in der Reihenfolge Temperatur, Top-p, Min-p. Keine Strafen, keine Grammatik, keine Rohlogits, Mindestanzahl eins und bekannter RNG-Vertrag. Bei unbekannter Reihenfolge, uneindeutiger Schwelle, Gleichstand unter Kandidaten, ungültigen Werten oder Platzmangel wird vor jeder Ziehung abgebrochen. Der Versuch verändert keinen Zufallszustand.

Je 32 int8-Werte verwenden eine endliche, auch negative binary16-Skala. Pro Block begrenzt `abs(Skala) × max_abs_Rest × sum(abs(Eingabe))` die Abweichung des Skalarprodukts. Der Rest ergibt sich aus der Differenz zur jeweiligen Näherung. Die rationale Atanh-Reihe mit eingeschlossenem Rest begrenzt den Logarithmus der Min-p-Schwelle. Nur wenn die obere Logitgrenze unter der unteren Grenze des Maximums plus unterer Logarithmusgrenze liegt, entfällt eine Zeile. Alle übrigen Zeilen werden vollständig nachgerechnet. Eine unabhängige Vollrechnung prüft alle Grenzen, Kandidatenwerte und überlebenden IDs.

Vier Abfragen mit 96 Zeilen und je 64 Werten aus zwei Blöcken, Zufallsstart 6316. Jeweils eine Zeile überlebt den Filter.

| Modus | Kandidaten je Abfrage | Idealisierte erste Lesung | Vollständige Nachrechnung | Summe | Volles Q8_0 |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 Bit | 96 / 96 / 96 / 96 | 1.344 B | 6.528 B | 7.872 B | 6.528 B |
| 2 Bit | 95 / 96 / 96 / 95 | 2.112 B | 6.460–6.528 B | 8.572–8.640 B | 6.528 B |
| 6+2 | 1 / 5 / 4 / 5 | 5.184 B | 68–340 B | 5.252–5.524 B | 6.528 B |
| 7+1 | 1 / 1 / 1 / 2 | 5.952 B | 68–136 B | 6.020–6.088 B | 6.528 B |

Das Modell zählt pro Block die gepackten Bits, zwei Skalenbytes und ein Byte für die Restschranke. Die Nachrechnung zählt 34 Byte je Block einer Kandidatenzeile. Der Python-Test selbst liest sämtliche Originaldaten. Die Tabelle lässt Eingaben, IDs, Aufbau, Ausnahmen, Sync und Zwischenpuffer offen. Bei 1 und 2 Bit übersteigt schon die optimistische Summe das Vollprodukt. 6+2 und 7+1 benötigen echte Gewichte, die effektive HIP-Akkumulationsreihenfolge und vollständige Korrekturmasse vor einer weiteren Entscheidung. Die Regel gilt weder als Nachweis der realen Samplerfolge noch als Freigabe zur Änderung der Zielverteilung.
