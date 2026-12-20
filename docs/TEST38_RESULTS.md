# Test38 auf der Radeon 8060S

20. Dezember 2026 · [Paket und Quellstand](TEST38.md) · [Studio-Anleitung](TEST38_STUDIO.md) · [Test37](TEST37_RESULTS.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md)

**Muse Glimmer 1.5 INT4 mit DFlash-2 und Nano MXFP4 MoE mit Auto-MTP laufen in Studio.** Die neue Muse-Projektion ist bei zwei Blockgrößen nachgewiesen. Die effektive Prüfbreite blieb immer drei. Nano hat erstmals ein bestätigtes N4-Ladeprofil. Das Chat-Lexikon lieferte in allen acht Nano-Antworten angenommene Token. Der Zeitstartwert aus der vorigen Antwort blieb in allen sechs Folgefragen aus.

## Messwerte

Die drei Muse-Läufe heißen in zeitlicher Reihenfolge M4a, M6 und M4b. Die Ziffer nennt das beim Laden gewünschte Maximum. Für Muse sind Rohdaten, beobachtete Abschnitte mit normaler Rundenzeit und eine Schätzung für den gesamten Ausgabemix getrennt ausgewiesen. Für Nano gibt es keinen vergleichbaren Hinweis auf eine zweite Laststufe. Es erfolgt keine Korrektur.

| Lauf | Antworten | Kalter Prompt | Kalter Prefill in tok/s | Gemessene Ausgabetoken | Decode in s | Roh in tok/s | Normale Abschnitte in tok/s | Schätzung ohne Zusatzlast in tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M4a | 10 | 11.335 | 418,88 | 2.109 | 70,161 | 30,06 | 33,21 | 33,67 |
| M6 | 7 | 16.124 | 412,31 | 2.198 | 95,146 | 23,10 | 26,76 | 26,59 |
| M4b | 21 | 11.545 | 411,40 | 12.024 | 612,959 | 19,62 | 21,93 | 22,29 |
| **Muse gesamt** | **38** | **39.004** | **413,93** | **16.331** | **778,265** | **20,98** | **23,51** | **23,85** |
| N3 | 3 | 23.288 | 330,41 | 707 | 23,112 | 30,59 | – | – |
| N4 | 5 | 23.288 | 332,03 | 1.263 | 39,459 | 32,01 | – | – |
| **Nano gesamt** | **8** | **46.576** | **331,22** | **1.970** | **62,571** | **31,48** | – | – |

Ein kalter Start je Prozess mit `cached=0`. Die Summenzeilen teilen die gesamte Tokenzahl durch die gesamte zugehörige Zeit. Der Decode zählt pro Antwort `gen - 1`, da das erste Token aus dem Prefill stammt. Die Spannweite der Einzelantworten beträgt bei Muse 10,48–39,32 und bei Nano 28,86–35,31 tok/s. Alle fünf Prozesse verwenden einen Slot, 262.144 Kontextpositionen, F16-KV, Ziel-Batch und physischen Ziel-Batch von 2.048, Temperatur 0,6, Top-k 20 und Top-p 0,95. ROCm meldet 53/53 ausgelagerte Schichten für Muse, 6/6 für den Assistenten und 42/42 für Nano. Die tatsächliche Belegung steigt bis 31.382 bzw. 24.625 Positionen.

## Muse und parallele Modelllast

Für Teile der Serie ist gleichzeitige Ausführung eines weiteren Modells bekannt. Dessen eigener Prozessverlauf fehlt. Daher wird die **zusätzliche Rundenzeit** geschätzt. Die fremde Laufzeit lässt sich weder direkt abziehen noch allein aus der Tokenrate bestimmen.

