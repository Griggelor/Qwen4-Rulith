# OmegaLoop und Nano · Wann lohnt sich Nachdraften?

23.12.2026 · [Roadmap](ROADMAP.md) · [Arbeitspakete](NANO_BACKLOG63.md) · [R1-Gerätebefund](FIELD63R1.md)

**Entscheidung.** Das Nachdraften im bestehenden Versuch R2 an eine gemessene Kostenentscheidung koppeln. Zuerst untersuchen, wann wir uns den zweiten oder dritten teuren Kopfdurchlauf sparen können. Die Paketrevision Complete-R2 bleibt davon getrennt. Sie enthält keinen aktiven gemischten Drafter. Der [Feldtest pausiert](STATUS.md).

## Was das Paper trägt

[Zhou et al., OmegaLoop, arXiv:2612.35519v1](https://arxiv.org/html/2612.35519v1), Abschnitte 3.2 und 5.4, Tabelle 6. Ein trainierter flacher Durchlauf entscheidet über weitere Vorschlagsblöcke. Der tiefe Zielpfad prüft die gespeicherten Zustände zusammen, einschließlich vorläufiger Übergangstokens. Mit Greedy-Decoding über 3.907 Prompts misst das Team bei vier Schleifen 15,7 → 69,3 Tokens/s (4,41×), bei zwei 28,1 → 94,8 (3,37×). Der größte Faktor gehört zur langsameren Ausgangslage.

Nanos vorhandener separater Q8_0-Kopf liefert keine entsprechend trainierte Zwischenprüfung mit wiederaufnehmbaren Zielzuständen. Die zwölf parallelen Positionen pro Block verlangen eigene gelernte Parameter. Ein abgeschnittenes Nano-Zielmodell würde andere Verteilungen liefern. Die verschobenen Residuen aus Abschnitt 5.5 sind ein eigener Trainingsversuch mit bis zu 32.768 Kontextplätzen. Prefill läuft dort weiter sequenziell über die Schleifen. Keine Multiplikation der Faktoren, keine Prognose für 130k, Bilder, stochastisches Sampling oder gfx1151. P0–P4 bleiben getrennt.

## Ein Gegenversuch auf Papier

Aus den [aggregierten R1-Zahlen](../verification/analysis63/field63r1.json) bei 5.763 Promptpositionen, Temperatur 1 und fester Dreierbreite. Die Häufigkeiten für genau 0/1/2/3 Treffer waren 329/125/32/17. Ein weiterer Treffer zählt nur hinter einem vollständig angenommenen Präfix.

| Position | Angenommen unter erreichten Positionen | Beitrag je gestarteter Runde | Gegenwert bei 30,217 Tokens/s |
| --- | ---: | ---: | ---: |
| 1 | 174/503 | 0,346 | 11,45 ms |
| 2 | 49/174 | 0,097 | 3,22 ms |
| 3 | 17/49 | 0,034 | 1,12 ms |

Gegenwert = 1.000 × angenommene Präfixe dieser Länge / (503 × 30,217). Das ist die Zeit, die direkte Ausgabe für den beobachteten Zusatznutzen benötigen würde. Sie bezieht sich auf alle Runden. Bei selektiver Verlängerung müssen Nutzen und Kosten für die ausgewählte Teilmenge neu gemessen und die Prüfkosten für alle Runden mitgezählt werden.

**Selbst ein kostenloser, immer passender vierter Vorschlag hätte bei unveränderten ersten drei Entscheidungen höchstens 17 weitere Tokens geliefert.** Mit festgehaltenen 503 Runden und gleicher Zeit ergeben sich (743 + 17) / 30,920603 = 24,58 Tokens/s gegenüber 24,03 gemessen. Direkte Ausgabe erreichte 30,22. Die Rechnung hält Runden und Präfixe künstlich fest. Echte Fortsetzungen verändern Folgerunden, Cache und Zufallsfolge. Die Läufe waren ungepaart. Das Ergebnis gilt allein für dieses Beispiel.

## Versuch innerhalb der 49 Arbeitspakete

1. **A1/R0, D1/H0 und E0.** Pro Runde Quelle, Breite, erreichte Position, tatsächlichen Aufruf, Zielzeilen, KV-Länge, Vorschlags-, Prüf-, Transfer- und Rücknahmezeit erfassen. Bei 3,77–3,82 ms für den Draft-Kopf in den kurzen GPU-Stichproben lohnt zuerst die Messung der eingesparten Kopfaufrufe und der zusätzlichen Zielarbeit. GPU-Fenster können überlappen. Für die Entscheidung zählt die verstrichene Gesamtzeit.
2. **L1/L2 und R2.** Nach einem oder zwei MTP-Tokens über einen eindeutigen Treffer im bestätigten Text derselben Antwort entscheiden. Die [bestehende Beobachtung](../research/test63/mix/README.md) zählt Übereinstimmung mit MTP. Für den Nutzennachweis auf unabhängigen Testsequenzen den alternativen Token am identischen Präfix gegen die echte Zielverteilung bewerten. Fehlt diese, den Fall als unbekannt führen. Grenzen bei Bild, Rolle, Werkzeug, Steuerzeichen, Rewind und Slotwechsel einhalten. Erst einmal höchstens drei Vorschläge und vier Zielzeilen.
3. **D0 und R5.** Quelle vor der nächsten Ziehung bestimmen. Kein Aussuchen nach Kenntnis der Zielziehung. Die tatsächliche Vorschlagsverteilung je Position sichern, bei deterministischer Kopie Punktmasse. Volle kausale Zielprüfung auch an Übergängen, nur bestätigte Tokens ausgeben. Nach Ablehnung alle betroffenen Zustände einschließlich Draft-Kopf nachführen. Greedy-Gleichheit, stochastische Verteilung, Grammatik, EOS, Bonus, Abbruch, Werkzeuge und nächste Antwort gesondert prüfen.
4. **Entscheidung auf dem Gerät.** Direkte Ausgabe, MTP 1/2/3, reine Kopie und bedingte Fortsetzung im selben Messprogramm vergleichen. Eingebetteten und separaten Kopf trennen. Kurze und lange Aufgaben, Text und Bilder, kalt und warm getrennt ausweisen. Die Erweiterung lohnt bei positivem Zusatznutzen abzüglich Referenzrate × zusätzlicher Sekunden. Gegen die beste zulässige feste Strategie und bisherige Adaption auf getrennten Aufgaben prüfen. Ausschlaggebend sind bestätigte Tokens pro Gesamtsekunde und Zeit bis zum korrekten Ergebnis. Bei fehlender Parität, Unsicherheit oder ungültigen Werten keine Aktivierung. Explizite Nutzervorgaben bleiben erhalten.

Keine Änderung am Enginepfad, an Modellgewichten oder am Paket. Längere Ketten erst nach nachgewiesenem Gewinn der kurzen Form und erneuter Kostenmessung.
