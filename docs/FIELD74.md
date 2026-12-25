# Test74 · Nano im Studio auf der Radeon 8060S

25.12.2026 · [Test71](FIELD71.md) · [Versuchsaufbau](TEST74.md) · [Roadmap](ROADMAP.md) · [Crucible](CRUCIBLE75.md)

**32,99 Folgetokens/s im langen Verlauf, 1.031,48 frische Positionen/s im großen Prompt.** Der HIP-Versuch ist tatsächlich gelaufen. Die häufigsten Zielprüfungen dauern im Median fast genauso lange wie in Test71. Bei den langsamsten Aufrufen ist eine Verbesserung sichtbar. Ob die Abfrage selbst hilft, bleibt offen.

## Messbasis

Je ein Fast-Prozess auf der 8060S. Nano UD-Q4_K_XL mit separatem Q8_0-MTP-Kopf, ein Slot mit 262.144 Plätzen, Batch und Microbatch 2.048, Temperatur 1, Top-k 0, Top-p 1, Min-p 0,01, Presence Penalty zuerst 0 und danach 1, automatischer Seed. Serverstände 54f5b154 und 8929bf9a. Gleiche protokollierte Eingabegrößen in den ersten beiden Anfragen. Weder identische Tokenfolgen noch identische Last, Takte oder Leistungsgrenzen sind belegt. Andere Folgeturns, mehrere Änderungen seit Test71. Keine isolierte Wirkung aus den Deltas ableiten.

| Messung | Test71 | Test74 | Änderung der Rate |
|---|---:|---:|---:|
| 6.001 frische Textpositionen, Positionen/s | 1.339,94 | 1.363,82 | +1,78 % |
| Erste Antwort, Folgetokens/s | 38,64 | 29,94 | −22,50 % |
| 113.322 neue Positionen mit neun Bildern, Positionen/s | 1.020,83 | 1.031,48 | +1,04 % |
| Ab Antwort 2, Folgetokens/s | 32,36 | 32,99 | +1,97 % |
| Gesamtlauf, Folgetokens/s | 33,64 | 32,84 | −2,40 % |

Wie in Test71 jeweils Summe der erzeugten Tokens abzüglich eines ersten Tokens pro Antwort, geteilt durch die Summe der Generierungszeiten. Keine Nutzerpausen, Werkzeuglaufzeiten oder Promptzeiten. Test74 insgesamt 6.193 Folgeschritte in 188,606 s. Alle 17 Antworten vollständig gestreamt, alle 3.298 Runden zeitlich zugeordnet. Antworten 1, 2 und 5 enthalten Prefill-Kalibrierung. Die übrigen 14 mit Beobachter erreichen 5.360 / 163,092 s = 32,86/s. Der Vergleich oben umfasst diagnostisch auch die Kalibrierung.

### Weshalb der Einstieg deutlich langsamer wirkt

Die erste Antwort umfasst 293 statt 1.285 Tokens. Die Zeit pro Runde sank leicht von 48,03 auf 47,57 ms. Der Ertrag fiel von 1,855 auf 1,424 Schritte pro Runde. Annahme 592/1.004 gegenüber 87/281. Direkte Kopien brachten vorher 228/250, diesmal 0/5 plus ein gemischtes Suffix. Auch beim reinen Einzelvorschlag fiel die Annahme von 305/570 auf 54/148. Das erklärt den Einbruch rechnerisch. Ursache der anderen Antwort und ein möglicher Einfluss der Auswahlregeln bleiben offen.

### Lange Sitzung und Wörterbuch

16 statt 10 Antworten, letzte Belegung 132.205 statt 123.526. 3.093 Prüfungen plus 2.808 angenommene Vorschläge ergeben 5.901 Folgeschritte in 178,855 s. Annahme 50,18 % gegenüber 49,54 %. Zeit pro Prüfung 57,83 statt 59,35 ms, Ertrag 1,908 statt 1,921. Letzte Antwort 1.033 Tokens mit 31,28/s. Das Maximum von 43,32/s stammt aus nur 60 Tokens.

