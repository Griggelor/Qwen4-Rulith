# Nano, Verifikation und nächste Implementierung

20. Dezember 2026 · [Zeitprofil und Muse](TEST41_ARCHITEKTUR.md) · [Gerätedaten](TEST40_RESULTS.md) · [Flash Next](TEST41.md)

## 3. Mistral Nano

Für 7.359 neue Token braucht Nano rund 22,12 s. Es müsste für 1.000 Token/s auf 7,36 s und für 2.000 Token/s auf 3,68 s kommen. Den 332,62 Token/s beider Läufe entsprechen 66,7 % bzw. 83,4 % einzusparende Gesamtzeit. Selbst ein vollständig kostenloser Anteil von 60 % ergäbe bloß 832 Token/s. Die Planung muss mehrere Teile des Graphen zusammen erfassen.

### Wo die Arbeit liegt

Im gestagten `src/models/nemochonk.cpp` führt `build_trunk` durch 40 Schichten mit 32 GDP- und acht Attention-Mischern. Vier dichte und 28 geroutete FFNs ergänzen sie. In einem der ersten 2.048er-Blöcke sieht man 658 gewöhnliche Matrixoperationen, 56 geroutete, 32 GDP- und acht Flash-Attention-Knoten. Die Blöcke mit acht zusätzlichen Index- und Maskenoperationen liegen zeitlich nahe am ersten Block ohne diese Indexierung. Das reicht für eine nachgeordnete Prüfung des Indexers bei kurzem Kontext. Lange Verläufe brauchen ein eigenes Profil.

| Gezählte Projektionen | GOP pro Token | Anteil an diesen Operationen |
| --- | ---: | ---: |
| GDP einschließlich Ein-, Steuer- und Ausgangsprojektionen | 3,945 | 38,3 % |
| Geroutete W1 und W2 | 3,523 | 34,2 % |
| Gemeinsame Experten, Router und Projektionen auf bzw. von 768 | 1,762 | 17,1 % |
| Dichte FFN | 0,604 | 5,9 % |
| Attention-Projektionen | 0,459 | 4,5 % |
| **Summe** | **10,293** | **100 %** |

Der [Rechner](../verification/analysis41/budget41.py) lässt die Rekurrenz selbst, Faltung, Sortieren, Indexsuche, Attention-Interaktionen, Aktivierungen und Entwurf aus. Zeitanteile lassen sich daraus nicht ablesen. Die Projektionen allein entsprächen bei 1.000 bzw. 2.000 Token/s etwa 10,3 bzw. 20,6 TOPS. Die Lücke zwischen gezählter Rechenmenge und gemessener Zeit macht Nano zu einem guten Kandidaten für Änderungen am Datenfluss.

### A. GDP und Projektionen

1. `build_gdp` bildet `concat(Q,K)` und danach `concat(QK,V)`. Für 32 Schichten, F32 und 2.048 Token ergibt das zusammen 14,25 GiB logisches Lesen und Schreiben. Das sind keine gemessenen DRAM-Bytes. Eine Projektion mit mehreren Ausgabebereichen kann direkt an die finalen Offsets schreiben. Dieselbe Eingabe nur bei identischem Aktivierungsformat und identischer Rundung einmal quantisieren. Getrennte Gewichte und Typen beibehalten, den Faltungszustand und alle Strides prüfen. In der ersten Variante keine LoRA-, Mehrfachnutzer- oder Aliasfälle.
2. Zuerst den bestehenden Schalter `Q4R_NANO_MMB39=gfx1151` isolieren. Danach [GDP40](TEST40_GDP.md) mit `Q4R_NANO_GDP40=gfx1151` gegen die unveränderte Auswahl. Der vorhandene Versuch führt drei Updates in Reihenfolge aus und behält die äußere Breite 128. Er darf obere Spalten nur unter seinen Null- und Endlichkeitsbedingungen überspringen.
3. Wenn der Scan dominiert, einen rechteckigen Zustand mit 64 produktiven Spalten untersuchen. Für reine, neu gestartete Zustände die übrigen Spalten an Schnittstellen rekonstruieren. Bei nichtleerer oberer Hälfte, fehlender Garantie, abweichenden Sequenzen oder ungeeigneter Momentaufnahme den vollständigen Pfad wählen. Vor und nach Blockgrenzen Zwischenzustände, letzte Zeilen, Fortsetzung, Abbruch, Teilannahme und Wiederherstellung mit der Referenz vergleichen. Die bereits vorhandene FP32- und die WY-Reihenfolge getrennt ausweisen.

