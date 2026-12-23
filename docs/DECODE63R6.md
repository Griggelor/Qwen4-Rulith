# R6 · Kosten je MTP-Tiefe

[Auswerter](../verification/test63/metrics/r6_decode.py) · [Host- und GPU-Zuordnung](../verification/test63/metrics/r6_trace.py) · [OmegaLoop](OMEGALOOP63.md)

Die sieben abgeschlossenen R5-Anfragen liefern 3.972 Folgetokens in 1.948 Dreier-Runden und 130,807 s. Die erste Position je Antwort bleibt außen vor. Einschließlich Kurzchat ergeben sich 30,37 Tokens/s bei 2,039 Folgetokens und 67,15 ms je Runde. Die sechs langen Antworten allein erreichen 31,09 Tokens/s bei 2,150 und 69,15 ms.

Von 5.844 Angeboten wurden 2.024 angenommen. 1.689 wurden an tatsächlich erreichten Positionen abgelehnt. 2.131 lagen hinter einem früheren Abbruch. Dieser letzte Wert ist keine Zeitersparnis. Bei unveränderten 67,15 ms ergäben selbst vier Folgetokens in jeder Runde nur 59,57 Tokens/s. Das Forschungsziel erfordert deutlich kürzere Runden oder mehr Ausbeute.

## Wann sich kürzere Ketten lohnen könnten

Für eine kürzere Kette ziehen wir die beobachteten Treffer aller weggelassenen Tiefen ab. Die Rundengrenzen bleiben in dieser Rechnung konstant. Die reale Verteilung kann sich mit der Breite ändern. Die Schwelle für einen Vorteil liegt bei `C_neu < C_voll × Y_neu / Y_voll`.

| Breite | Folgetokens je Runde insgesamt | Schwelle insgesamt | Schwelle im langen Chat |
|---|---:|---:|---:|
| 0 | 1,0000 | 32,93 ms | 32,17 ms |
| 1 | 1,6057 | 52,88 ms | 52,89 ms |
| 2 | 1,9061 | 62,77 ms | 64,04 ms |
| 3 | 2,0390 | 67,15 ms Referenz | 69,15 ms Referenz |

Für OmegaLoop bringt der dritte Vorschlag im gesamten Datensatz 0,1330 Folgetokens pro Runde. Der Mehraufwand gegenüber einer Zweierkette dürfte unter diesen Annahmen höchstens rund 6,98 % ihrer Zeit betragen. Für den langen Chat sind es 240 zusätzliche Treffer in 1.510 Runden. Vor einer Aktivierung feste Breiten messen, Wechselkosten einrechnen und getrennte Kalibrierungs- und Prüfaufgaben verwenden.

Der Tiefenauswerter verlangt durchgehend eine feste MTP-Breite. Er verwirft uneindeutige Quellen und widersprüchliche Zähler. Die R5-GPU-Proben haben noch keine Phasenzeitstempel. R6 verbindet die protokollierte GPU-Rücklesung mit einem eindeutigen Zeitfenster des Hosts. Überlappung, Replay, falsche Breite oder fehlende Marker liefern keine Zuordnung. Eine Rücklesung belegt den Zeitpunkt der Messung. Asynchrone Arbeit kann außerhalb des Fensters liegen.

```sh
python verification/test63/metrics/r6_decode.py PRIVATE_SERVERLOG
python verification/test63/metrics/r6_trace.py PRIVATE_SERVERLOG
```