- Direkt 518/1.121, dazu 30/64 Wörterbuchsuffixe. Die 52 bestätigten MTP-Präfixtokens der gemischten Runden separat zählen. Insgesamt 548/5.901 = 9,29 % gegenüber 8,99 % in Test71.
- Bei langen Treffern mit fünf Vorschlägen 173/350 bestätigt und 20,49 ms je Schritt. Bei kurzen Treffern mit fünf Vorschlägen 181/505 und 27,25 ms. Kurze Zweier- und Dreierangebote kamen auf 24,94 und 24,23 ms. Reines MTP mit 1/2/3 Angeboten auf 30,64/31,60/32,07 ms. Schritte umfassen den Basisschritt und den bestätigten Teil. Unterschiedliche Ausgangslagen je Gruppe verbieten eine pauschale Breitenvorgabe.
- COPY73 meldet 168 geeignete Fälle, 48 bereit und sechs Änderungen. MTP73 meldet 21 Paare und keine eigene Umwahl. Acht Auswahlen der älteren Stufe 72 separat halten. JIT im ganzen Lauf acht exklusive Treffer bei 674 Prüfungen im Beobachtungsmodus. Die Aktivierung allein belegt keinen Durchsatzgewinn.

## Was die Zeit kostet

Im langen Verlauf 28,551 s vor der Zielprüfung, 138,798 s währenddessen, 9,563 s danach und 1,942 s außerhalb. Die Zielzeit einschließlich Wartezeit umfasst 77,60 % des Decode. Davon entfallen nach den separaten Host-Zeitfenstern 126,668 s auf 2.917 Aufrufe mit 2–4 Zeilen. Die beiden Zeitquellen sind unterschiedlich gerundet.

| Zielzeilen | Anzahl Test74 | Median Test71 → Test74 in ms | P95 Test71 → Test74 in ms |
|---|---:|---:|---:|
| 2 | 1.593 | 39,25 → 39,35 | 54,01 → 48,89 |
| 3 | 844 | 43,58 → 43,83 | 59,00 → 54,13 |
| 4 | 480 | 47,36 → 47,60 | 64,02 → 58,49 |
| 6 | 171 | 71,52 → 68,72 | 91,64 → 82,69 |

Jeweils SPAN63R6 für target ab Runde 1, P95 als Wert am nullbasierten Index floor(0,95 × Anzahl). Die fünf Aufrufe mit fünf Zeilen reichen für keine belastbare Aussage. Im gemeinsamen Bereich bis Position 123.526 liegen die Test74-Mediane für 2/3/4 Zeilen bei 39,21/43,45/46,87 ms.

### Breitenwechsel innerhalb einer Antwort

Nach jedem Wechsel auf 2–4 Zielzeilen nur Folgen mit mindestens drei gleich breiten Aufrufen nehmen, keine erste Folge einer Antwort. Pro Folge die ersten drei Zielzeiten vergleichen. Das vermeidet einen Vergleich zwischen verschiedenen Breiten. In Test71 war die erste Prüfung schon in 149 von 152 solchen Folgen langsamer als die dritte.

| Zeilen | Folgen | Median 1 / 2 / 3 in ms | Erste langsamer als dritte |
|---|---:|---:|---:|
| 2 | 105 | 46,02 / 49,48 / 39,18 | 103 |
| 3 | 58 | 50,99 / 54,01 / 43,50 | 57 |
| 4 | 35 | 54,25 / 55,91 / 46,99 | 34 |

194/198, ohne Kalibrierung 179/183. Die Summe aus erster plus zweiter minus zweimal dritter Dauer beträgt 2,695 s einschließlich negativer Beiträge. Ersetzte man nur in diesen Folgen die ersten beiden Zeiten durch die dritte, ergäben sich 33,50/s. Das ist eine Sensitivitätsrechnung. Die Auswahl schließt kurze Folgen aus. Graphaufbau, Capture, Wiederverwendung und andere Effekte müssen pro Runde getrennt werden. Keine Zusage einer Einsparung.

### HIP und Test75

