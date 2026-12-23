# R6 · Prefill im R5-Bildchat

[Auswerter](../verification/test63/metrics/r6_prefill.py) · [Feldbefund](FIELD63R5.md) · [Roadmap](ROADMAP.md)

Das lokale Werkzeug ordnet die Positionsgrenzen eines seriellen Slots den Text- und Bildblöcken zu. Für die Textzeit zählen nur lückenlos abgedeckte Abschnitte mit zwei Zeitgrenzen ohne Medienarbeit dazwischen. Die Wandzeit umfasst auch Host und MTP. Client-TTFT bleibt unbekannt. Ein Sprung, eine Überlappung oder ein fehlender Zeitstempel darf keine vollständige Zeitmessung ergeben.

Im langen Prompt decken 58 Textintervalle 106.305 Positionen in 94,663 s ab, gewichtet rund 1.123 Positionen/s. Dazu kommen neun Bilder mit 7.017 Positionen. Drei GPU-Versuche dauern 5,970 s. Die CPU-Wiederholung einschließlich Ladezeit braucht 24,441 s, sechs weitere CPU-Projektionen 110,143 s und die neun Bildübernahmen 8,423 s. Rund 60 ms bleiben außerhalb dieser Zeitgrenzen. Die 2.048 wiederverwendeten Positionen zählen nicht zum Prefill. In der späteren Anfrage mit dem Zusatzbild fehlen für die ersten zwei neuen Positionen die Hidden-Marker. Die Serverbilanz stimmt, die feine Zeitabdeckung bleibt dort unvollständig.

| Startposition im Intervall | Textpositionen | Sekunden | Positionen/s |
|---|---:|---:|---:|
| 0 bis 32.767 | 30.720 | 24,643 | 1.246,61 |
| 32.768 bis 65.535 | 30.159 | 26,565 | 1.135,27 |
| 65.536 bis 98.303 | 29.453 | 27,654 | 1.065,04 |
| 98.304 bis 131.071 | 15.973 | 15,801 | 1.010,92 |

Die verkürzten Blöcke verteilen sich ungleich. Der letzte Block mit 521 Positionen endet bei 115.370 und braucht inklusive Samplerinitialisierung 699,708 ms. Die Kurve allein erklärt keinen bestimmten Kernel. P0 benötigt fünf separate Tiefen mit je 2.048 frischen Zeilen. Die R6-Proben trennen Produktformen im selben Messlauf. Für P1 bis P4 erst Häufigkeit, Quantisierungsanteil, Verteilung der Reste und Speicherreserve prüfen.

Das P6-Budget bei 134.073 frischen Bildchat-Positionen beträgt 53,629 beziehungsweise 44,691 s für 2.500 beziehungsweise 3.000 Positionen/s. Bei reinem Text und 131.072 Positionen sind es 52,429 beziehungsweise 43,691 s. Der R5-Textanteil allein dauert länger. Der genaue Abstand braucht einen Kaltlauf.

```sh
python verification/test63/metrics/r6_prefill.py PRIVATE_SERVERLOG
```