Alle 6.719 DFlash-2-Runden boten genau drei Token an. Damit ist eine Prüfrunde eine vergleichbare Arbeitseinheit. Für jede Antwort werden die Differenzen der kumulativen Zähler `verifies`, `accepted`, `drafted` und `gen` aus `Q4R_DECODE_PROGRESS` mit der jeweiligen `window_us` kombiniert. Der erste Abschnitt beginnt mit einem bereits erzeugten Token. Das Reststück bis `Q4R_REQUEST` nutzt die verbleibende Zeit und die verbleibenden Zähler. In jedem Abschnitt gilt `zeitlich erfasste Token = verifies + accepted`. Die Intervalle schließen lückenlos auf die Antwortsummen. Wartezeiten zwischen Anfragen fehlen in beiden Gruppen.

| Beobachtete Abschnitte | Anzahl | Runden | Decode in s | ms je Runde | Token je Runde | Angenommene Vorschläge | tok/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Normale Rundenzeit | 208 | 5.983 | 609,597 | 101,89 | 2,40 | 8.350 / 17.949 | 23,51 |
| Erhöhte Rundenzeit | 39 | 736 | 168,669 | 229,17 | 2,71 | 1.262 / 2.208 | 11,85 |

Die beiden Gruppen liegen bei 96,85–117,14 und 177,44–246,06 ms je Runde. Die Trennung bei 140 ms liefert für jede Grenze von 120 bis 170 ms dieselben Abschnitte. Sie ist eine nachträgliche Einteilung dieser Serie. In M4a betreffen die Auffälligkeiten die Antworten 4–5, in M6 die Antworten 2–3 und in M4b die Antworten 4–6 sowie 10–13. Die Reihenfolge zählt ab der ersten abgeschlossenen Antwort je Prozess. Sieben Antworten liegen vollständig in der langsamen Gruppe, vier teils. Die 27 vollständig normalen Antworten erreichen gewichtet 23,64 tok/s und im Median 30,58 tok/s. Der Unterschied entsteht vor allem durch lange Antworten mit geringer Annahme.

**Gegenprobe innerhalb derselben Antwort.** In M4b, Antwort 6, dauern die ersten 191 Runden im Mittel 235,7 ms. Es werden 32,1 % der Vorschläge angenommen und 8,33 tok/s erreicht. Die restlichen 325 Runden benötigen 99,2 ms bei 33,3 % Annahme und 20,16 tok/s. Das ist ein klarer Lastwechsel bei fast gleicher Annahme. Der Übergang liegt ungefähr bei 4 min 39 s seit Prozessstart.

**Schätzung für dieselben Ausgaben.** Für jeden Lauf wird die gemessene Zeit der normalen Abschnitte beibehalten. Jede langsame Runde erhält die mittlere Rundenzeit der normalen Abschnitte desselben Prozesses, also 100,37 / 106,37 / 101,44 ms. Anzahl und Erfolg aller Vorschläge bleiben gleich. Von 168,67 s langsamer Abschnitte wären rund 75,15 s ohnehin angefallen. Geschätzt entfallen 7,53 / 12,49 / 73,50 s auf zusätzliche Wartezeit. Zusammen sind das 93,52 s von 778,27 s. Mit 16.331 Token in geschätzt 684,74 s ergeben sich **23,85 tok/s**. Mit dem 10. bzw. 90. Perzentil der normalen Abschnittswerte je Prozess liegt die Rechnung bei 23,80–23,92 tok/s. Diese Sensitivität ist kein Konfidenzintervall. Mögliche weitere Last, unterschiedliche Kontextlängen, Taktänderungen, Übergänge in einem Fenster und abweichende Antworten bleiben Unsicherheiten.