### B. Experten so gruppieren, dass die Kacheln besser gefüllt sind

Zehn von 512 Experten pro Token ergeben bei 2.048 Eingaben 20.480 Zuordnungen je Schicht, im Mittel 40 Zeilen pro Experte. Bei gleichverteilten unabhängigen Token werden fast alle Experten mindestens einmal benötigt. Ein einziger Durchlauf aller gerouteten Gewichte über 28 Schichten entspräche rund 47,9 GB. Eine Aufspaltung des letzten 1.215er-Blocks in 1.024 und 191 kann einen zusätzlichen Gewichtsdurchlauf auslösen. Im aktuellen N5-Versuch sind nur 512, 1.024 und 2.048 vorgesehen. Die Resteinträge brauchen einen eigenen Vergleich.

**Neuer [CPU-Prototyp](../verification/analysis41/routes41.py).** Je Größe und Verteilung 32 synthetische Folgen mit je zehn verschiedenen IDs pro Token. Gleichverteilung über 512 oder vier aus einer Gruppe von 64 und sechs aus den übrigen 448. Fester Zufallsstart, Grenzfälle und Rückabbildung auf die ursprünglichen Tokenpositionen. Für jeden Experten volle 64er-Blöcke vorsehen. Der Rest kann bei höchstens 48 Zeilen durch eine kleinere Kachel laufen. Beide Größen verwenden in diesem Modell 128 Ausgabereihen. Nutzungsgrad ist die Anzahl echter Zuordnungen geteilt durch alle berechneten Zeilen einschließlich Auffüllung.

| Eingaben | Verteilung | Bisher → Versuch | Nutzungsgrad vorher → nachher | Berechnete Zeilen | Aktive Gruppen W1 + W2 |
| ---: | --- | --- | ---: | ---: | ---: |
| 512 | gleichmäßig | 16 → 16/32 | 60,93 → 60,93 % | 0 % | −2,51 % |
| 1.024 | gleichmäßig | 48 → 16/32 | 41,67 → 70,18 % | −40,62 % | +100,88 % |
| 1.024 | konzentriert | 48 → 16/32 | 37,11 → 76,95 % | −51,77 % | +110,93 % |
| 2.048 | gleichmäßig | 64 → 48/64 | 62,49 → 80,85 % | **−22,71 %** | **0 %** |
| 2.048 | konzentriert | 64 → 48/64 | 52,72 → 65,86 % | **−19,94 %** | **0 %** |

Das Modell vergleicht Varianten des experimentellen [N5](TEST40_EXPERTS.md). In den beiden Test40-Sitzungen war N5 aus. Eine Einsparung gegenüber dem ausgelieferten Standard oder eine GPU-Beschleunigung ist daraus nicht ableitbar. 1.024 Zeilen wirken auf den ersten Blick attraktiv, erfordern hier wegen der kleineren Ausgabekachel etwa doppelt so viele aktive Gruppen. Bei 2.048 bleibt deren Zahl gleich. Leere Arbeit im physischen Startraster, Verteilung der Arbeit, zusätzliche Starts und tatsächliche Laufzeit müssen gemessen werden.

**Umsetzung für gfx1151.** Zuerst die beiden N5-Richtungen einzeln bei gleicher Kachelbreite rechteckig und kompakt vergleichen. Für die Kombination nur eine [gemeinsame Sortierung](TEST40_ROUTES.md) verwenden. Die Expertengrenzen auf dem Gerät in zwei disjunkte Listen `(Experte, Anfang, gültige Zeilen)` zerlegen. Je Richtung zwei fest begrenzte Raster mit einer geräteseitigen Längenprüfung verwenden. W1 in sortierte Reihenfolge schreiben, Aktivierung und Quantisierung in dieser Reihenfolge halten, W2 genau einmal zurückordnen. Kein Rücklesen der Längen durch die CPU im Zeitpfad. Speichergrößen und Lebensdauer für Graph-Wiederholungen beweisen. Bei Überlauf, ungültigen Offsets oder fremden Lesern auf den bisherigen Weg zurückfallen. Durchgängige Zeiten von Sortierung bis W2 inklusive aller Zusatzarbeiten vergleichen.

### C. Verlustfreie Komprimierung

