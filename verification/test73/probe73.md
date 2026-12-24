# Test73 · Separate HTTP-Probe der Kostenregler

[probe_http.py](probe_http.py) führt zuerst alle 15 Prozesse aus Test72 mit den zusätzlichen Schaltern `Q4R_TEST73=1`, `Q4R_COPY73=1` und `Q4R_MTP73=1` aus. Die alten Prüfungen für 161 Anfragen bleiben bestehen. Die Berichte von Test73 werden je Anfrage gegen Test72 und die tatsächlich gezählten Breiten abgeglichen. Der Vergleich mit Test72 endet vor `BEGIN73_COST`.

## Zusatzversuch

Zwischen `BEGIN73_COST` und `END73_COST` läuft ein eigener CPU-Prozess mit zwei Anfragen. Er nutzt dieselbe isolierte Reservierung wie der bisherige Fenstertest und den konstanten Entwurfskopf des letzten Positivtests. Nur das temporäre synthetische Zielmodell erhält andere Gewichte. Die drei Residualströme behalten die Eingabe, weil die Schreibgewichte der vier Updates null sind. Die Eingabematrix setzt für jede Position einer Kette eine eigene Spalte. Die Ausgabematrix bevorzugt dort genau den Nachfolger. Beide Anfragen müssen dieselben 90 Tokens in der richtigen Reihenfolge liefern. Der HTTP-Client vergleicht die vollständigen ID-Listen lokal. Der automatische Seed bleibt erhalten, die Zielauswahl verwendet wie bisher Top-k eins.

1. Ohne vorgegebene Viererschlüssel hat die Folge ausschließlich verschiedene Tokens. Die zugehörigen Schritte müssen den reinen MTP-Weg zeigen. Der konstante Entwurfskopf bevorzugt einen Wert außerhalb der Kette. Der Test verlangt mehr als die drei verwertbaren Beobachtungen aus der früheren Gesamtmatrix.
2. Im längeren Prompt folgen auf jeden der 45 Viererschlüssel eine passende Fortsetzung und vier falsche Werte. Die erste Ablehnung führt zur nächsten Entscheidung des Zielmodells. Theoretisch ist damit nach zwei Schritten der nächste Viererschlüssel verfügbar. Der Test verlangt mindestens sechs verwertbare schwache Kopierrunden. Restbudget, tatsächlich geprüfte Breiten, Zeitfilter und Ausweichwege bestimmen die erreichte Abdeckung.

`PASS73_COST` nennt die beiden Anfrage-IDs und die verwertbaren Beobachtungen. Die IDs gelten nur innerhalb dieses Prozesses. Die gewählten Breiten, Zahl der Vergleiche und Wechsel sind Messwerte. Fehlende Vergleiche oder Wechsel bedeuten fehlenden Nachweis für den jeweiligen Zweig. Ein erfolgreicher Vergleich der Ausgaben gilt für diese künstliche Kette. Die abgeschalteten Residualupdates machen sie ungeeignet für Aussagen über die Qualität der Zustandsrücknahme. Dafür bleiben die ursprünglichen Serverprüfungen maßgeblich. Die CPU-Probe liefert keine Aussage zur Geschwindigkeit oder GPU-Parität.

## Ergebnisse des Windows-Laufs

Der [separate Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51648972960) bestand alle 163 Anfragen. [Zusammenfassung](synthetic.json) und [Abgleich](reconcile73.py) trennen die 1.493 verifizierten Runden der bisherigen 15 Prozesse von den 76 verifizierten Runden der Zusatzaufgaben. Von 90 Ausgabetokens je Zusatzaufgabe entfallen teilweise mehrere auf eine Prüfung. Es gibt auch Ausgaben außerhalb der spekulativen Runden.

