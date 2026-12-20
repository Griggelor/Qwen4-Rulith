# Test51 · Zwei Vorschlagszweige in einem Zielbatch

**32 von 32 Fällen bestanden.** Der [Windows-Lauf](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50689115490) verwendet die unveränderte Bibliothek aus dem verifizierten Test49-Paket. Der [separate Prüfer](../verification/test51/fork.cpp) läuft auf CPU mit [synthetischen Muse- und Nano-Gewichten](../verification/test51/fork.py). Er ist kein Bestandteil des ausgelieferten Servers.

## Ablauf

1. Eine direkte Greedy-Fortsetzung als Vergleich bestimmen. Für jede Variante einen frischen Modellzustand aus demselben Prompt aufbauen.
2. Den gemeinsamen Präfix in eine zweite Sequenz übernehmen. Je zwei Vorschläge mit gleicher Breite in einem Aufruf von `llama_decode` prüfen. Die getrennten Sequenznummern verhindern, dass ein Zweig die abweichenden Tokens des anderen sieht.
3. Pro Zweig die bestätigten Tokens bis zur ersten Abweichung zählen. Den längeren Präfix auswählen. Bei Gleichstand erhält der erste Zweig den Vorzug. Das nächste Token stammt aus dem Zielmodell.
4. Den verworfenen Zustand entfernen. Im verbleibenden Zweig bei Teilannahme den nicht bestätigten Rest abschneiden. Kann die Speicherverwaltung das nicht, den bestätigten Präfix neu berechnen. Die letzte gültige Position beider Sequenzen prüfen.
5. Das Korrektur- beziehungsweise Bonustoken und zwei folgende Zielentscheidungen gegen die ursprüngliche Greedy-Fortsetzung vergleichen.

## Ergebnis

| Kleines Zielmodell | Fälle | Direkte Kürzung | Neuaufbau nach Teilannahme |
| --- | ---: | ---: | ---: |
| Muse | 16 | 8 | 0 |
| Nano | 16 | 0 | 8 |

Je Modell wurden Breiten 1, 3, 5 und 7 mit vollständigem erstem oder zweitem Treffer, gleich langen Teiltreffern sowie Ablehnung an Position eins geprüft. Die Fälle mit voller Annahme benötigen keine Kürzung. Die Breite sieben bei diesem isolierten Zieltest erhöht keine MTP- oder Dualgrenze.

**Grenze des Nachweises.** Die Vorschläge werden absichtlich aus der Referenz konstruiert. Die Prüfung verwendet echte Modellzustände und gemeinsame Verifikation, keine realen Drafter. Sie ersetzt nicht die Auswahl im Server. Dort bleiben Budget, Stop, Streaming, Grammatik, Fortsetzung beider Köpfe und die Kosten des Neuaufbaus zu integrieren und zu prüfen. Die [frühere Referenz mit kalten Einzelaufrufen](BRANCH48.md) bleibt für Sonderfälle erhalten. Ein Leistungsgewinn wurde nicht gemessen.
