# Test36 · Original-Muse laden und Nano-Runden gezielt verkürzen

19. Dezember 2026 · [Test35-Messungen](TEST35_RESULTS.md) · [Architekturanalyse](TEST35_ARCHITECTURE_AUDIT.md) · [Experimentregister](TEST35_CANDIDATES.md) · [Messprotokoll](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol)

**Historischer Plan vor der Umsetzung.** Die Tabelle zeigt den damaligen Stand. Für die aktuellen Prüfungen siehe [Windows-Paket](TEST36.md) und [Studio-Anleitung](TEST36_STUDIO.md).

Der [Umsetzungsstand](TEST36.md) und die [Statusübersicht](STATUS.md) haben Vorrang bei der Auswertung. Test35 bleibt unverändert. Der erste Kandidat soll den Muse-Start reparieren und bei Nano die Wirkung der einzelnen Auto-MTP-Funktionen sichtbar machen. Änderungen an HIP-Kernels bleiben getrennt messbar. Die folgenden Aufgaben sind nach Abhängigkeit und erwartetem Erkenntnisgewinn geordnet.

| Priorität | Arbeit und Entscheidung | Stand |
| --- | --- | --- |
| P0 | Original-INT4 mit korrektem Tokenizer laden. Erst dann DFlash-2 nachweisen. | G0 FAIL in Test35, Korrektur NOT_RUN, G2 BLOCKED |
| P1 | Parallel dazu Nano messen. Bei effektiv höchstens drei Vorschlägen sichere Funktionen konsistent zulassen. | Unterschied im Code und in den Logs belegt, A/B NOT_RUN |
| P2 | Zielmodell bei 2–4 Zeilen und kalten Prefill getrennt profilieren. Jeweils nur den wichtigsten belegten Engpass ändern. | Host-Fenster vorhanden, GPU-Aufschlüsselung NOT_RUN |
| P3 | Nach korrektem G2 die fünf Muse-Zwischenwerte und die Verifikationsbreite optimieren. | BLOCKED bis G2 |

## P0 · Muse

### 1. Fehler reproduzieren und Vorzerlegung prüfen

