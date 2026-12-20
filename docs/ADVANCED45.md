# Erweiterte Wörterbuchvorschläge

Die [Suche](../research/test45/advanced45.h) liest höchstens die letzten 512 Tokens einschließlich des aktuellen Tokens. Ungültige IDs und Steuerzeichen bilden Grenzen. Der Algorithmus speichert keine Historie zwischen Anfragen. Die ältere exakte Indexsuche kann weiter zurückgreifen. Die Zusatzverfahren greifen erst, wenn exakte Suche, Lexikon und Phrasenvergleich keinen Treffer liefern.

| Verfahren | Fall | Begrenzung im Server |
| --- | --- | --- |
| Zähler | Zwei aufeinanderfolgende Dezimalzahlen mit einem Trenn-Token ergeben den Trenner und die nächste Zahl. Überträge und führende Nullen bleiben erhalten. | Höchstens sechs einzelne Ziffern pro erkannter Eingabezahl. Jede ausgegebene Ziffer muss als einzelnes Token beobachtet worden sein. Das vollständige Ergebnis muss in drei Vorschläge passen. |
| Skipgramm | Für die letzten beiden Tokens `x y` wird die nächste frühere Folge `x ? y z` gesucht. | Nur `z` anbieten. Keine überlappende Fortsetzung. |
| Suffix-Konsens | Mindestens zwei frühere Vorkommen des letzten Suffixes stimmen über die Fortsetzung überein. | Bis zu drei Vorschläge. Bei der ersten Abweichung endet die Übereinstimmung. |

Das Zielmodell prüft die gewählte Folge. Ein Treffer im Wörterbuch ist noch keine Annahme. Der Beobachtungsmodus unterdrückt die Verwendung, während die Suche weiterläuft. Nur die tatsächlich ausgeführte Quelle erhält die Zeitmessung. [Quellensteuerung](POLICY45.md) und [Auswertung](../verification/analysis45/README.md) erklären die Kosten.

Die [Tests](../verification/test45/advanced.cpp) verwenden absichtlich nicht aufeinanderfolgende Token-IDs für Ziffern. Für mehrstellige Zahlentokens oder unbekannte Ziffern wird keine willkürliche ID konstruiert. Ein ausführlicheres Beispiel zur Herkunft der Idee steht in der [Roadmap](ROADMAP.md).