**OBSERVED.** Fast, active=1, query=1, metrics=0. Letzter kumulativer Stand mindestens 2.688 Wiederholungen, davon 2.688 busy, 0 ready. Das ist eine einmalige Statusabfrage nach dem Start. Sie liefert keine Wartezeit. 2.687 nachfolgende D2H-Beobachtungen, die letzte Wiederholung ist am Messpunkt noch offen. 35 von 45 einzeln gemeldeten Wiederholungen lassen sich im strengen Prüfer einem gültigen Zielaufruf zuordnen. Zehn bleiben unbestätigt. Keine Hochrechnung der Stichproben auf einzelne Runden. GPU-Timeline im Fast-Profil aus.

**Nächste Schritte.** Base gegen Fast bei gleicher Last isolieren. In Test75 Wechselkosten und kontinuierliche Aufrufe getrennt messen. QKV und späte W2-Ladung bei 2–4 Zeilen einzeln prüfen. Für 35/s fehlen bei gleichem Ertrag 10,255 s bzw. 3,32 ms pro Runde. Dafür müsste bei sonst gleichen Kosten die Zielzeit um 7,39 % sinken. Vor einer Übernahme Geräteparität, reale Aufgabenergebnisse und alternierende Paare nach [Protokoll](TEST74.md) verlangen.

## Prefill und Stabilität

[Positionsvergleich](../verification/analysis69/paired.py) bestanden. 2.048 alte Positionen, 106.305 frische Textpositionen, 7.017 neue Bildpositionen, 58 identische Textblockgrenzen und neun übereinstimmende Bildintervalle.

| Sekunden | Test71 | Test74 |
|---|---:|---:|
| 48 volle Textblöcke | 81,195 | 80,436 |
| 10 Restblöcke | 8,257 | 8,084 |
| Bildaufbereitung | 13,956 | 13,839 |
| Bildpositionen im Sprachmodell | 7,261 | 7,154 |
| Sonstiges | 0,342 | 0,350 |
| Gesamt | 111,010 | 109,863 |

45/48 volle Blöcke schneller, Median der paarweisen Differenz −15,04 ms. Volle Blöcke binden 73,21 % der Zeit. Ihre Mediane steigen in vier 32.768er-Bändern von 1,537 über 1,633 und 1,770 auf 1,872 s. Das NextN-Fenster von 84,827 s enthält mögliche Wartezeit auf frühere Arbeit und überschneidet sich mit den Blockzeiten. Für 1.100/s fehlen 6,843 s. Im nächsten Vergleich volle Blöcke nach Tiefe auswerten.

- 12/12 Bildbatches erfolgreich auf GPU, keine Rettung eines ganzen Batches auf CPU. Die CLIP-Warnung zu IM2COL bleibt. Drei weitere Bilder mit 719, 719 und 1.025 Positionen. Keine nichtendlichen Werte an den Projektionsmesspunkten. Ein bzw. 30.054 mögliche FP16-Überläufe am Eingang bzw. Ausgang. BF16/FP32 beibehalten.
- Ab Antwort 3 entspricht der Cache jeweils der gesamten letzten Belegung. Keine abgebrochene oder abgeschnittene Antwort. 16 freigegebene Werkzeugaufrufe in 15 Antworten. Externe Wirkungen ungeprüft. Größter lokaler Messwert 67.273 MiB, kleinste freie HIP-/Host-Werte 39.330/10.380 MiB. Doppelte Ladeoption mit effektivem Modus none. Studio beendet den Prozess mit Exit 1 erst nach Leerlauf und erfolgreichem Speichern.
- **PASS für Offline-Auswertung.** Rohdaten privat halten. Die folgenden Befehle verwenden lokale Platzhalter. Drei synthetische Tests bestanden. Vier veränderte Kopien des echten Laufs wurden abgewiesen, jeweils mit fehlendem Schritt, falscher Zeilenzahl, Abbruch oder widersprüchlichem Replay-Zähler. **NOT_RUN** für gepaarte Wirkung, GPU-Parität und neue Test75-Kernel.

```sh
python verification/test74/field74.py Fast74.log
python verification/analysis69/paired.py Fast71.log Fast74.log
python verification/analysis74/width.py Fast74.log
python -m unittest discover -s verification/analysis74
```