Ein MXFP4-Block enthält 16 Byte Werte und ein Byte Skala für 32 Gewichte. Selbst ein kostenloses Weglassen aller Skalen würde nur 1/17 der Bytes betreffen. Die [eigene CPU-Referenz](../verification/analysis41/compression41.py) speichert für 128 Skalen eine Basis, drei häufige aufeinanderfolgende Exponenten als Zwei-Bit-Codes, einen Ausnahmecode mit exakten Originalbytes und einen acht Byte großen Deskriptor. Der Rang im Ausnahmefeld lässt sich über Bitzählung bestimmen. Bei Wachstum einer Seite bzw. des ganzen Tensors greift ein Rohdatenpfad.

| Synthetische Eingabe | Verbleibende Skalenbytes | Ersparnis am gerouteten MXFP4-Datenstrom |
| --- | ---: | ---: |
| Nur drei benachbarte Exponenten | 31,25 % | 4,04 % |
| Mischung mit 0 und 255 | 71,83 % | 1,66 % |
| Gleichverteilte Bytes | 100 % | 0 % |

Alle getesteten Bytes wurden exakt rekonstruiert, auch für wechselnde rohe und kodierte Seiten. Bei idealer Verteilung aller rechnerisch 2.919.235.584 Skalen inklusive MTP läge die Ersparnis dieses Formats bei rund 1,87 GiB. Ein echtes Histogramm der Gewichte fehlt. Die komprimierte Darstellung muss direkt lesbar sein und die ursprüngliche Kopie ersetzen, damit die Speicherkapazität profitiert. Entpacken, indirekte Zugriffe, temporäre Doppelspeicherung und das aktuelle verschachtelte Layout sind Kosten. Dieser Ansatz ist primär für Speicherknappheit interessant. Er kann die Prefill-Lücke allein nicht schließen.

## 4. Entwurfstiefe und Wörterbuch unabhängig steuern

Die [Rundenanalyse](../verification/analysis41/windows41.py) erfasst je Quelle die Zeit bis zur Annahme. Der Ertrag ist ein reguläres Token plus die Zahl der übernommenen Vorschläge. Der Enddurchsatz der vollständigen Antwort berücksichtigt zusätzlich die übrigen Serverzeiten. Die Breiten wurden adaptiv gewählt, deshalb variieren auch Schwierigkeit und Position im Verlauf.

| Quelle | Breite | Runden | ms/Runde | Token/Runde | Token/s bis Annahme | Vollständig angenommen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Muse DFlash-2 | 1 | 240 | 95,78 | 1,59 | 16,57 | 141 |
| Muse DFlash-2 | 2 | 774 | 96,54 | 1,79 | 18,55 | 214 |
| Muse DFlash-2 | 3 | 1.076 | 100,89 | 2,49 | 24,71 | 398 |
| Muse exakt | 3 | 209 | 91,95 | 3,81 | 41,47 | 191 |
| Nano MTP | 1 | 1.476 | 49,17 | 1,57 | 31,95 | 843 |
| Nano MTP | 2 | 847 | 60,90 | 1,81 | 29,68 | 218 |
| Nano MTP | 3 | 72 | 77,50 | 2,06 | 26,52 | 13 |
| Nano exakt | 3 | 153 | 59,31 | 3,84 | 64,69 | 137 |

**Entscheidung über eine zusätzliche Position.** Für eine Runde mit Dauer T und Ertrag Y lohnt eine Erweiterung genau dann, wenn `ΔT < T × ΔY / Y`. Bei stabilen bisherigen Vorschlägen ist `ΔY` die Chance, dass alle bisherigen Positionen passen, multipliziert mit der bedingten Trefferchance der weiteren Position. Bei Muse DFlash-2 trifft die dritte Position 398 von 506 Mal, wenn sie erreicht wird. Entscheidend für eine vierte Position ist der Anteil 398 von 1.076 an *allen* Runden. Bei einem nichtkausalen Draft kann eine andere Breite auch die früheren Vorhersagen verändern. Dann müssen ΔT und ΔY direkt verglichen werden.

| Quelle bei Breite 3 | Alle drei richtig | Maximaler Mehraufwand bei angenommenen 70 % Trefferchance für Position 4 |
| --- | ---: | ---: |
| Muse exakt | 91,39 % | 15,42 ms |
| Muse DFlash-2 | 36,99 % | 10,48 ms |
| Nano exakt | 89,54 % | 9,69 ms |
| Nano MTP | 18,06 % | 4,76 ms |

