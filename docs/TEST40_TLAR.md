# Test40 · TLAR als Vergleichsspur

Die Versuchsspur untersucht Antwort-Token von Nano/MTP und Muse/DFlash-2. Sie verändert weder Entwürfe noch Sampler oder Zielmodell und kann daher keinen Geschwindigkeitsgewinn belegen. Sie startet für eine geeignete Einzelanfrage automatisch. `Q4R_TLAR40=0` schaltet sie ab. Andere Modelle und ungeeignete Anfragen bleiben außen vor.

Die Spur übernimmt ausschließlich durch `process_token` bestätigte Token der aktuellen Antwort. Kontroll- und Endtoken markieren Grenzen. Der Ring hält höchstens 16.384 Token. Erst bei der ersten Abfrage wird der Index angelegt. Vier maskierte Dreierschlüssel für einen Vierer-Kontext erlauben höchstens eine abweichende Token-ID. Jeder Hash-Treffer wird anhand der tatsächlichen IDs geprüft, doppelte Fundstellen werden entfernt. Je Hash-Bucket bleiben höchstens acht jüngste Fundstellen. Dieses feste Budget kann Treffer gegenüber der linearen Offline-Referenz aus Test39 auslassen. Nur vollständig bestätigte historische Fortsetzungen mit drei Token werden betrachtet.

Die Abfrage folgt dem vollständigen Fehlschlag der vorhandenen exakten, Lexikon- und Phrasenquellen. Ein vorhandenes Angebot oder aktives Sperrintervall unterdrückt sie auch dann, wenn die normale Steuerung das Angebot nicht verwendet. Vier rein diagnostische Alternativen werden unabhängig verglichen. Die Kriterien sind ein exakter Vierer, die jüngste Stelle mit höchstens einer Abweichung, zusätzlich ein identisches letztes Token sowie eine Übereinstimmung von mindestens zwei der vier jüngsten solchen Stellen. Die Kandidaten verlassen die Vergleichsspur nie. Sie werden bei nachfolgend bestätigten Ausgaben bis zum ersten Fehler oder höchstens drei Token tief bewertet. Ein Abbruch vor dieser Entscheidung zählt als unvollständig.

`Q4R_TLAR40` protokolliert je Anfrage Modell, Suchzahl, Hash-Kollisionen und die CPU-Zeit für Suche einschließlich Indexaufbau sowie Aufnahme. Vier weitere Zeilen geben numerisch Variante 0–3, Angebote, korrekte und falsche erste Token, die Summe korrekter Präfixtoken sowie abgeschlossene und unvollständige Vergleiche an. Korrekte erste Token werden außerdem nach Zieltoken, bestätigtem MTP-/DFlash-Entwurf, bestehender Textquelle und Replay aufgeteilt. Das ist eine Überlappungszählung, kein Nachweis eingesparter Arbeit. Es werden keine Token-IDs, Prompts oder Antworttexte protokolliert. Die Summe korrekter Präfixe ist keine Zahl eingesparter GPU-Token. Beim Abschluss werden Ring, Index und ausstehende Kandidaten gelöscht. Beim Slot-Reset auch bei Fehler oder Abbruch wird der gesamte Zustand freigegeben. Keine Daten werden zwischen Anfragen übernommen.

### CPU-Prüfung ohne Modell

```sh
c++ -std=c++17 -O2 -Wall -Wextra -Werror -I research/test40 verification/test40/tlar_test.cpp -o tlar_test
./tlar_test
```

Die Probe deckt exakte und tolerante Treffer, Fehler, Spezialtoken-Grenzen, begrenzten Ring, Abstimmung und unvollständige Vergleiche ab. Für Aussagen über Qualität, Laufzeit und Wechselwirkungen mit MTP/DFlash-2 sind gepaarte reale Modellläufe erforderlich.
