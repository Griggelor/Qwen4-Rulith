# Test71 · Erster Studio-Lauf auf der Radeon 8060S

24.12.2026 · [Gesamtroadmap und Test72](ROADMAP.md) · [Stand der 49 Aufgaben](COVERAGE71.md) · [Test71 und Paketprüfung](TEST71.md) · [Vergleich Test69](FIELD69.md) · [Bereinigte Zähler](../verification/analysis71/session.json)

**Der große Prompt braucht 4,366 Sekunden weniger als in Test69. Alle 48 vollen Textblöcke sind schneller.** Die Ausgabe im langen Verlauf erreicht 32,36 Tokens/s. Lange Übereinstimmungen helfen erheblich. Bei kurzen Übereinstimmungen lohnt sich eine Fünferkopie oft kaum. Die neue Korrekturtabelle fand in diesem Lauf keine ihrer gelernten Fehlstellen wieder.

## Was als Vergleich taugt

| Messung | Test69 | Test71 | Änderung der Rate |
|---|---:|---:|---:|
| 6.001 frische Textpositionen, Prefill | 1.285,20/s | 1.339,94/s | +4,26 % |
| Ausgabe im kurzen Kontext | 37,62/s | 38,64/s | +2,70 % |
| 113.322 neue Positionen mit neun Bildern, Prefill | 982,20/s | 1.020,83/s | +3,93 % |
| Ausgabe ab dem großen Prompt | 31,01/s | 32,36/s | +4,36 % |
| Ausgabe über alle Antworten | 31,96/s | 33,64/s | +5,25 % |

**OBSERVED.** Je ein Fast-Prozess, Builds `0654fa3f` und `54f5b154`, gleiche Modellbezeichnungen Nano UD-Q4_K_XL und separater Q8_0-MTP-Kopf. Ein Slot, 262.144 Plätze, Batch und Microbatch 2.048, höchstens drei probabilistische MTP-Vorschläge, automatische Seedwahl. In beiden Logs Temperatur 1, Top-k 0, Top-p 1, Min-p 0,01, Presence Penalty 0 im kurzen Chat und 1 im langen Verlauf. Die Messung endet in Test71 bei 123.526 belegten Positionen. Der große Prompt hat in beiden Logs dieselbe protokollierte Geometrie. Inhalt, Leistungslimit, Takt und Hintergrundlast sind nicht kontrolliert. Mehrere Änderungen seit Test69, keine separate Test70-Messung, acht gegenüber elf Antworten und andere Folgeturns. Die Deltas beschreiben diese beiden Läufe. Für eine kausale Zuordnung fehlen Messpaare.

Die Ausgaberate verwendet die Summe von `gen − 1` je Antwort geteilt durch die Summe der Generierungszeiten. Das erste Token fällt jeweils im Prefill an. Die 5.476 Ausgabetokens ergeben 5.465 Folgeschritte in 162,448 s. Bei jeder Antwort stimmen Einzelrunden, Quellgruppen, angenommene Präfixe und Stream-Ende überein. 2.869 Prüfungen plus 2.596 angenommene Vorschläge ergeben hier exakt die 5.465 Schritte. Von 5.049 Vorschlägen wurden 51,42 % übernommen. Diese Gleichheit muss bei Stopps und einzelnen Ziehungen neu geprüft werden.

| Antwort | Neu | Prefill in s | Ausgabe inkl. erstem Token | Folge-Tokens/s | Wörterbuch direkt + gemischt | Freigegebene Aufrufe |
|---|---:|---:|---:|---:|---:|---:|
| 1 · Text | 6.001 | 4,479 | 1.285 | 38,64 | 228 + 0 | 0 |
| 2 · Neun Bilder | 113.322 | 111,010 | 94 | 29,72 | 3 + 1 | 1 |
| 3 | 39 | 0,275 | 150 | 35,28 | 8 + 1 | 1 |
| 4 | 126 | 0,363 | 938 | 33,66 | 150 + 1 | 1 |
| 5 | 130 | 0,379 | 275 | 36,37 | 6 + 2 | 1 |
| 6 | 192 | 0,437 | 488 | 31,91 | 53 + 1 | 1 |
| 7 | 761 | 0,920 | 424 | 34,32 | 36 + 3 | 1 |
| 8 | 697 | 0,868 | 218 | 32,34 | 5 + 2 | 1 |
| 9 | 67 | 0,311 | 181 | 30,25 | 9 + 0 | 1 |
| 10 | 500 | 0,755 | 289 | 31,28 | 30 + 7 | 2 |
| 11 · Zwei weitere Bildbatches | 1.463 | 4,533 | 1.134 | 30,59 | 54 + 4 | 0 |

## Wörterbuch und MTP