Die 70 % sind ein Rechenbeispiel. Die tatsächliche vierte Position wurde in diesen Läufen nie gemessen. Auch sehr gute längere Kopien helfen nur an Stellen mit echtem Textangebot. Über alle 5.484 zeitlich gezählten Muse-Token hätten die beobachteten vollständig erfolgreichen Dreierkopien bei gleichbleibenden Startpunkten höchstens 191 vierte Positionen. Bei Nano sind es 137 von 4.739. Eine echte längere Kette verschiebt Startpunkte und kann ganz andere Treffer erzeugen.

### Konkreter Aufbau einer längeren Verifikation

- **Zunächst ohne Einfluss auf die Ausgabe** bei exakten Wiederholungen mögliche Fortsetzungen der Längen 4–7 mit später bestätigten Token vergleichen. Nach Signatur des Modells, exakter Länge 6–11 bzw. 12–16, Kontextband, Mediengrenze und restlicher Kapazität gruppieren. Nur Summen protokollieren. Ersten Fehler, vollständige Übernahme und abgebrochene Fortsetzungen getrennt zählen.
- **Eigener Pfad für lange Kopien.** Den bisherigen `width32`-Vertrag bis drei unverändert lassen. Kandidat im Slot mit Länge und gültigem Vorlauf, kein Überschreiten von Bild-, Steuer- oder Endpositionen. Nur bei genügend reservierten Prüfzeilen, KV-Plätzen, GDP-Momentaufnahmen und freiem Ausgabebudget weitergehen. Ein n-Token-Angebot benötigt bis zu n+1 Prüfzeilen. MTP- und DFlash-Sampler haben verschiedene Verträge. Den nativen Zielzug pro Position, Grammatikzustand, Wiederholungsstrafen und ersten abweichenden Zielzug exakt erhalten. Alle abgelehnten Zustände von Ziel und Hilfsmodell zurücksetzen. Das bloße Anheben einer Konstanten verletzt heutige Array- und Rollbackgrenzen.
- **Muse getrennt untersuchen.** Erst echte DFlash-Breite vier anhand von `Q4R_ROUND36` belegen. Der [bestehende Schalter](TEST39.md) `Q4R_MUSE39_SYNC_DEFAULTS=4` kann mit angeforderter und initialisierter Vier die bisherigen Dreiergrenzen anheben. Änderungen durch Studio und die aktive Tabelle weiter respektieren. Bei konstanten 98,01 ms sind für 30 / 40 / 50 Token/s im Mittel 2,94 / 3,92 / 4,90 Token je Runde nötig. Mit höchstens drei Vorschlägen ist bereits bei vier Token Endpunkt. Für 50 müssen die Runden kürzer oder ergiebiger werden.
- **Nano getrennt untersuchen.** Zuerst echte Messungen bei 1 und 2 gegenüber Auto. Bei drei ist die Stichprobe klein und der Mehrertrag gering. Erst wenn die Verifikation mehrerer Zeilen günstig wird, ein verzweigtes MTP mit gemeinsamem Elternzustand simulieren. Für jeden Ast brauchen Attention-Maske, GDP, Faltung, Position, RNG und Rollback einen nachweislich korrekten Pfad. Ein besserer Trefferanteil kompensiert nicht automatisch zusätzliche Zeilen.
- **Flash Next im Test41.** Die vollständige Suche verwendet die sechs letzten Token als Schlüssel und vergleicht bis zu 16 wirkliche IDs. Nach Möglichkeit wird eine zweite Fundstelle geprüft. Wenn keine exakte Fortsetzung vorliegt, folgen das Chat-Lexikon und die Suche mit einer Einfügung, Löschung oder Ersetzung. Ein verworfenes stärkeres Angebot bleibt verworfen. Bei der MTP-Übergabe wählt eine leere Vorschlagsverteilung pro Stelle den vorhandenen Zielzug mit Vergleich. Die CPU-Probe reicht bis zum Kopieren der Vorschläge an diese Schnittstelle. Ein reales multimodales Modell muss noch zeigen, wie häufig und wie gut die Quellen arbeiten.

## 5. Einordnung externer Implementierungen

