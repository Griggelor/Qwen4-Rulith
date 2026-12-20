# Erweiterte Vorschläge für test45

`research/test45/advanced45.h` stellt in `q4r45` die Klasse `advanced` und den Rückgabetyp `proposal` bereit. Der Aufrufer verwendet sie erst, wenn die vorhandene exakte Suche keinen Treffer liefert. `find(n, cap, token, digit)` erhält die Zahl der aktuellen Tokens, die maximale Ausgabelänge und zwei Funktionen: `token(i)` liefert die Token-ID oder einen negativen Wert für eine Medien- oder ungültige Grenze; `digit(id)` liefert für ein als einzelne ASCII-Dezimalziffer dekodiertes Token den Wert 0 bis 9, sonst -1. Der Aufrufer muss solche Grenzen zuverlässig kennzeichnen. `n` enthält das aktuelle letzte Token.

Ein Vorschlag enthält höchstens sieben IDs. `count == 0` bedeutet keinen Vorschlag. `source` bezeichnet 1 für Skipgramm, 2 für Zähler und 3 für Suffix-Konsens. `distance` ist der Abstand zum verwendeten historischen Kontext, in Tokens; beim Zähler umfasst er beide erkannten Zahlen und ihren Trenner. `cap` begrenzt die Ausgabe, negative und null Werte liefern keinen Vorschlag.

Die Prüfung erfolgt in folgender Reihenfolge:

1. Zwei aufeinanderfolgende Dezimalzahlen, durch genau ein nichtnumerisches Token getrennt, ergeben einen Zählervorschlag. Das Ergebnis enthält den Trenner und die inkrementierte Zahl, einschließlich Übertrag und gegebenenfalls führender Nullen. Alle ausgegebenen Ziffern-IDs müssen im betrachteten Verlauf vorkommen; unbekannte Ziffern werden nicht aus Token-IDs errechnet. Eine Zahl darf höchstens sechs Zifferntokens umfassen. Passt der vollständige Vorschlag nicht in `cap`, wird er verworfen.
2. Für die aktuellen letzten beiden Tokens `x y` wird das nächste historische Muster `x ? y z` gesucht. Die Rückgabe beginnt mit `z` und kann weitere Tokens aus dem historischen Verlauf enthalten, ohne den aktuellen Kontext zu überschneiden.
3. Mindestens zwei historische Vorkommen desselben Suffixes (bis zu drei Tokens) müssen sich über die Fortsetzung einig sein. Die Ausgabe endet bei der ersten Abweichung oder bevor sie den aktuellen Kontext erreicht.

Die Suche liest höchstens die letzten 512 Tokens und stoppt an der ersten Grenze. Alle Daten liegen lokal im Aufruf, der Speicherbedarf und die Arbeit pro Anfrage sind konstant begrenzt. Es gibt keinen sitzungsübergreifenden Zustand oder Cache; fortlaufende Anfragen, gekürzte oder extern geänderte Kontexte werden jeweils neu eingelesen. `reset()` ist für die einheitliche Integration vorhanden und daher zustandslos. Eine Grenze darf nicht als gültige ID kodiert werden, auch nicht innerhalb eines Medienblocks.

Test: `g++ -std=c++17 -Wall -Wextra -Werror -pedantic repo/verification/test45/advanced.cpp -o advanced-test && ./advanced-test`.