**Zweite Messspur.** Aus den separat protokollierten Serverzählern wurden Fenster mit mindestens zehn Durchläufen, genau vier Zeilen pro Durchlauf im Mittel und Draftarbeit ausgewählt. Im Bereich 95–120 ms je Durchlauf entfallen in 179 Fenstern mit 5.362 Durchläufen 82,04 ms auf Ziel-Decode und 15,21 ms auf den Draft. Im Bereich 220–260 ms sind es in 39 Fenstern mit 507 Durchläufen 205,30 bzw. 27,87 ms. Der größte Anstieg liegt im Zielmodell. Die Serverfenster haben andere Grenzen als die Antwortabschnitte. Diese Host-Zeiten enthalten Wartezeit und messen keine einzelnen HIP-Kernel.

## Muse · Was DFlash-2 tatsächlich ausgeführt hat

Alle drei Prozesse melden `active=1`, direkten Zugriff auf die Zielschichten und kompakten Rücktransport. Die neue Projektion wurde auf dem Gerät ausgeführt. Bei Maximum vier bleiben fünf Decoderzeilen erhalten, von denen drei projiziert werden. Bei Maximum sechs bleiben sieben Decoderzeilen und drei Projektionen. Der Decoder benötigt die nichtkausale Attention des gesamten Blocks.

**Die Dreiergrenze ist jetzt lokalisiert.** Alle 63 protokollierten Entscheidungen melden `runtime=3 table=3 table_set=1 sampled_table_set=1 sampled=1 selected=3 chosen=3`. Die [Serverlogik](../research/test38/engine.patch) berücksichtigt sowohl das Laufzeitlimit (`STRIX_SPEC_DRAFT_CAP` oder späteres Update über `/strix/spec`) als auch den Eintrag der aktiven Sampling-Tabelle (`STRIX_SPEC_DRAFT_BY_SLOTS_SAMPLED`). Die Quelle der gesetzten Werte außerhalb des Servers ist ungeklärt. Nur das CLI-Maximum zu erhöhen reicht nicht. Keine der 6.719 Runden prüfte Position vier. Der Vergleich M4 gegen M6 betrifft damit unterschiedliche Decoderblöcke bei identischer Prüfbreite. Ein Geschwindigkeitsvorteil für M6 ist nicht belegt.

| Position | Erreicht | Angenommen | Bedingte Annahme |
| --- | ---: | ---: | ---: |
| 1 | 6.719 | 4.269 | 63,5 % |
| 2 | 4.269 | 3.042 | 71,3 % |
| 3 | 3.042 | 2.301 | 75,6 % |

Eine vierte Position hätte nur nach vollständiger Annahme der ersten drei eine Chance, hier in 34,2 % der Runden. Unter der Annahme unveränderter erster drei Positionen und hypothetischen 60 % Erfolg an Position vier wären es rund 0,205 zusätzliche Token je Runde. Bei dieser Ausgabemischung und rund 102 ms normaler Rundenzeit dürfte die vierte Position höchstens etwa 8,6 ms pro Runde zusätzlich kosten, bevor der Vorteil verschwindet. Das ist eine Prüfschwelle.

**Auch ohne erkennbaren Lastwechsel variiert die Ausgabe stark.** M4b, Antwort 18, erzeugt 4.811 zeitlich erfasste Token in 250,614 s. Mit 101,5 ms je Runde ist das Rechentempo normal. Nur 2.342 von 7.407 Vorschlägen passen. Das ergibt 1,95 Token pro Runde und 19,20 tok/s. Allein diese Antwort beansprucht rund 41 % der normalen Muse-Decode-Zeit. Umgekehrt erreicht M4a, Antwort 2, mit 97,1 % Annahme 39,32 tok/s. Ein einzelner Spitzenwert ist für allgemeine Aufgaben ungeeignet.

## Nano · Regler und Chat-Lexikon