**604 bestätigte Kopiertokens** entsprechen 23,27 % der angenommenen Vorschläge und 11,05 % der Folgeschritte. Test69 kam auf 442 von 3.689 Schritten (11,98 %). Im langen Abschnitt wächst der Anteil von 254/3.060 (8,30 %) auf 376/4.181 (8,99 %). Der längere Kurzchat verschiebt das Gesamtbild. Ohne Vergleich mit abgeschaltetem Wörterbuch lässt sich daraus keine Zeitersparnis ableiten.

- Direkt 582/1.106 in 286 Runden aus 327 Treffern bei 2.869 Suchen. Die 40/50 der Konsenssuche und 221/265 aus 53 Fortsetzungsfenstern sind darin enthalten. Aufbau 97,543 ms, Suche 7,310 ms über den ganzen Lauf. Die eigentliche Zielprüfung ist um Größenordnungen teurer.
- Gemischt 35 Runden mit 40/45 angenommenen MTP-Präfixtokens. Das Wörterbuchsuffix wurde 32-mal erreicht, 22 von 42 angebotenen Suffix-Tokens übernommen. Nur diese 22 addieren sich zu den 582. Die 62 bestätigten Tokens der gemischten Runden enthalten beide Quellen.
- Im kurzen Chat direkt 228/250 (91,2 %). Davon entfallen 211/220 auf lange Treffer. Im langen Verlauf direkt 354/856 (41,36 %). Fortsetzungsfenster allein liefern 161/170 im kurzen Chat, danach 60/95.
- `COPY71` hat 34 bestätigte Korrekturen gelernt. Fünf Einträge liefen ab, 29 wurden gelöscht. Kein erneuter passender Fehlübergang, keine Umleitung, Kürzung oder Sperre durch diese Tabelle. Der [synthetische Erfolg](TEST71.md) bleibt gültig. Die 75 Kürzungen und zwei abgelehnten Kurzangebote stammen aus [YIELD70](../verification/test70/yield70.inc). Von 296 Neubewertungen der MTP-Breite änderten 13 die Vorauswahl.

### Kosten im langen Verlauf

Die Bezeichnungen kurz und lang beziehen sich hier auf den gefundenen Text vor der Fortsetzung. `ROUND68` trennt bei acht Tokens. Der ältere Zähler `DICT66.long` beginnt erst bei 16. Die Spalte Zeit umfasst Angebot, Zielaufruf und Nachprüfung. Nenner sind Runden plus übernommene Vorschläge. Der zusätzliche Basisschritt gehört zur Zielrechnung.

| Weg und angebotene Länge | Runden | Bestätigt / angeboten | Null / vollständig | ms je bestätigtem Schritt |
|---|---:|---:|---:|---:|
| Lange Übereinstimmung, 5 | 52 | 142/260 | 12 / 21 | 20,82 |
| Kurze Übereinstimmung, 5 | 77 | 98/385 | 30 / 5 | 35,06 |
| Kurze Übereinstimmung, 2 | 75 | 72/150 | 33 / 30 | 28,00 |
| Konsens, 1–2 | 29 | 40/50 | 5 / 23 | 23,14 |
| Gemischt, 2–3 | 35 | 62/87 | 3 / 16 | 22,19 |
| Nur MTP, 1 | 987 | 583/987 | 404 / 583 | 32,11 |
| Nur MTP, 2 | 642 | 645/1.284 | 234 / 237 | 30,42 |
| Nur MTP, 3 | 277 | 360/831 | 100 / 68 | 31,35 |
| Kurze Restangebote, 3–4 | 3 | 2/11 | 2 / 0 | 43,55 |

**Warum genau zwei oder drei Kopiertokens prüfen?** Die 77 kurzen Fünferangebote lieferten 30/18/17/7/0/5 Runden mit jeweils 0/1/2/3/4/5 angenommenen Tokens. Von 98 bestätigten Kopiertokens lagen 76 an Position 1–2, zwölf an Position 3 und zehn an Position 4–5. Bei unveränderten ersten Präfixen müsste die Zweierprüfung im Mittel unter 69,66 ms bleiben, die Dreierprüfung unter 75,13 ms, um die beobachteten 35,06 ms pro Schritt zu unterbieten. Für zwei Tokens ergibt sich die Schwelle aus 6.135,290 ms × (77 + 76) / (77 + 98) / 77. Die getrennt beobachteten Zweierangebote brauchten 54,88 ms je Runde. Die Auswahl ist vorgefiltert und eine kürzere Prüfung ändert den Folgezustand. Das ist eine prüfbare Hypothese. Bei langen Fünferangeboten im langen Verlauf tragen Position 4 und 5 allein 42 Tokens bei.

## Zeitbudget der Ausgabe