- Die ursprünglichen 161 Anfragen erzeugten drei reine MTP-Beobachtungen und keine vollständig vergleichbare schwache Kopie bei eingeschaltetem Regler.
- Die erste Zusatzaufgabe ergab 16, 8 und 8 reine Runden bei Breite eins, zwei und drei. Test72 verglich fünfmal alle Breiten. In den sieben Fällen mit unvollständiger Basis war kein zusätzlicher Paarvergleich zulässig.
- Die zweite Zusatzaufgabe ergab 44 direkte Kopierprüfungen. In den letzten beiden erlaubte das Restbudget nur noch vier und zwei Vorschläge. Diese sind von den 42 Reglerentscheidungen ausgeschlossen. Bei letzteren wurden 31 Zweier-, drei Dreier- und acht Fünferketten tatsächlich geprüft. In jeder Runde bestätigte das Ziel genau den ersten Vorschlag.
- [Unabhängige Nachrechnung](replay_cost.py) mit rationalen Zeitquotienten aus den vorherigen Runden bestätigt alle 42 Entscheidungen. Weil der Präfixertrag in dieser Aufgabe stets gleich ist, genügt hier der Zeitvergleich. In den Runden 8, 10, 26 und 42 änderte eine Vergleichsprobe die Länge. 30 Vergleiche waren regulär. In den Runden 22, 30 und 38 verkürzte Test73 die von der älteren Basis vorgesehene Fünferprobe auf zwei. Das zeigt zugleich ein Risiko. Verlängert sich später der korrekte Präfix, kann die seltener geprüfte Fünferoption verzögert reagieren.
- [Gegenproben](test_reconcile73.py) verwarfen zehn beschädigte Protokolle und den Tausch der Entscheidungen samt Kosten in Runde 11 und 14 bei vollkommen gleichen Summen. Eingabe für beide Skripte ist das vollständige synthetische Jobprotokoll über die Standardeingabe. Keine Feldlogs dafür verwenden.

## Kontrollserie mit denselben Aufgaben

Die [Windows-Matrix](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51650259442) prüfte die beiden Aufgaben in neun frischen Prozessen. Alle 18 Antworten mit zusammen 1.620 Tokens entsprachen vollständig der vorgegebenen Folge. [HTTP-Test](matrix_http.py) und [Messwerte](matrix73.json) verwenden die isolierte Test73-Serverfassung mit unterschiedlichen Schaltern. Die Bezeichnungen Test71 und Test72 stehen hier für die entsprechenden Regeln im selben Build.

| Regel | Angebotene Wörterbuchtokens in Aufgabe 2 | Reguläre Test73-Vergleiche |
|---|---:|---:|
| Test73 Fast | 117 | 30 |
| Test71 | 120 | 0 |
| Test72 | 118 | 0 |
| Nur Kopierwahl zurück auf Test72 | 118 | 0 |
| Nur MTP-Wahl zurück auf Test72 | 117 | 30 |
| Breite fest auf 1, 2 oder 3 | je 216 | 0 |
| Wörterbuch aus | Kein Wörterbuchbericht | 0 |

Jede feste Breite lief in der ersten Aufgabe genau 32-mal und ohne andere MTP-Breite. Die feste Vorgabe schaltet zugleich den Kopierregler ab. Die große Differenz bei der zweiten Aufgabe zeigt, weshalb die [Serienauswertung](series73.py) feste Breiten als gekoppelten Vergleich behandelt. Weniger angebotene Tokens allein beweisen weder weniger Gesamtkosten noch eine kürzere Antwortzeit. Der kleine CPU-Server bildet keine Radeon-Latenzen ab.

## Erreichbarkeit des Paarvergleichs

Der [weitere Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51650724655) verwendet [Schlüssel für hypothetische Fortsetzungen](sparse_http.py). Bei der Startbreite drei erzeugen die Schlüssel nach genau einem MTP-Vorschlag eine gemischte Kette. Eine solche Runde zählt bei der Wahl der Breite ausdrücklich nicht als reine Beobachtung. Die anderen Bedingungen einschließlich Haltezeit und Zulassung bleiben unverändert.

In je acht Anfragen mit und ohne Paarregel waren alle 1.440 Ausgabetokens korrekt. Bei null Schlüsseln lagen nach der Startphase bereits drei ausreichend belegte Breiten vor. Mit einem, zwei oder drei Schlüsseln blieben für Breite drei genau sieben, sechs oder fünf reine Runden. Die beiden anderen Breiten erreichten jeweils acht oder mehr Beobachtungen. Die sechs solchen Fälle mit eingeschalteter Regel führten zu je vier, insgesamt 24 Paarvergleichen. Es gab keinen Wechselvorschlag. Die Verteilung reiner und gemischter Runden je Aufgabe war in beiden Einstellungen gleich. [Einzelergebnisse ohne Inhalte](sparse73.json).

Die 24 Vergleiche sind Aufrufe der Regel. Das sind keine 24 unabhängigen Stichproben, ausgeführten Wechsel oder zusätzlichen Prüfungen. Bei der künstlichen Folge verwirft das Ziel jeden MTP-Start. Die bewusste positive Gegenprobe für Auswahl, Überstimmung und bestätigte Ausführung bleibt der [C++-Test mit vorgegebenen Kosten](width73.md). Für den Geräteversuch zuerst `pairs`, danach `proposed`, `selected` und `pure` prüfen. Ohne nachgewiesene Ausführung ist keine Wirkung des Wechsels belegt.