Die Maximalwerte standen jeweils doppelt in der Kommandozeile, allerdings gleichlautend als 3/3 bzw. 4/4. Beide Male gilt `conflict=0 override=0`. Bei N4 wurden `requested=4 initialized=4`, `configured=4 rollback=4` und `bound=1` bestätigt. Die wirksame Grenze liegt bei `effective=3 wide=0`. Die je 32 protokollierten Entscheidungen zeigen zusätzlich `runtime=3 table=3`. Der erste Vorschlag startete in beiden Profilen mit Breite eins. Die tatsächlichen MTP-Runden verteilen sich in N3 mit 26 / 304 / 13 und in N4 mit 366 / 202 / 53 auf die Breiten eins / zwei / drei. Die übrigen Runden kommen aus der Chat-Suche.

N4 liegt in dieser Serie 4,6 % über N3. Im N4-Prozess sinkt die Rundenzeit zwischen den ersten beiden und den letzten drei Antworten von 61,2 auf 54,2 ms. Gleichzeitig sinkt der Ertrag von 1,92 auf 1,76 Token je Runde. Die Breite eins dominiert erst in diesen letzten Antworten. Die Aufgaben waren unterschiedlich. Weder ein Vorteil der Ladegrenze vier noch ein Nutzen von vier gleichzeitigen Vorschlägen ist damit nachgewiesen.

| Quelle | Runden | Angebotene Token | Angenommen | ms je Runde bis Prüfentscheidung | tok/s bis Prüfentscheidung |
| --- | ---: | ---: | ---: | ---: | ---: |
| MTP Breite 1 | 392 | 392 | 236 | 50,89 | 31,48 |
| MTP Breite 2 | 506 | 1.012 | 452 | 61,34 | 30,86 |
| MTP Breite 3 | 66 | 198 | 66 | 74,86 | 26,72 |
| Exakte Suche | 63 | 144 | 91 | 59,19 | 41,30 |
| Lexikon | 44 | 57 | 48 | 52,06 | 40,16 |
| Phrasen | 3 | 6 | 3 | 54,71 | 36,56 |

Die Quellraten teilen Runden plus übernommene Token durch die jeweilige Zeit bis zur Prüfentscheidung. Auswahl und Inhalt hängen voneinander ab. Diese Raten sind keine separat gemessenen Antwortgeschwindigkeiten. Bei MTP Breite drei wurden nur acht dritte Token übernommen. Breite eins und zwei sind deshalb für einen kontrollierten Vergleich wichtiger.

- **Abdeckung.** Das Lexikon fand 46 Kandidaten bei 988 Suchen. Es prüfte 44 davon und übernahm 48 von 57 angebotenen Token (84,2 %). Bei den Phrasen gab es drei Treffer bei 942 Suchen. Die exakte Suche, das Lexikon und die Phrasen lieferten zusammen 142 von insgesamt 896 akzeptierten Token. Gegenüber [Test37](TEST37_RESULTS.md) stieg die Zahl der übernommenen Lexikontoken von 12 auf 48, die der Phrasentoken von 2 auf 3. Die Serien umfassen jeweils acht Antworten und 2.030 bzw. 1.970 zeitlich erfasste Token. Es gab keinen identischen A/B-Verlauf. Auch MTP hätte einige dieser Token treffen können.
- **Kosten.** Lexikon und Phrasenindex meldeten zusammen 26,255 ms Suche in 62,571 s Decode, rund 0,042 %. Darin stecken 19,433 ms für den ersten Zugriff pro Anfrage, im Mittel 2,43 ms. Die nachfolgende Modellprüfung ist separat zu bewerten. Der Anteil verdrängter Einträge an den Aktualisierungen fällt trotz größerem erfasstem Verlauf von 22.535 / 69.037 (32,6 %) auf 81.345 / 514.283 (15,8 %). Die Herkunft der Treffer aus einem bestimmten Textabschnitt ist unbekannt.
- **Lernen innerhalb der Antwort funktioniert.** Alle acht Antworten zeigen `enabled=1`, adaptive Wahl und aktive Suche. Bei den sechs Folgefragen entspricht die Zahl gecachter Positionen der vorherigen Kontextgröße. Trotzdem meldet jede Folgefrage `prior=0 widths=0`. Der neue Zeitstartwert wurde nie übernommen.
- **Ursache der fehlenden Übernahme.** Alle acht Anfragen melden `native=1` und `sampler_fit=0`. Im geprüften Quellstand schließt `common_sampler_spec_supported` bei aktivem nativem Sampling Temperatur null und Backend-Sampling aus. Damit bleibt in `q4r_can_fit30` ein vorhandener Grammatik-Sampler als Grund für `sampler_fit=0`. Sein Aufbau setzt eine nichtleere Grammatik voraus. Der Vergleich in `launch_slot_with_task` verlangt dagegen leere Grammatiken in beiden Anfragen. Das genügt zum Ausschluss. Der genaue Auslöser der Grammatik und weitere Ausschlussgründe sind im Log nicht einzeln erfasst. Eine eventuell erst später wirksame Grammatik kann bereits beim Start als Sampler vorhanden sein.