[Crucible, Nano](https://github.com/jaedync/crucible-strix-halo/blob/d11bf196841288afb9f7ec375dd3c353786491e1/CHANGELOG.md#L175-L196) berichtet unter ROCm auf derselben GPU-Familie für 16K einen Zuwachs um 41,6 % auf 2.516 Token/s. Gemeinsam geändert wurden unter anderem der GDP-Scan mit einem Start pro Schicht und Block, 4.096er-Promptblöcke, Entpacken im lokalen Speicher und die Übergabe zwischen dichten Projektionen. Weitere Varianten betreffen Skalenkompression, eine begrenzte Vorauswahl am Ausgabekopf und verzweigte MTP-Verifikation. Andere [Gewichtstypen, Präzisionsentscheidungen](https://github.com/jaedync/crucible-strix-halo/blob/d11bf196841288afb9f7ec375dd3c353786491e1/CHANGELOG.md#L212-L225), Software und Tests verhindern eine direkte Übertragung. Die 41,6 % stammen aus einem Paket mehrerer Änderungen. Kein Einzelkernel erhält diese Zahl zugeschrieben.

[Annul, Muse Glimmer 1.5](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/docs/MUSE-GLIMMER-15-BENCHMARKS.md) berichtet für einen GPU-residenten DFlash-Versuch etwa 4,16–5,33 Token pro Schritt und 28,72–34,54 Token/s. Der kalte Prefill liegt in den vergleichsweise langen Fällen nur bei etwa 333–365 Token/s. Gewichte, Ausgabekopf, Greedy-Auswahl, Draftbreite und Laufzeit unterscheiden sich. Interessant sind der Ertrag pro Runde und die gemeinsame Nutzung von Gewichten. Für die Windows-Engine sind diese Berichte Anregungen. Fremder Implementierungscode wurde nicht übernommen.

## 6. Mess- und Abnahmeplan

| Versuch | Kontrolle | Entscheidungskriterium |
| --- | --- | --- |
| M0 · Muse-Ziel | DFlash-2 aus / an, gleicher Prompt, einmal Kaltdurchlauf mit nur erstem Token und separat Ausgabe mit festem Budget | Zeit bis erstes Token, vollständige Promptzeit, GPU-Gruppen, Transfer und Restblock getrennt |
| M1 · Muse FFN | Paar aus / an, Down einzeln, dann Kacheln je Richtung. Erst danach neues Layout | Tatsächlicher Dispatch, korrekte Zwischenwerte, sinkende Gesamtzeit einschließlich Umwandlung und Speicher |
| M2 · Muse Ausgabe | Breite 3 / nachgewiesene 4, exakte Quelle separat an / aus | Endzeit pro bestätigtem Token und komplette Aufgabe, einschließlich Fehlversuchen |
| N0 · Nano | Ohne MTP, MTP kurz und Auto. Dichte Produkte und GDP einzeln | Verschiebung der Wartezeit von wirklicher Geräteersparnis unterscheiden |
| N1 · Nano W1/W2 | Standard, N5 rechteckig, kompakt, gemeinsame Sortierung, gepackt, dann 48/64 | Echte Routingverteilung, Parität in der ursprünglichen Reihenfolge, Dauer einschließlich Sortierung und Restblock |
| F0 · Flash | [Test41-Protokoll](TEST41.md) | Freigabe je Quelle, geprüfte und angenommene Token, Bildfolge, Suchzeit, gesamte aktive Zeit |

Den [Benchmarkvertrag](BENCHMARK_PROTOCOL.md) beibehalten. Gleiche Modell- und Kopf-Hashes, Treiber, Leistungsprofil, Vorlage, Sampling, Cachetyp, Kontext, Batch, ein Slot und keine Fremdlast. Geladenes Modell einmal aufwärmen. Für kalte Prompts Anfangscache nachweislich leer. Für Folgefragen gemeinsame, gewählte und neu berechnete Positionen erfassen. Zuerst Originalgrößen und 2K, 8K, 16K, 32K, anschließend lange reale Kontexte bis 200K bei ausreichendem Speicher. Wechselnde Reihenfolge, mindestens drei und für knappe Ergebnisse fünf oder mehr Paare. Median, Streuung, Rohzähler und Einzelunterschiede berichten.

Geräteausführung und Korrektheit in eigenen Diagnoseläufen prüfen. Bei mathematisch unverändertem Pfad Operationsergebnisse, Logits, akzeptierte Präfixe, Cache- und Zustandsfortsetzung einschließlich Abbruch und Rücksprung vergleichen. Für stochastische Ausgabe mit Standard-Seed die Verteilung und die Qualität über Wiederholungen prüfen. Ein fester Seed kann die automatische Wahl deaktivieren. Bei Qualitätsänderung, unzulässigen Zuständen oder Speicherüberschreitung verwerfen. Ein fehlender Dispatch ist ein blockierter Versuch. Erst bei Gewinn der vollständigen Aufgabe außerhalb der Messstreuung und bestandener Parität einen Standard ändern.
