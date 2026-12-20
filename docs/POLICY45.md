# Policy 45

`research/test45/policy45.h` enthält einen eigenständigen C++17-Controller ohne externe Abhängigkeiten. Er wählt pro Ausgabeschritt zwischen autoregressiver Ausgabe (AR, Tiefe 0) und einer Vorschlagstiefe von 1 bis höchstens 7. `choose(model, cap)` respektiert `cap`; bei 0 wird ausschließlich AR gewählt. Als Modell sind ausschließlich `arm::mtp` und `arm::dflash` zulässig. Der Aufrufer übergibt nur ein tatsächlich geladenes Modell und setzt dessen Kapazität andernfalls auf 0. Der Controller lädt und wechselt keine Modelle.

`use(source, width, model, model_cap)` entscheidet für einen konkreten Lookup-Kandidaten, ob dessen gemessene Kosten unter den Kosten der Modellwahl liegen. Die Funktion verändert keinen Zustand. Jeder Quelltyp und jede tatsächlich angebotene Breite besitzen eigene Messwerte. Eine unbekannte Quelle wird bei ihrer ersten Gelegenheit ausprobiert. Nach teuren Messungen steigt die Wartezeit bis zur nächsten Probe stufenweise; nach Ablauf bleibt die Probe bis zur nächsten Gelegenheit fällig. Bereits gemessene Quellen geben der Kalibrierung der Modellwahl Vorrang. Wiederholte Aufrufe von `use` im selben Zustand liefern dieselbe Antwort. Der Aufrufer entscheidet bei mehreren zulässigen Quellen über deren Reihenfolge.

Nach jedem ausgeführten Schritt muss `record(source, width, accepted, emitted, total_us)` genau einmal mit der tatsächlich ausgeführten Quelle und Breite aufgerufen werden. Für AR sind `source=arm::ar` und `width=0` zu verwenden. Bietet ein Modell weniger Vorschläge als angefordert, ist stattdessen `record_requested(source, requested, offered, accepted, emitted, total_us)` aufzurufen: Die Messung wird der angeforderten Tiefe zugerechnet, auch bei `offered=0`; `accepted` darf `offered` nicht überschreiten. `emitted` ist die Zahl der tatsächlich ausgegebenen Token und `total_us` die gesamte verstrichene Zeit des Schritts in Mikrosekunden, einschließlich Suche, Vorschlag, Verifikation und sonstiger Kosten. Auch erfolglose Sucharbeit gehört in die Kosten des danach ausgeführten Pfads. Ungültige Messungen, insbesondere null ausgegebene Token oder nicht positive Dauer, werden ignoriert. `accepted` ist die Anzahl angenommener Vorschläge und muss zwischen 0 und der angebotenen Breite liegen. Der Controller optimiert direkt die gemessene Gesamtdauer pro ausgegebenem Token; `accepted` dient nicht als Ersatz für die Zeitmessung.

Die Schätzung verwendet einen exponentiellen gleitenden Mittelwert je Quelle und Breite. Nach einer ersten Messung aller erlaubten Modellbreiten wählt der Controller normalerweise den günstigsten gemessenen Pfad. Wiederkehrende Proben verhindern, dass eine frühere Bewertung dauerhaft festgeschrieben wird, und erlauben die Anpassung an Kontextwechsel und veränderte Arbeitslast. Die Entscheidungen sind heuristisch und garantieren bei sehr schnellen Wechseln keine optimale Wahl. `reset()` verwirft alle Messungen und startet die Kalibrierung erneut; bei bekanntem abruptem Kontextwechsel kann der Aufrufer dies gezielt nutzen.

Testen aus dem Repository-Wurzelverzeichnis:

```sh
g++ -std=c++17 -Wall -Wextra -Werror -pedantic verification/test45/policy.cpp -o policy45-test
./policy45-test
```