| Langer Abschnitt | Test69 | Test71 |
|---|---:|---:|
| Folgeschritte / Prüfungen | 3.060 / 1.642 | 4.181 / 2.177 |
| Annahme aller Vorschläge | 47,58 % | 49,54 % |
| Schritte je Prüfung | 1,864 | 1,921 |
| Gesamte Generierungszeit je Prüfung | 60,10 ms | 59,35 ms |

Alle 2.177 Runden im langen Abschnitt haben vollständige `TRACK71`-Zeiten. Von 129,215 s liegen **99,714 s (77,17 %) im Zielaufruf**, 20,531 s (15,89 %) davor, 7,544 s (5,84 %) danach und 1,425 s außerhalb dieser Runden. Im gesamten Lauf sind es 126,491 von 162,448 s im Zielaufruf. Die Grenzen sind Hostzeiten mit möglicher Gerätewartezeit. Andere Synchronisations-, Transfer- und Kernelzähler können dieselbe Arbeit enthalten.

- Bei unverändertem Ertrag ergäbe ein kostenloser Vorlauf 38,47/s. Selbst der Zielaufruf allein begrenzt diese Rechnung auf 41,93/s. Für 50/s sind 83,620 s verfügbar. Bleibt alles andere gleich, müsste die Zielzeit auf 54,119 s sinken (−45,73 %). Alternativ können mehr bestätigte Schritte pro Prüfung die nötige Verkürzung reduzieren.
- Im langen Verlauf beanspruchen 2–4 Zielzeilen 2.046 der 2.177 Aufrufe und 90,083 s der rund 99,715 s aus den separaten `SPAN63R6`-Fenstern. Für 2/3/4/6 Zeilen lagen die Mediane bei 39,25/43,58/47,36/71,52 ms. 129 Prüfungen nutzten sechs Zeilen. Fünf Zeilen traten nur zweimal auf. Fünf Kopiervorschläge benötigen sechs Zielzeilen. Die [GDP70-Fusion](../verification/test70/GPU70.md) und die [paarweisen Experten](../verification/test71/decode71.md) sind auf 2–4 Zeilen beschränkt.
- In den 47 zuordenbaren Zielgraphen des Gesamtlaufs entfallen 44,88 % der beobachteten GPU-Zeit auf dichte Produkte, 28,01 % auf Experten und 9,20 % auf den Kopf. Ein als 3.072 × 3.072 erfasstes Intervall kann die gesamte fusionierte Q/K/V-Arbeit enthalten. Bei GDP-Replay lagen die Mediane der 32er-Intervallsummen für 2/3/4 Zeilen bei 8,11/8,17/8,33 ms (22/7/3 Stichproben). Die W1/W2-Paarpfade sind auch im Replay belegt. Sechs Graphen außerhalb gültiger Zeitfenster wurden verworfen. Keine Hochrechnung der Stichproben auf exakte Einsparungen.
- Bei 47 Entwurfsgraphen entfallen 74,61 % auf den Kopf. `HEAD67` meldet Vollprodukt mit 262.144 Kandidaten. Alle 3.901 protokollierten Vorschlagszeilen sind kompakt (3.856 reine MTP-Angebote plus 45 gemischte Präfixtokens). 20,014 s im Abruffenster einschließlich möglicher GPU-Wartezeit, 11,875 ms Auswahl, 8,821 ms Sampling-Vorbereitung und 0,492 ms später Hidden-Abruf. Kein `RANK71`. Weitere SIMD-Arbeit für dichte CPU-Zeilen hat hier kaum Aussicht auf Ertrag.
- Der JIT-Beobachter nutzte 323 Zusatzpaare und 177,765 ms. Von 466 Prognosen trafen 23 zu, davon 18 gemeinsam mit dem vorhandenen Weg. Fünf exklusive Treffer waren reine Beobachtungen. Ein aktiver Zusatzdrafter ist damit nicht begründet.

## Prefill und Bilder

Der große Prompt umfasst 2.048 wiederverwendete, 106.305 neue Text- und 7.017 neue Bildpositionen. Die Positionsgrenzen aller 58 Textblöcke und neun Bildintervalle stimmen zwischen beiden Läufen überein.

| Zeit in Sekunden | Test69 | Test71 | Differenz |
|---|---:|---:|---:|
| 48 × 2.048 Textpositionen | 85,074 | 81,195 | −3,879 |
| 10 Textreste | 8,476 | 8,257 | −0,219 |
| Bildaufbereitung | 13,931 | 13,956 | +0,025 |
| Bildpositionen im Sprachmodell | 7,549 | 7,261 | −0,288 |
| Sonstiges | 0,346 | 0,342 | −0,005 |
| **Gesamt** | **115,376** | **111,010** | **−4,366** |

