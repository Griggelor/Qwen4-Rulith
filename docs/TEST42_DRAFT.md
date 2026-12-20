# Warum eine Annahmequote von 30 % je nach Modell zu einer anderen Tiefe führt

[Gerätedaten Test40](TEST40_RESULTS.md) · [Test42](TEST42.md) · [Regler](../research/test42/draft42.h) · [Auswertung](../verification/analysis42/windows42.py)

## Der Regler hat bereits reagiert

Die sechs Muse-Antworten im Test40-Bericht enthalten 2.090 DFlash-2-Runden. In der zweiten Antwort von M4 übernahm das Zielmodell bei Tiefe 3 nur 45 von 177 Vorschlägen, also 25,4 %. Die drei Breiten wurden **15, 228 und 59 Mal** verwendet. Bei Tiefe 2 waren es 19,70 Token/s bis zur Annahme, bei Tiefe 3 nur 17,82. In der dritten Antwort erreichte Tiefe 3 mit 66 von 231 Vorschlägen 28,6 % und 18,60 Token/s. Tiefe 2 lag fast gleichauf bei 18,57. Die Summen belegen die Auswahl der Breiten. Sie belegen keine exakte zeitliche Abfolge aller Entscheidungen.

| Test40, nur Modell | Tiefe | Runden | übernommen / angeboten | Annahme | ms je Runde | Token/s bis Annahme |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse DFlash-2 | 1 | 240 | 141 / 240 | 58,75 % | 95,78 | 16,57 |
| Muse DFlash-2 | 2 | 774 | 612 / 1.548 | 39,53 % | 96,54 | 18,55 |
| Muse DFlash-2 | 3 | 1.076 | 1.606 / 3.228 | 49,75 % | 100,89 | 24,71 |
| Nano MTP | 1 | 1.476 | 843 / 1.476 | 57,11 % | 49,17 | 31,95 |
| Nano MTP | 2 | 847 | 684 / 1.694 | 40,38 % | 60,90 | 29,68 |
| Nano MTP | 3 | 72 | 76 / 216 | 35,19 % | 77,50 | 26,52 |

Diese Zeit beginnt bei der Vorschlagsarbeit und endet nach der Prüfung. Die gesamte Ausgabe erreicht inklusive Wörterbuch und sonstiger Serverarbeit 23,28 Token/s bei Muse und 32,99 bei Nano. Die historischen Breiten waren adaptiv gewählt, die Textstellen also unterschiedlich schwer. Eine feste Tiefe wurde hier nicht randomisiert verglichen.

## Wo liegt die Schwelle?

Bei Breite `d`, durchschnittlicher Annahme `a = übernommen / angeboten` und Zeit `T` in Sekunden pro vollständiger Runde ist der Durchsatz `(1 + d × a) / T`. Das zusätzliche Token stammt vom Zielmodell. Die bedingte Annahme einer tatsächlich erreichten Position ist eine andere Kennzahl. Bei einer kürzeren Alternative mit `v` Token/s liegt die rechnerische Gleichstandsschwelle bei `(v × T − 1) / d`.

| Szenario für Tiefe 3 bei beobachteter Zeit | Kürzere Referenz | Gleichstand | 3 % Vorsprung | Bei 30 % |
| --- | ---: | ---: | ---: | ---: |
| Muse gegen 2 | 18,55 Token/s | 29,04 % | 30,92 % | 18,83 Token/s |
| Nano gegen 1 | 31,95 Token/s | 49,21 % | 51,68 % | 24,52 Token/s |

Bei Muse wären 30 % unter diesen Annahmen knapp schneller als Tiefe 2. Der Abstand unter 3 % spricht im Regler für die kürzere Variante. Bei Nano wäre die tiefere Variante deutlich langsamer. **Es gibt keine universelle 30-%-Grenze.** Die Tabelle ist eine Rechnung mit historischen Zeiten, keine Geräteprognose für Test42. Ändert sich die Zeit der Verifikation, ändern sich die Schwellen.

Die exakten Dreierkopien verhalten sich ganz anders. Bei Muse wurden 191 von 209 vollständig bestätigt, bei Nano 137 von 153. Deshalb kann eine lange Kopie sinnvoll sein, auch wenn der nächste modellbasierte Draft kurz sein soll.

## Was Test42 für Muse ändert

