# Test59 · Nano im langen Agentenlauf

**22.12.2026** · [Erste Studio-Serie](FIELD59.md) · [Planer und Strix-Vergleich](STRIX60.md) · [Roadmap](ROADMAP.md) · [Baustand](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23)

**Der Decode bleibt bis 187.086 Kontextpositionen bei rund 34 t/s. Die neuen Eingaben nach dem ersten Schritt kosten weitere 108,80 Sekunden. Neun Anfragen scheitern bereits bei der Prüfung der Nachrichtenfolge.**

## Zuordnung und Grenzen

Der Modellkopf des neu eingereichten Langlaufs nennt `Mistral 5 Nano Preview` und `nemochonk`. Der Prozess meldet `owner=mtp projector=1 slots=1`. Die Zuordnung zu Nano ist eindeutig. Der frühere Muse-Lauf ist an `muse-glimmer` und `owner=dflash2` erkennbar. Seine zwei Antworten werden separat ausgewertet. Für Muse liegt hier kein entsprechender langer Werkzeuglauf vor.

Windows HIP auf der Radeon 8060S, Test59, ein Slot, physischer und logischer Batch 2.048, Temperatur 0,6. Der Einsatzzweck mit Werkzeugen ist vom Anwender beschrieben. Der Servermitschnitt erlaubt keine verlässliche Zuordnung zu einzelnen Werkzeugen oder Aussagen über den Erfolg ihrer Arbeit. Es werden ausschließlich aggregierte Messwerte dokumentiert.

## Serverzeiten

| Abschnitt | Frische Positionen | Prefill | Prefill t/s | Ausgabetokens | Decode | Decode t/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Erste Antwort, ein Bild | 125.386 | 181,479 s | 690,91 | 412 | 12,675 s | 32,43 |
| 12 Folgeantworten | 39.517 | 108,799 s | 363,21 | 21.524 | 632,616 s | 34,00 |
| Alle 13 Antworten | 164.903 | 290,279 s | 568,09 | 21.936 | 645,291 s | 33,97 |

Die Summe von Prefill und Decode beträgt 935,570 Sekunden, davon 69,0 % Decode. Modellstart, abgelehnte Anfragen, Werkzeuglaufzeit und Clientpausen sind darin nicht enthalten. Die große Eingabe hatte 2.048 wiederverwendete Positionen. Das einzige neue Bild kostete 1,335 s Kodierung und 1,481 s Bild-Decode für 883 Zeilen. Diese 2,816 s stecken schon im Prefill. In der früheren Nano-Serie liefen neun Bilder im ersten Auftrag. Die Fälle unterscheiden sich auch in Länge und Cachezustand.

| Antwort | Wiederverwendet | Frisch | Prefill t/s | Ausgabe | Decode t/s | Kontext am Ende |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2.048 | 125.386 | 690,91 | 412 | 32,43 | 127.845 |
| 2 | 127.845 | 3.079 | 402,37 | 51 | 31,94 | 130.974 |
| 3 | 130.974 | 2.545 | 380,73 | 58 | 34,66 | 133.576 |
| 4 | 133.576 | 2.862 | 398,11 | 1.195 | 35,18 | 137.632 |
| 5 | 136.438 | 7.413 | 391,45 | 1.873 | 33,34 | 145.723 |
| 6 | 145.723 | 7.304 | 371,13 | 2.771 | 35,83 | 155.797 |
| 7 | 155.797 | 2.997 | 351,32 | 3.575 | 32,53 | 162.368 |
| 8 | 162.368 | 7.185 | 342,93 | 2.366 | 33,42 | 171.918 |
| 9 | 171.918 | 589 | 303,87 | 281 | 36,48 | 172.787 |
| 10 | 172.787 | 1.715 | 331,53 | 840 | 34,13 | 175.341 |
| 11 | 175.341 | 954 | 310,17 | 595 | 35,59 | 176.889 |
| 12 | 176.295 | 1.935 | 329,73 | 1.190 | 34,53 | 179.419 |
| 13 | 179.419 | 939 | 301,18 | 6.729 | 33,98 | 187.086 |