## Nachweis und nächste Vergleiche

Der [Auswerter](../verification/analysis38/evidence38.py) meldet fünf vollständige Einzelprozesse, 46 abgeschlossene Antworten mit ausgeglichenen Rundenzählern, keine fehlerhaften Datensätze, keine Wiederherstellung und keine Diagnose mit zusätzlichen Synchronisierungen. Die Standard-Zeitzeilen wurden gegen die Antwortabschlüsse geprüft. Alle 46 abgeschlossenen Antworten melden `truncated=0`. Zwischen der ersten und zweiten Antwort von M4b wurde eine weitere Anfrage mit HTTP 400 wegen mehrerer aufeinanderfolgender Assistentennachrichten am Ende abgelehnt. Sie zählt nicht als abgeschlossene Antwort. Die Prozessenden liegen nach den letzten Abschlüssen. Die Geräteprotokolle enthalten keine erneute Hashprüfung von Modell oder Paket.

**Offen bleiben direkte Vergleiche.** Diese Serie enthält weder Muse ohne DFlash-2 noch Nano ohne MTP noch gepaarte Test37-Läufe mit identischen Eingaben. Die bisherigen 21,23 bzw. 30,90 tok/s aus Test37 stammen aus anderen Aufgaben und Kontextlängen. Ein kausaler Geschwindigkeitsgewinn gegenüber Test37 ist offen.

1. Bei Muse zuerst mit fünf unveränderten Blockzeilen die tatsächlich geprüften Breiten drei und vier vergleichen. Die Herkunft der Laufzeit- und Tabelleneinstellungen klären, explizite Grenzen respektieren und `chosen`, `offered` und `source=dflash2 width` gemeinsam belegen. Zusätzlich kurze und lange Aufgaben abwechselnd mit und ohne zweite Last messen. Zeitlich synchronisierte Zähler beider Prozesse erlauben eine bessere Zuordnung.
2. Bei Nano den Grund pro verweigertem Zeitstartwert numerisch ausweisen. Gleiche aktive Grammatiken nur für eine anonyme Laufzeitschätzung untersuchen. Sampling, Grammatikprüfung und Freigabe der Verifikation unverändert lassen. N3 gegen N4 sowie exakte Suche allein gegen die zusätzlichen Quellen mit gleichen Aufgaben vergleichen.
3. Für Muse zeigen 58 erfasste DFlash-Graphen mit fünf oder sieben Zeilen jeweils `reused=0` und im Median 0,986 ms im Host-Bauabschnitt. Die Wiederverwendung ist ein kleinerer Kandidat. Der größere Messbedarf liegt beim Ziel-Decode. Für eine belastbare Entscheidung gemäß [Messprotokoll](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) mindestens drei abwechselnde Paare, gleiche Modellstände, dieselben Einstellungen und Ausgangskontexte, kontrollierten Cache, Zeit bis zur ersten sichtbaren Ausgabe, Ausgabequalität und gesamte Antwortzeit erfassen.