- Bei erlaubten Tiefen 1–3 startet die Suche in der Reihenfolge **1, 3, 2**. Ein Block umfasst vier Entscheidungen. Die erste beobachtete Runde nach dem Wechsel dient zum Aufwärmen. Drei gewertete Beobachtungen sind für einen regulären Vergleich nötig. Vom Gewinner aus sind weitere Tiefen möglich.
- Die Dauer reagiert nach acht Stichproben mit einem Achtel Gewicht pro neuer Messung. Die stärker schwankende Tokenzahl behält ein längeres Gedächtnis von 24 Messungen. Ein mit der Stichprobenzahl schrumpfender Bonus für wenig erprobte Breiten fällt bei 24 auf null. Für die Wörterbuchentscheidung zählt nur der gemessene Durchsatz. Kostet eine größere Breite mehr als 3 % zusätzliche Zeit pro Runde, muss ihr bewerteter Ertrag pro Zeit die kürzere um mehr als 3 % schlagen. Sonst genügt ein positiver Vorsprung.
- Bei einem starken Einbruch des Ertrags über zwölf gewertete Beobachtungen derselben Breite auf unter 70 % ihres geglätteten Werts erhält dieser Block zusätzliches Gewicht. Wenn die Breite noch führt, wird beim folgenden Vergleich eine Stufe kürzer erprobt. Alle 96 gültig beobachteten Modellrunden gibt es zudem eine rotierende Probe. Drei aufeinanderfolgende extreme Zeitüberschreitungen einer Tiefe verwerfen ihren alten Mittelwert.
- Kürzer ausgefallene Angebote, Wörterbuchrunden, Wiederholungen nach Wiederherstellung und Endtoken trainieren die neue Modelltiefe nicht. Wechsel von Anfrage, Kontextband, Sampling oder Kürzungszustand beginnen neu. Der Regler wählt zwischen zulässigen Tiefen ab eins. Ein Vergleich mit vollständig abgeschaltetem Draft bleibt separat nötig.
- `Q4R_DRAFT42=0` wählt den bisherigen Regler. `Q4R_DRAFT42 schema=1 active=1` meldet die Aktivierung bei der ersten geeigneten Anfrage im Prozess. `Q4R_MUSE39_LIMIT` dokumentiert Grenzen, `Q4R_MUSE39_LEARN` einzelne Messungen und `Q4R_ROUND36` die tatsächlich verifizierten Angebote nach Quelle und Breite. Nano und Flash behalten ihre MTP-Regelung.

In den sechs Test40-Sitzungen blieben Laufzeit- und Tabellenlimit bei drei, auch bei Muse M4 und Nano N4. Die anfängliche Modellkonfiguration allein beweist daher keine vierte Position. Für die isolierte Muse-Variante siehe [Test39](TEST39.md). Test42 hebt die Vorgaben von Studio nicht selbstständig an.

## Vergleich der beiden Regler auf simulierten Wechseln

Die erste Test42-Fassung mit acht Beobachtungen für Zeit und Ertrag und einer Probe alle 24 Runden schaltete zu häufig auf eins. Im Entwicklungstest mit 30 % Annahme bei Tiefe 3 fiel sie spät auf 17,80 gegenüber 18,38 modellierten Token/s. Die oben beschriebene Überarbeitung wurde anschließend auf einem separaten Satz von Zufallsfolgen geprüft.

[Reproduzierbarer Test](../verification/analysis42/transition42.cpp) mit 2.000 Folgen je Fall und identischen Zufallszahlen für beide Regler. Test40 liefert die Zeiten und die Häufigkeit, mit der mindestens eine, zwei oder drei Positionen bestätigt wurden. Die ersten 128 Runden folgen diesen beobachteten Verteilungen. Ab Runde 129 ändern sich nur die drei Bestätigungswahrscheinlichkeiten bei Tiefe 3, alle um denselben Faktor. Die folgende Tabelle zeigt die letzten 128 der 384 Runden.

| Annahme bei Tiefe 3 | Anteil Tiefe 3 alt → neu | Anteil Tiefe 2 alt → neu | Modellierte Token/s alt → neu |
| --- | ---: | ---: | ---: |
| 49,75 % unverändert | 92,39 → 95,11 % | 6,04 → 4,18 % | 24,236 → 24,411 |
| 30 % | 42,59 → 33,26 % | 41,94 → 52,44 % | 18,388 → 18,376 |
| 25 % | 21,99 → 15,95 % | 53,14 → 64,70 % | 17,783 → 17,964 |
| 15 % | 6,34 → 5,28 % | 61,68 → 72,01 % | 17,646 → 17,874 |

Bei 30 % bleibt der modellierte Durchsatz fast gleich. Die Reaktion ist nicht sofortig. In den ersten 32 Runden nach dem Wechsel auf 30 % wählt Test42 sogar häufiger Tiefe 3 als der alte Regler (75,79 gegenüber 66,77 %). Bei 25 % ist er in dieser kurzen Phase geringfügig langsamer. Ein [separater Test](../verification/test42/draft42.cpp) mit bis zu sieben Positionen und 30 % **bedingter** Trefferchance erreicht 14,287 gegenüber 14,334 modellierten Token/s. Die neuen Regeln sind ausdrücklich keine Garantie für einen Gewinn.

Alle Zeitwerte dieses Abschnitts sind Simulationen mit konstanten Kosten je Breite. Echte Antworten haben korrelierte Token, schwankende Last, Wörterbuchtreffer und unterschiedliche Kosten nach einem Wechsel. Vergleiche auf der Radeon mit neuem Regler, altem Regler, festen Breiten und ohne Draft bleiben offen.