- Den bisherigen F32-Graphentest behalten. Eine kleine öffentliche, synthetische BPE-Testdatei mit `model=gpt2`, `pre=inkling2`, vollständigen Tokens und konkurrierenden Merge-Regeln ergänzen. Zuerst den ursprünglichen Fehler unter Test35 reproduzieren. Ein unbekannter anderer Typ muss weiterhin scheitern.
- Im gestuften Patch nur den [geprüften inkling2-Zweig](https://github.com/ggml-org/llama.cpp/blob/f863e4313525bee97d44bd79749cb347f129d511/src/llama-vocab.cpp#L3017-L3021) nachbilden. Die GPT4O-Aufteilung nutzen, keinen BOS voreinstellen, Leerzeichen erhalten und vollständige Vokabulareinträge bevorzugen. Danach die expliziten GGUF-IDs und Schalter übernehmen. Bestehende GPT4O-, Tekken- und sonstige Tokenizer unverändert prüfen.
- Token-IDs mit und ohne Sondertoken, Decodierung und Chat-Template mit einer festgehaltenen funktionierenden Referenz vergleichen. Fälle mit führenden und mehrfachen Leerzeichen, Tab, CRLF, deutschen Umlauten, kombinierenden Zeichen, Emoji, Satzzeichen, Ziffernfolgen von einer bis vier Stellen, Byte-Fallback und vollständigen BPE-Treffern abdecken. Fehlende und explizite BOS-Metadaten getrennt prüfen. Kein doppeltes BOS, korrekte Rollenwechsel, EOT und EOS.
- Bei unterschiedlichen IDs zuerst die erste abweichende Vorzerlegung, Normalisierung und Merge-Reihenfolge lokalisieren. Gleicher dekodierter Text genügt nicht. Bei einer Abweichung keine Geschwindigkeitswertung.

### 2. G0 auf dem echten Modell freigeben

Unverändertes `Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` ohne Projektor oder Draft. Zuerst erfolgreiche Vokabular-, Tensor- und Kontextinitialisierung nachweisen. Einen kurzen Chat samt Folgefrage mit Stock vergleichen. Dann 2K und 8K frische Tokens mit identischer Vorlage testen. Sondertoken, Logits an festen Positionen, Greedy-Fortsetzung, Ende der Antwort und Präfixwiederverwendung prüfen. Insbesondere vor und nach 2.048 Tokens die lokalen und globalen Schichten, Masken und Positionen prüfen. Die letzte Zeilenauswahl separat aus- und einschalten.

**Abbruchregel.** Bei einem weiteren Ladefehler die erste neue Meldung und die letzte erfolgreiche Phase festhalten. Bei Paritätsfehlern auf die unveränderte Berechnung zurückgehen. Eine erfolgreiche Tokenisierung allein gibt G0 nicht frei.

### 3. G2 mit dem passenden Assistenten

Für den [Meta-Modellsatz](HIP_ENGINE_REVIEW.md) den Begleiter `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` abgleichen. Dateiname, tatsächliche Architektur, Version, Dimensionen, fünf Zielschichten, Vokabularzuordnung, Blockbreite und den vom Studio-Adapter übergebenen Modus prüfen. Die Bezeichnungen `draft-dflash` und `draft-dflash2` vor einer Zuordnung mit der gebauten CLI und dem jeweils erreichten Codepfad abgleichen.

**G2 zählt nur**, wenn derselbe Prozess `Q4R_MUSE35 ... admitted=1` und `block_rows>0` sowie die zugehörige Antwort `drafted>0` und `verifies>0` meldet. Zudem tatsächliche Angebote, Annahmen, Wiederherstellungen, Zeit und Fortsetzung erfassen. Bei ausdrücklich gewähltem, fehlendem oder falschem Assistenten einen sichtbaren Fehler testen. Ein erfolgreicher Rückfall auf G0 bleibt ein fehlgeschlagener G2-Test. Stock-Vulkan mit demselben Paar separat messen. Die berichteten rund 380 / 30 tok/s sind Orientierung.

## P1 · Nano

### 1. Die Ursachen einzeln messbar machen

Für jede Antwort einmal aggregieren. Die bestehenden Stichproben der ersten 32 Runden reichen für die Verteilung über die ganze Antwort nicht aus.

- Eingestellte, initialisierte und aktuell zulässige Tiefe, tatsächliche Breite, aktiver Regler, wirksame Batchgrößen, verfügbare Rollback-Tiefe und Grund jeder deaktivierten Funktion.
- Getrennt nach MTP-Kopf, Lookup, Zielmodell allein und Replay die Zahl der Runden, geprüfte und angenommene Vorschläge je Position, ausgegebene Tokens und Dauer der vollständigen Runde. Abbrüche und gekürzte letzte Runden kennzeichnen. Suchzeit, Kopien, Nachführung und Wiederherstellungen zusätzlich zählen.
- Für längere Antworten zeitlich vergleichbare Abschnitte ausgeben. Das zeigt, ob die hohe Endquote mit Lookup zusammenfällt. Keine Texte oder Tokenfolgen protokollieren. Zähler bei einer neuen Anfrage zurücksetzen. Die Summen mit den Abschlusszählern abgleichen.
- Den Auswerter mit anonymisierten Zählerbeispielen absichern. Ein G0-Abbruch vor der ersten Antwort, eine leere Draft-Ausführung, Teilfenster und kumulative Zähler dürfen keine fiktiven Messwerte erzeugen.

### 2. Kurzen Regler konsistent absichern

Der Befund betrifft die Kombination aus angefordertem Maximum 4, kurzem Regler und effektiver Grenze 3. Test35 behandelt sie für die Wahl der Tiefe anders als für die Optimierungen. Für Nano die Freigabe am Regler und am **nachweislich eingehaltenen** Limit ausrichten. Den Speicher für einen möglichen Rollback weiterhin nach der tatsächlichen Initialisierung dimensionieren.

1. Gemeinsame Prüfung für eine einzige aktive MTP-Methode mit oder ohne vorangestelltes NONE. Modell und Kopf müssen passen. Ein Slot, gültiger Draft-Kontext, GPU, erlaubtes Minimum, keine gemischten Verfahren. Benutzer-Overrides, Seed-, Sampler-, Medien- und Replay-Regeln erhalten.
2. Die jeweilige Obergrenze vor Zugriff auf Tabellen mit drei Positionen prüfen. Restbudget und tatsächlich ausgeführte Breite erneut prüfen. Echte Breiten 4/5, unklare Zustände oder Wechsel zum breiten Regler dürfen solche Tabellen nie verwenden. Bei einem Wechsel den Lernzustand trennen.
3. Historienkopie, Vorschlagsberechnung, zeitbasierte Bewertung und Lookup einzeln schaltbar prüfen. Lookup nur für erlaubte, bestätigte Historie, gültige Token und erlaubtes Sampling. Keine EOG-Übernahme. Kopierte Runden weiterhin aus der Statistik des MTP-Kopfs ausschließen. `fit=0` bleibt wirksam.
4. Sampler-Kopie nur bei belegter Rücksetzbarkeit einsparen. PART oder RS mit ausreichender Kapazität für die reale Vorschlagszahl und kein Replay. Für FULL, NO, unbekannte Zustände und Replay die Kopie behalten. Alle Ablehnungspositionen, Abbruch, erneute Anfrage, Kontextwechsel und Wiederaufnahme gegen eine saubere Fortsetzung prüfen.

Negative Tests umfassen echtes Maximum 4, erzwungenen breiten Regler, zu kleinen Rollback-Speicher, zwei aktive Verfahren, mehrere Slots, festen Seed bei stochastischer Ausgabe, explizit abgeschaltete Funktionen und einen nicht passenden Kopf. Jeweils die korrekte Sperre der betroffenen Funktion prüfen. Keine pauschale Erhöhung von Tabellenlimits.

### 3. Versuchsfolge mit möglichst wenigen Studio-Läufen

Referenz ist Nano MXFP4 MoE aus Test35 mit F16 für K/V, 2.048 / 2.048, einem Slot und unverändertem Sampling. Die Modellquantisierung bleibt unabhängig von der Wahl des KV-Caches. Den realen physischen Batch nach jedem Neuladen im Log prüfen. Entwicklerschalter und synthetische Tests gehören in die Testumgebung. Für Studio bleibt es bei der Auswahl der portablen Engine.

| Reihenfolge | Vergleich bei sonst gleichen Bedingungen | Entscheidung |
| --- | --- | --- |
| A | Ohne Draft, dann Auto Max. 3 mit Lookup wie Test35. Gleiches kaltes 8–10K-Präfix, gleiche Ausgabebegrenzung. | Reproduziert sich ein Vorteil auch bei wenig Wiederholung? |
| B | Auto 3 mit und ohne Lookup. Danach Auto 4 mit belegter effektiver Grenze 3 vor und nach der Korrektur. Alle bei physisch 2.048. | Beitrag der Wiederverwendung und verbleibende Effekte der zusätzlichen Reservierung trennen. |
| C | Feste Tiefen 1, 2, 3 und Auto 3, zuerst jeweils ohne Lookup. Beste Varianten mit Lookup wiederholen, soweit zulässig. | Den Schätzer gegen die beste tatsächlich gemessene Tiefe prüfen. |
| D | Nur den physischen Batch 2.048 / 512 variieren. Anschließend den historischen kalten 25.274-Token-Fall mit dem damaligen Q8_0-Zielcache getrennt reproduzieren. | Prefill, Batch und KV-Format als eigenständige Faktoren auswerten. |
| E | Gewinner auf kurzen Folgefragen, längerem Kontext und Abbruch/Wiederaufnahme prüfen. | Keine Verschlechterung der Fortsetzung oder der Zeit bis zum ersten sichtbaren Token übersehen. |

Zuerst zwei Aufgabenklassen mit wenig bzw. viel wiederverwendbarem Text vergleichen. Gleiche Vorlage, Modell- und Kopfversion, Cachezustand, belegte Kontexttiefe, Energieprofil und Ausgabelimit. Pro entscheidendem Vergleich ein Warmlauf und mindestens drei wechselnde Paare, Median und Streuung ausweisen. Stochastische Tests mit Standard-Seed für die tatsächliche Auto-Freigabe wiederholen. Deterministische Referenzen und Sampling-Prüfungen getrennt führen. Kalte und wiederverwendete Präfixe getrennt auswerten.

**Auswahlregel.** Zuerst korrekte Fortsetzung und nachgewiesene Ausführung, danach Zeit je tatsächlich ausgegebenem Token und gesamte Aufgabenzeit bei vergleichbarer Ausgabe. Bei einem Unterschied innerhalb der Streuung bleibt die einfachere bisherige Variante. Einen Vorteil echter Tiefe 4 nur werten, wenn die Ausführungszähler vier Vorschläge belegen.

### 4. Lernende Auswahl erst nach der Trennung erweitern

Das bestehende Verfahren lernt bereits aus Laufzeiten und bestätigter Ausbeute. Als nächsten Versuch pro Kontextbereich die Rate aus **Summe ausgegebener Tokens / Summe vollständiger Rundendauern** für jede zulässige Aktion bilden. Neue Messungen stärker gewichten, gelegentlich erneut prüfen und bei kleinen Unterschieden nicht umschalten. Tiefe 2 als frühen Kandidaten testen. Einen vorübergehenden Schritt ohne Draft nur mit korrekter Nachführung und gemessenen Wiedereinstiegskosten erproben. Bei rund 53 ms pro Runde muss der Schätzer gegenüber dem hier gemessenen N0 mehr als 1,53 zeitbewertete Tokens pro Runde erwarten. Die Schwelle mit echten Laufzeiten aktualisieren.

Für den Chat zuerst messen, wie viele passende Fortsetzungen der vorhandene Index verpasst. Einen größeren temporären Index erst bei messbaren Lücken testen. Nur bestätigte Tokenfolgen der aktuellen Sitzung verwenden, bei gekürzter oder verzweigter Historie invalidieren, bei Chat- oder Modellwechsel löschen. Keine Persistenz, keine Übernahme aus anderen Chats. Jede Fortsetzung bleibt durch das Zielmodell geprüft.

## P2 und P3 · Entscheidung über HIP-Arbeit

- **Nano-Ausgabe.** Die Zielaufrufe belegen in den gemessenen Fenstern rund 79–82 % der Zeit. Bei 2/3/4 Zielzeilen tatsächlichen MXFP4-Dispatch, aktive Arbeitsgruppen je Experte, GDP-Zustandsupdates, Residualzugriffe, Synchronisation und Graphwiederverwendung auf einer Gerätezeitachse erfassen. Bei 80 % Zeitanteil würde eine Verkürzung dieser Phase um 10 % rechnerisch rund 8,7 % mehr Durchsatz erlauben. Das ist eine Sensitivitätsrechnung.
- **Nano-Prefill.** Der N3-Prompt braucht 28,55 s und damit mehr als die gesamte Ausgabe von 25,53 s. Volle Blöcke ohne Ausgabe und letzten Teilblock getrennt betrachten. Bei 512 und 2.048 die drei GDP-Schritte, Expertengruppen und Sparse Attention messen. Die letzte Zeilenauswahl separat gegen den unveränderten Pfad prüfen. Erst danach zwischen den [Versuchen N1–N3 und N5–N7](TEST35_CANDIDATES.md) entscheiden.
- **Muse nach G2.** Kosten für Auslesen, Anordnung und Einspeisen der fünf Zwischenwerte gemeinsam messen. Zuerst den bestehenden gebündelten Zugriff gegen den alten Pfad prüfen. Bei relevantem Transferanteil die Zwischenwerte auf der GPU halten. Danach die zulässige Verifikationslänge unabhängig vom vollständigen DFlash-2-Block testen. Masken, Positionen, Cacheüberschreibung und Parität pro Schritt absichern. Siehe [M1–M6](TEST35_CANDIDATES.md).

Profiling mit Synchronisation getrennt von normalen Geschwindigkeitsläufen auswerten. Nur einen belegten Engpass je Vergleich ändern. Für spezialisierte Kernel reale Formen und Datentypen prüfen und den bisherigen Pfad erhalten. Kein zweites Backend und keine automatische Änderung von Quantisierung oder Sampling.

## Übergabe

Erst nach Quellprüfung, CPU-Regressionsfällen, Windows-HIP-Build und Prüfung des vollständigen Archivs ein neues Studio-ZIP mit exakten Prüfsummen dokumentieren. Test35 und die funktionierende Stock-Engine als Rückweg behalten. Für gemeinsame Änderungen bleiben die [bisherigen Abnahmetests](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) einschließlich Qwen4 Q8_0 bei 8K und 200K sowie Flash-Next mit und ohne Medien relevant. Keine eigene Q4-Optimierung. DeepSeek bleibt eingefroren.