Die Antworten 2 bis 4 erreichen gewichtet 394,23 t/s Prefill, die Antworten 9 bis 13 noch 319,82 t/s. Die späteren Eingaben sind auch kürzer. Für den Einfluss der Kontexttiefe dieselbe Anzahl frischer Tokens an mehreren Positionen messen. Die letzte Antwort allein dauert 198,014 s im Decode und 3,118 s im Prefill. Zehn Prozent weniger Decode-Zeit über den gesamten Lauf entsprächen rund 64,5 s, zehn Prozent weniger Prefill-Zeit rund 29,0 s. Das sind Rechenbeispiele zur Priorisierung.

## Neun Fehler vor der Generierung

**FAIL für die Annahme der betroffenen Anfragen.** Nach Antwort 4, 5, 6 und 7 stehen jeweils 2, 3, 2 und 2 Fehler mit Code 400. Alle betreffen mindestens zwei aufeinanderfolgende Nachrichten mit der Rolle `assistant` am Ende. Die [Eingabeprüfung des verwendeten Rulith-Stands](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server-common.cpp#L1683-L1704) lehnt diesen Fall bei automatischem Assistenten-Prefill und ohne gewählte Fortsetzung vor der Generierung ab. Eine fortzusetzende Nachricht mit Werkzeugaufrufen hat eine weitere eigene Sperre.

Die neun Meldungen erlauben keine Zählung unterschiedlicher Benutzeraufgaben, Wiederholungsversuche oder verlorener Werkzeugergebnisse. Der Aufrufer und die genaue Nachrichtenstruktur bleiben offen. Alle vier Gruppen wurden von einer erfolgreich generierten Antwort gefolgt. Ein zeitlicher Zusammenhang mit einem Cache-Rücksprung besteht nur bei der ersten Gruppe.

**Prüfplan.** Synthetische Folgen mit einem oder mehreren Aufrufen, passenden Ergebnissen, einer fehlenden Antwort, zwei abschließenden Assistentenrollen, leerem abschließenden Teil und expliziter Fortsetzung prüfen. Streaming und gewöhnliche Antwort, Chat- und gegebenenfalls übersetzte API getrennt erfassen. Nur Rollentypen, Anzahl der Teile, Zustand der Aufrufzuordnung, gewählte Fortsetzung, Endpunktklasse und Fehlerkategorie protokollieren. Weder Inhalt noch Kennungen speichern. Bei legalem Verlauf die erste fehlerhafte Umwandlung korrigieren. Mehrdeutige Listen weiter mit klarer Diagnose ablehnen. Keine stillen Rollenverschmelzungen und keine erneute Ausführung eines Werkzeugs.

## Präfix und Wiederherstellung

Beim Start wurden 23 Checkpoints und der Zustand des Drafters geladen. Für die erste Anfrage passte ein Checkpoint mit 2.048 Positionen. Zehn der zwölf Folgeanfragen übernahmen den gesamten zuletzt gemeldeten Kontext. Zwei griffen bei verändertem Ende auf einen älteren Checkpoint zurück.

| Antwort | Letzter Stand | Gleicher Präfix laut Slotwahl | Tatsächlich verwendet | Gemeinsame Positionen erneut verarbeitet |
| --- | ---: | ---: | ---: | ---: |
| 5 | 137.632 | 137.621 | 136.438 | 1.183 |
| 12 | 176.889 | 176.832 | 176.295 | 537 |

Die 1.720 gemeinsamen Positionen entsprechen 4,35 % der 39.517 frischen Folgepositionen. Bei den jeweiligen Durchschnittsraten ergibt das rechnerisch rund 4,65 s. Das ist keine garantierte Einsparung. Ein dichteres Checkpoint-Raster kann selbst Zeit und Speicher kosten. Wichtiger ist hier der Durchsatz bei tiefem Kontext. `restores=0` in den Endzählern widerspricht den sichtbaren Checkpoints vor dem Prefill nicht.

**PASS für 13 abgeschlossene Generierungen.** Alle 13 mit `armed=1`, ohne `Q4R_REPEAT58`, Abbruch, Kürzung oder terminales Replay. Ob Antworten sinnvoll und frei von inhaltlicher Wiederholung waren, ist offen. Der Prozess endete mit `killed` und Exitcode 1 nach Leerlauf und Speichermeldungen, rund 159 s nach der letzten Antwort. Die Ursache des Prozessendes ist unbekannt. Das Protokoll zeigt dabei keine unterbrochene Generierung.

## Ausgabekosten und Wörterbuch

Alle 9.290 ausgewiesenen Runden verwendeten MTP mit Breite drei. 12.633 von 27.870 vorgeschlagenen Tokens wurden angenommen (45,33 %). Mit je einem weiteren Token je Verifikation ergibt das 21.923 Tokens nach dem ersten Token jeder Antwort, im Mittel 2,36 je Runde bei 69,46 ms pro Runde.

| Vorschlagsposition | Treffer | Anteil aller Runden | Anteil nach Erreichen der Position |
| --- | ---: | ---: | ---: |
| 1 | 6.447 | 69,40 % | 69,40 % |
| 2 | 3.933 | 42,34 % | 61,01 % |
| 3 | 2.253 | 24,25 % | 57,28 % |

Im ersten [Nano-Lauf](FIELD59.md) erreichte die dritte Position 16,0 % aller Runden. Hier liegt sie bei 24,25 %. Bei identischen ersten beiden Treffern müsste Breite zwei die Rundenzeit um mehr als 10,28 % senken, um denselben Durchsatz zu übertreffen. Rechnung mit unveränderten Runden und Treffern der ersten beiden Positionen, `2253 / 21923`. Eine andere Breite verändert die Folgeschritte. Deshalb Breite drei als Kontrolle behalten.

In 207 Zeitfenstern mit positiver Draftzeit, mindestens 30 Durchläufen und genau vier Zeilen je Durchlauf entfallen von 631,494 s etwa 25,1 % auf `draft_us` und 67,8 % auf `decode_us`. Die Zähler sind Zeitabschnitte des Servers. Bei 58 großen Fenstern mit `draft_us=0` und mindestens 512 Zeilen liegen 229,318 von 251,719 s in `catchup_us`. Ohne Synchronisationsgrenzen kann vorangegangene GPU-Arbeit darin stecken. Vor Änderungen am Nachführen getrennte HIP-Ereignisse für Zielgraph, Warten und Drafter messen.

In 65 Fortschrittsmeldungen steht `lookup_kept=0`. Die vollständigen Rundensummen bestätigen ausschließlich MTP. `Q4R_COPY43 stage=reserve` belegt die Reservierung für bis zu fünf Kopiertokens. Das Ausbleiben bestätigter Kopien verrät weder die Anzahl der Suchen noch den Ablehnungsgrund. Der [bisherige Nano-Pfad](../research/test44/patches/tools_server_server-context.cpp.patch) schließt den erweiterten Textabgleich bei geladenem Projektor bzw. Medienanteilen aus. Für den nächsten Bau Suchfreigabe, geprüfte Quellen, Treffer, Veto und echte Zeitersparnis trennen. Nur eindeutig abgegrenzte Textabschnitte prüfen.

## Nachrechnung

Den [Test59-Parser](../verification/analysis59/report.py) mit dem letzten Prozess abgleichen. Je Antwort `cached + pp + gen − 1 = ctx`, `verifies + accepted = gen − 1` und `stream_through = gen` prüfen. Zeitgewichtet über vollständige Antworten `1000 × Σ pp / Σ pp_ms` und `1000 × Σ(gen − 1) / Σ gen_ms` verwenden. Die 13 Endzähler wurden separat mit den Runden, Angeboten, Treffern und Streaming-Zählern abgeglichen. Fehler vor dem Start, Leerlauf und Checkpoints separat auswerten. Keine Rohdaten in Git.