Die vollen Blöcke erklären 88,85 % der Differenz und beanspruchen noch 73,14 % des Prefills. Im direkten Positionsvergleich sinkt ihre Dauer um 51,73–113,38 ms (Median 81,77 ms). Das sind 48 Beobachtungen innerhalb eines Prozesspaars. Der Median steigt in Test71 mit der Startposition von 1,545 über 1,660 und 1,779 auf 1,876 s (15/13/13/7 Blöcke je 32.768er-Band). Der Anstieg um 21,45 % verlangt eine eigene Tiefenmessung. Die 75,715 s im NextN-Abruf sind in den Blockzeiten enthalten.

- Sechs volle 2.048er-GPU-Stichproben zeigen im Mittel 180,10 ms für die direkte QKV-Ausgabe und 471,85 ms für die Expertenwarteschlange. Die Intervalle können weitere Arbeit enthalten. Bei 1.905 sind Startmarker belegt, ein zugehöriger Zeitnachweis fehlt. Der alte Hinweis `missing_p1_test68` prüft einen anderen Pfad als `P171`.
- Zwei geeignete Restpaare mit 3.953 und 2.569 Positionen liefen in der Basiskalibrierung, beide mit Grenze 2.048. Keine geänderte Aufteilung. Die zusätzlichen Synchronisationen schließen einen unbereinigten Freigabevergleich aus.
- **11 von 11 GPU-Bildbatches**, davon neun zuerst und zweimal 719 neue Positionen am Ende. Die 7.017 früheren Bildpositionen wurden wiederverwendet. Keine Rettung des gesamten Batches auf CPU. Die CLIP-Warnung zu F32-IM2COL und deaktivierter Flash Attention bleibt. Die Platzierung einzelner Operatoren ist offen. Die BF16/FP32-Route beibehalten. An den Eingangs-/Ausgangsmesspunkten der Projektion meldet das Log null nichtendliche Werte, aber 1 bzw. 25.436 Werte mit möglichem FP16-Überlauf.
- Größter beobachteter lokaler Verbrauch 66.135 MiB, kleinste freie HIP- und Hostwerte 40.469 bzw. 11.481 MiB. Verschiedene Speichersichten nicht addieren. Keine Garantie für Spitzen bei 4.096 Zeilen.

## Abschluss, Einschränkungen und Reproduktion

**Alle elf Antworten endeten regulär**, ohne gemeldete Kürzung, Rücksicherung, Replay oder Abbruch. Zehn serverseitig validierte und freigegebene Werkzeugaufrufe in neun Antworten, davon einmal zwei. Keine Aussage über externe Ausführung, dauerhafte Wirkung, Bildverständnis oder fachliche Qualität. Nach der letzten Antwort meldet der Server Leerlauf und gespeicherten Slot samt Entwurfszustand. Studio beendet den Prozess danach mit `reason=killed exit_code=1`. Ursache offen. Kein laufender Auftrag wurde dabei sichtbar unterbrochen. Sauberes Herunterfahren und Wiederladen bleiben zu testen. Die doppelte Angabe von `--load-mode` sollte im Starter geprüft werden.

Die ältere Gruppierung in [field68.py](../verification/test68/field68.py) führt die ersten zwei Antworten wegen der Restblockmessung separat. Das Feld `timings.media` erfasst daher nur neun Antworten mit 2.132 Prüfungen. Die hier ausgewiesene **Diagnose** verwendet alle abgeschlossenen Anfragen aus [field71.py](../verification/test71/field71.py), prüft `ROUND63` einzeln gegen `TRACK71`, `ROUND68`, `END68` und `END55` und trennt Text vom Verlauf mit Bildhistorie. Die Ausschlüsse für kontrollierte Vergleiche bleiben erhalten.

```sh
python verification/test71/field71.py TEST71_LOG
python verification/analysis71/session.py TEST71_LOG
python verification/analysis69/paired.py TEST69_LOG TEST71_LOG
python verification/analysis71/test_session.py
```

**Lokale Analyseprüfung PASS** unter Python 3 auf Linux. Mit `python` liefen `test_field68.py` bis `test_field71.py` in den zugehörigen Testverzeichnissen, `test68/test_timeline68.py`, `test71/test_series71.py`, `analysis69/test_paired.py` und [test_session.py](../verification/analysis71/test_session.py) unter `verification/`. 45 Tests in 1,27 s, kein Fehler, keine Auslassung oder Warnung. Drei zusätzliche einzeln veränderte Kopien des realen Logs mit falscher Quelle, fehlender Zeitzuordnung oder unvollständiger Streamlänge wurden abgewiesen. Rohlogs bleiben privat. **NOT_RUN** für GPU-Bitvergleich, wiederholte isolierte Leistungspaare, den kalten 131.072-Textfall und Flash-Next in diesem Lauf.
