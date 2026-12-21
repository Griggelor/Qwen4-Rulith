# Test57 auf der Radeon 8060S

**21.12.2026 · Erste Studio-Feldserie** · [Bau 41730bf](https://github.com/Griggelor/Qwen4-Rulith/tree/41730bff88220a8923eda80484b6f950a3af3fc6) · [Vergleich mit Test55](FIELD55.md) · [Status](STATUS.md) · [Roadmap](ROADMAP.md) · [Messverfahren](BENCHMARK_PROTOCOL.md)

**Die größte offene Störung ist eine Wiederholung im langen Nano-Chat.** Die Eingabe und die erste Antwort gelangen. Erst die Folgeanfrage lief bis zum Abbruch in einem wiederkehrenden Textmuster. Der separate kurze Bildtest gelang. Flash Next und Muse lieferten reguläre Antworten. Bei beiden Modellen sank der Ertrag pro Modellrunde.

Vier private Windows-HIP-Protokolle mit demselben Test57-Bau, einem Slot, 262.144 Kontextplätzen, Batch und Microbatch 2.048 und Temperatur 0,6. **21 abgeschlossene Antworten mit 7.264 Ausgabetokens** und ein gesonderter Abbruch mit 4.926 Tokens. Für alle 21 stimmen Zeit- und Endzähler überein. Kein erneuter Regex-Stackfehler. Die späteren Prozessenden mit `reason=killed` belegen für sich keinen Absturz bei der Generierung. Keine NPU-Messung.

| Messung | Test55 | Test57 | Änderung |
| --- | ---: | ---: | ---: |
| Nano, kleiner kalter Text-Prefill | 1.277,80 t/s | 1.284,88 t/s | +0,6 % |
| Muse, kalter Prefill | 473,97 t/s | 476,32 t/s | +0,5 % |
| Muse, Decode der längsten Antwort | 23,72 t/s | 21,52 t/s | −9,3 % |
| Flash Next, kalter großer Prefill mit Bildern | 983,88 t/s | 973,87 t/s | −1,0 % |
| Flash Next, Decode Text | 37,53 t/s | 36,25 t/s | −3,4 % |
| Flash Next, Decode mit Bildhistorie | 33,67 t/s | 30,18 t/s | −10,4 % |

Die Änderungen vergleichen die beobachteten Serien. Aufgaben, Antwortlängen, Bildgrößen und Cachezustände variierten. Auch bei derselben zurückgespulten Ausgangsstelle entstehen unterschiedliche Fortsetzungen. Ein isolierter Effekt des Builds ist damit nicht gemessen.

## Nano · Was wann passiert ist

| Schritt | Wiederverwendet | Neue Eingabe | Ausgabe | Ergebnis |
| --- | ---: | ---: | ---: | --- |
| Kurzer Text | 0 | 7.413 | 1.119 | Prefill 5,769 s, Decode 37,57 t/s |
| Großer Verlauf | 2.048 | 136.102 | 142 | Prefill 143,928 s bzw. 945,63 t/s, Decode 34,06 t/s |
| Folgeanfrage | 138.291 | 272 | 4.926 | Wiederholungen und Abbruch nach rund 66 s |
| Neuer Prozess mit Projektor | 2.048 | 6.611 | 43 | Regulärer Abschluss |
| Kurzer Bildtest | 8.701 | 668 | 868 | Prefill 2,192 s, Decode 32,86 t/s |

**PASS für den großen Text-Prefill.** Der erste Prozess lief mit internem MTP und `projector=0`. Der Sampler zählte zunächst 138.150 und anschließend 138.563 Eingabetokens, jeweils vollständig als Text. Der Anwender verwendete einen Chat mit Bildern. Welche Repräsentation Studio in dieser Konfiguration übergab, bleibt offen. Der unter Test55 blockierte Schritt gelang hier bis zur Ausgabe.

**FAIL für die Folgeantwort.** Das Bildschirmbild zeigt denselben längeren Absatz mehrfach im Denkabschnitt nach einem Werkzeugaufruf. Dazu passt genau ein auffälliger Serverauftrag. Der Slot verwendete das vollständige vorherige Präfix wieder, verarbeitete 272 weitere Tokens und erzeugte fortlaufend neue Ausgabe. Am Ende stehen `gen=4926`, `stream_events=4926`, `stream_through=4926`, `cancelled=1`, `stop=0`, `replay=0` und `restores=0`. Der Server protokolliert den Abbruch und wird anschließend wieder frei. Es gibt keinen Hinweis auf eine Abfolge gleicher HTTP-Aufträge oder einen festgefahrenen Prefill. Stream-Zähler belegen die serverseitige Ausgabe, keine Empfangsbestätigung der Oberfläche. Der genaue Beginn und die Länge der Textperiode lassen sich ohne die Tokenfolge nicht ermitteln.

### Die Beschleunigung während der Wiederholung

| Kumulativer Stand | Vorgeschlagen | Angenommen | Prüfungen |
| ---: | ---: | ---: | ---: |
| 317 Tokens | 371 | 176 | 140 |
| 492 Tokens | 524 | 304 | 187 |
| 4.926 Tokens | 4.219 | 3.999 | 926 |
| Differenz ab Messpunkt 492 | 3.695 | 3.695 | 739 |

Alle 18 ausgewerteten Intervalle ab dem Messpunkt 492 bis zum Abbruch zeigen rechnerisch genau fünf angenommene Vorschläge und ein weiteres Zieltoken pro Prüfung. Das ergibt **4.434 Ausgabetokens**. Die Geschwindigkeit stieg von anfangs rund 32–36 auf rund 82–85 t/s. Die Quellenzähler bestätigen für den Teil zwischen Runde 256 und 896 genau 3.200 zusätzliche Lookup-Treffer und keinen weiteren MTP-Treffer. Bei der vorherigen regulären Antwort wurden 65 von 106 Vorschlägen angenommen. Hoher Durchsatz in der Schleife ist kein Qualitätsgewinn.

**Was der Code erklärt.** `Q4R_REALTIME45 active=0` betrifft die neuere Steuerung. Parallel war der ältere Pfad mit `Q4R_GATE32 lookup=1` zugelassen. `Q4R_LOOKUP32 class=1 width=5` meldet wiederholt fünf Kopiervorschläge. Die MTP-Grenze von drei gilt separat. In `common/speculative.cpp` erhält jede Lookup-Position eine leere Vorschlagsverteilung. Der Server ruft für die normale spekulative Prüfung den Ziel-Sampler auf. In `common/sampling.cpp` zieht `spec_select` dann aus der Zielverteilung und beendet die Übereinstimmung bei der ersten Abweichung. Das ist die vorgesehene Semantik des geprüften Quellstands. Ein korrekter Zielzustand in jeder einzelnen Runde bleibt experimentell zu prüfen.

**Arbeitshypothese.** Lookup beschleunigte die Fortsetzung eines hochgradig vorhersehbaren Musters. Ob das Modell es selbst begonnen hat oder ob Wiederverwendung des Zustands, Sampler oder Verifikation beteiligt waren, bleibt offen. Das Denkbudget von 2.147.483.647 Tokens begrenzte den Fall praktisch nicht. Bei `repeat_last_n=64`, Wiederholungsfaktor 1,0, Frequenzstrafe 0, Präsenzstrafe 1,5 und deaktiviertem DRY gibt es keinen verlässlichen Schutz gegen längere wiederkehrende Absätze. Das Fenster kann kürzer als die Periode sein.

**PASS für ein echtes Bild im kurzen Chat.** Der zweite Prozess meldet `projector=1`. Das Bild beansprucht 659 der 668 neuen Zeilen. Kodierung 1,235 s, Bild-Decode 0,811 s, beide mit Status 0. Der Anwender bestätigt die funktionierende Antwort zum Bildschirmbild. In den protokollierten Runden arbeitet nur MTP mit Breite drei. Die CLIP-Aufwärmung meldet fehlende ROCm-Unterstützung für IM2COL in F32. Die Verteilung der Arbeit auf CPU und GPU ist damit nicht bestimmt. Ein langer Nano-Verlauf mit tatsächlich dekodierten Bildern ist weiter offen.

## Flash Next · Weniger Ausgabetokens pro Runde

Alle 16 Antworten endeten regulär. Die zwei Textantworten lieferten 698 Tokens in 19,198 s Decode-Zeit. Die 14 Antworten mit Bild oder Bildhistorie lieferten 3.098 Tokens in 102,176 s. Zusammen sind das **31,14 t/s gegenüber 34,33 t/s**. Auf den Medienpfad entfielen 84,2 % der Decode-Zeit.

**Die automatische Paarwahl wurde vor dem Laden verworfen.** Ein passender Kandidat wurde gefunden. `Q4R_MEMORY56` meldete 18.140 MiB frei, 4.880 MiB Reserve und 24.677 MiB geschätzten Bedarf. Damit blieben 13.260 MiB anrechenbar, 11.417 MiB unter der Schwelle. `Q4R_LOAD56 mode=mtp fallback=budget` und `owner=mtp` bestätigen den Einzelbetrieb auch bei Text. Ein realer Speicherfehler trat dabei nicht auf. Die Dual-Leistung wurde nicht gemessen.

Die Prüfung in `q4r_budget56` nutzt den kleineren freien Betrag von Windows und Gerät. Die Reserve von 4.880 MiB passt nach Abrundung zu 15 % der gemeldeten 32.538 MiB Hostspeicher. Für 110.505 MiB Gerätespeicher wären es 16.575 MiB. Das spricht dafür, dass hier das Windows-Budget den Ausschlag gab. Der frühere Prefill-Plan meldete 47.064 MiB frei auf dem Gerät. Zeitpunkt und Bezugsgröße unterscheiden sich. `memory56.h` rechnet beide Dateien, Speicher für Logits und Arbeitsbereiche sowie mindestens 64 KiB pro Kontextplatz, allein 16.384 MiB bei dieser Kapazität. Die Schätzung ist konservativ. Vor einer Änderung beide Speicherwerte gleichzeitig und den realen Mehrbedarf erfassen.

### Vergleich des Medienpfads

| Kennzahl | Test55 · 16 Antworten | Test57 · 14 Antworten |
| --- | ---: | ---: |
| Eingabeverarbeitung im ersten großen Auftrag | 126.218 in 128,286 s | 126.247 in 129,634 s |
| Median der Decode-Raten je Antwort | 34,76 t/s | 30,21 t/s |
| Gewichteter Decode ohne die jeweils letzte, längste Medienantwort | 34,99 t/s | 31,23 t/s |
| Angenommene Vorschläge | 2.245 / 3.804 · 59,0 % | 1.599 / 2.508 · 63,8 % |
| Runden einschließlich direkter Zielschritte | 1.665 | 1.485 |
| Decode-Zeit pro Runde | 69,74 ms | 68,81 ms |
| Ausgabetokens pro Runde nach dem ersten Token | 2,35 | 2,08 |
| MTP-Runden mit Breite 1 / 2 / 3 | 144 / 886 / 412 | 657 / 401 / 135 |
| Anteil Breite 1 an den MTP-Runden | 10,0 % | 55,1 % |

Der Rückgang bleibt nach Weglassen der jeweils längsten Antwort sichtbar. Die mittlere Runde kostete sogar etwas weniger Zeit. Sie brachte aber rund 11,6 % weniger Tokens. Bei MTP sank die mittlere Vorschlagsbreite von 2,19 auf 1,56. Dazu kamen 56 direkte Zielrunden. Eine höhere Annahmequote allein führt hier in die Irre.

Bei Test57 liefern MTP-Breiten eins, zwei und drei innerhalb der jeweils gewählten Runden **28,60 / 29,83 / 33,58 t/s**. Exakte Kopien erreichen 39,20 t/s, davon Breite sieben 59,40 t/s in 29 Runden. Die erfasste Suchzeit beträgt nur 0,406 s in 102,176 s Decode. Sie allein kann die Differenz nicht erklären. Der Vergleich stützt eine Prüfung der Breitenwahl. Die Runden sind vom Regler ausgewählt und haben unterschiedliche Inhalte.

**Konkrete Hypothese zum Regler.** In `policy45.h` wählt `choose57` nach geglätteten Kosten und prüft weitere Breiten. `record_requested` glättet den Quotienten aus Zeit und Ausgabe jeder einzelnen Runde. Für den Gesamtdurchsatz zählt der Quotient der Summen. Zwei Runden von je 60 ms mit einer und drei Ausgaben ergeben 40 ms pro Token als Mittel der Einzelquotienten, tatsächlich aber 30 ms pro Token über beide Runden. Das kann schwankende, breitere Vorschläge benachteiligen. Dieser Rechenweg existierte bereits vor Test57. Im Medienpfad wechselte die Steuerung von `legacy_media` auf `image_routing`. Die Zeitreihe je Entscheidung fehlt für einen Kausalnachweis.

**Bildverarbeitung.** Alle 14 Medienanfragen meldeten `route=1`, `skip_copy=1` und `parked=0`. Bei 13 war ein Medienpräfix vorhanden. Nur vier Anfragen lösten neue Bildarbeit aus. Die erste verarbeitete neun Bilder, drei spätere jeweils ein Bild. Alle zwölf Kodierungen und Decodes waren erfolgreich. Test57 erfasste 3,739 s Kodierung und 26,010 s Decode einschließlich Callback. Die vergleichbaren älteren gerundeten Decode-Zeilen summieren sich auf 25,999 s gegenüber 29,392 s in Test55. Ein Bild hatte 196 statt 736 Zeilen. Die niedrigere Summe belegt daher keine isolierte Verbesserung. Die Bildarbeit ist Teil des Prefills.

Wie zuvor gab es 48 Positionswarnungen. Gemessen wurden siebenmal 644 Zeilen mit Fortschritt 28, zweimal 350 mit 25, zweimal 510 mit 30 und einmal 196 mit 14. Alle zwölf passen zur [M-RoPE-Geometrie](FIELD55.md#48-positionswarnungen-bei-zwölf-bildblöcken). Das ersetzt keinen Vergleich der Logits und Antworten mit einer frischen Referenz.

## Muse · Die Kopierschleife hat wenig Einfluss auf den gesamten Prefill

Eine Antwort mit DFlash2, 8.872 kalte Eingabezeilen in 18,626 s und 1.296 Ausgabetokens in 60,178 s Decode. Der erste Bericht `Q4R_MUSE35` weist 17,471 s für den Abruf einschließlich möglicher Wartezeit, 77,7 ms für das Zusammenführen der Schichtausgaben und 321 ms für die Übergabe aus. Unter Test55 waren es 16,904 s, 73,7 ms und 313 ms. Das Zusammenführen beansprucht hier **0,42 % der Prefill-Zeit**. Selbst ein vollständiger Wegfall dieses gemessenen Anteils würde kaum auffallen. Ohne getrennte Wartezeitmessung bleibt die Aufteilung des Abrufs offen.

| Lange Antwort | Test55 | Test57 |
| --- | ---: | ---: |
| Ausgabetokens | 1.304 | 1.296 |
| Decode-Zeit | 54,937 s | 60,178 s |
| Angenommene Vorschläge | 717 / 1.190 | 645 / 906 |
| Prüfungen | 474 | 474 |
| DFlash2-Runden mit Breite 1 / 2 / 3 | 27 / 225 / 159 | 277 / 55 / 91 |
| Pausen / übersprungene Vorschlagsrunden | 7 / 112 | 11 / 176 |
| Zeit der direkten Zielrunden | 8,416 s | 13,221 s |
| Ausgabetokens pro Runde nach dem ersten Token | 2,22 | 1,99 |

Die direkten Zielrunden beanspruchten 4,81 s mehr bei insgesamt 5,24 s zusätzlicher Decode-Zeit. Das ist eine zeitliche Aufschlüsselung. Wie viel Zeit eine andere Entscheidung eingespart hätte, muss ein Vergleich zeigen. Der Vergleichswert über alle drei Test55-Antworten ist 22,86 t/s. Die ähnlich lange Antwort allein erreichte 23,72 t/s. Sie nutzte einen bereits gefüllten Cache. Die neue Antwort begann mit kaltem Prefill.

In Test57 erreichten die drei DFlash2-Breiten 19,23 / 15,22 / 28,07 t/s und die 42 Runden mit exakten Kopien 48,22 t/s. `Q4R_CONTROL46 muse=1 pause=1` verwendet die separate Breitenwahl über `muse39_width` und die Pausenlogik. Eine Korrektur allein an `choose57` würde diesen Fall nicht abdecken.

## Nachrechnung und Grenzen

1. [Auswerter](../verification/analysis57/report.py) mit `--test` und anschließend je lokalem Protokoll ausführen. Für Abschlüsse `Q4R_REQUEST` gegen `Q4R_END55` abgleichen. Nur regulär beendete Anfragen mit Zeitmessung aufnehmen. Für Abbrüche die Differenzen zwischen `Q4R_DECODE_PROGRESS`, `Q4R_PROGRESS36` und den jeweiligen Endzählern getrennt auswerten.
2. Prefill in t/s als `1000 × Σ pp / Σ pp_ms`, Decode als `1000 × Σ(gen − 1) / Σ gen_ms` berechnen. Flash über `Q4R_MEDIA55` gruppieren. Für die Rundenbilanz dieser Serien gilt `Runden = Σ(gen − 1 − accepted)`. Gegen die Quellzähler prüfen. Die erste Ausgabe je Anfrage steckt bereits in der Prefill-Zeit.
3. Für Test55-Medien die Breiten aus `Q4R_ROUND36` summieren. Für Test57 und Muse `Q4R_ROUTE45` nach Quelle und angeforderter Breite gruppieren, Raten als `1.000.000 × Σ emitted / Σ us` berechnen. Suchzeiten und Bildzeiten sind Teil der übergeordneten Messung. Ausgegebene Textqualität, Tokenperioden und Zeit bis zur sichtbaren Ausgabe sind in den Summen nicht enthalten.

[Entscheidungen und nächste Versuche](ROADMAP.md) · [Quellstand reproduzieren](../verification/analysis57/README.md)
