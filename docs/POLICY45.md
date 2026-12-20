# Wie Test45 die Vorschlagsquelle wählt

Die Steuerung arbeitet pro Textanfrage. Sie ändert keine Modellgewichte und lädt keine Köpfe nach. Für einen passenden Einzelkopf wählt sie zwischen einem Schritt des Zielmodells und den freigegebenen Tiefen des geladenen Kopfes. Für das [Flash-Trio](DUAL45.md) trifft die vorhandene paarweise Steuerung die Modellwahl. Das Wörterbuch kann anschließend eine eigene, direkt verifizierbare Folge anbieten.

## Einzelner Modellkopf

1. Die Engine ermittelt die nutzbare Breite aus Konfiguration, Laufzeitlimit, Slot-Tabelle, Batch, Microbatch, Restkontext und Ausgabebudget. Bei einem Null-Limit entfällt der Vorschlag. Die gesonderte Kopiergrenze aus Test43 berücksichtigt zusätzlich Rücknahme und reservierte Ausgabezeilen.
2. Nach der Kalibrierung von Zielmodell und zulässigen Tiefen gewinnt die niedrigste geschätzte Zeit je ausgegebenem Token. Alle 16 Entscheidungen prüft der Controller reihum erneut eine Variante. Bei Überschreiten einer 32.768er-Kontextgrenze beginnt die Kalibrierung erneut.
3. Eine exakte Kopie hat bei der Suche Vorrang vor Lexikon, Phrase und [Zusatzverfahren](ADVANCED45.md). Jedes neue Paar aus Quelle und Breite bekommt einen ersten Versuch. Teure Kandidaten warten vor der nächsten Probe zunehmend länger, höchstens 512 Entscheidungen. Eine seltene Quelle kann die nächste Gelegenheit nach Ablauf ihrer Wartezeit nutzen.
4. Eine Runde umfasst auch die Suche, die Berechnung des Drafters und die Zielprüfung. Wenn eine Rücknahme erneute Verarbeitung erfordert, wird das Ergebnis erst danach gewertet. Die Statistik rechnet eine leere oder verkürzte Modellantwort der ursprünglich angeforderten Breite zu. Eine Wörterbuchrunde trainiert ausschließlich ihre eigene Quelle.
5. Die erste Beobachtung bestimmt den Startwert. Spätere Beobachtungen gehen mit Gewicht 0,2 in den gleitenden Mittelwert ein. Bei ungültiger Zeit oder fehlender Ausgabe wird kein neuer Kostenwert gelernt.

Eine dauerhaft seltene oder teure Suche kann trotz hoher Annahmequote die gesamte Antwort verlangsamen. Die Auswahl begrenzt die Verwendung der Vorschläge, die Suche selbst verursacht weiterhin Aufwand. Vergleiche deshalb auch den Lauf mit vollständig deaktiviertem Wörterbuch. Die Heuristik gibt keine Geschwindigkeitsgarantie.

[Implementierung](../research/test45/policy45.h) · [Integration](../research/test45/realtime45.h) · [Host-Tests und Logauswertung](../verification/analysis45/README.md)
