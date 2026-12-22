# Test62 · Nano bei 130k als Arbeitsmodell

22.12.2026 · [Feldbefunde](FIELD61B.md) · [Roadmap](ROADMAP.md) · [Referenzen](STRIX62.md) · [Vorbereitete Prüfungen](../verification/analysis62/README.md)

**Historische Vorstudie.** Der [Umsetzungsstand von Test62](BUILD62.md) und die [Prüfergebnisse](STATUS.md) aktualisieren den folgenden Plan.

**Umfang der Vorstudie.** Messdaten, Quellprüfung, zwei CPU-Prototypen, Versuchsaufbau und Auswirkungsanalyse. Kein neuer Laufzeitstandard und kein neues Paket. Basis ist [Test61 fc32449](https://github.com/Griggelor/Qwen4-Rulith/tree/fc32449e89b571897d2ba8a929ae02c1f3b5efa9) auf `test61-strix`. Das [Inventar](../research/test61/expected.json) fixiert den angewandten Engine-Stand. Pfade und Zeilenangaben unten beziehen sich auf das Ergebnis der Patchfolge im llama.cpp-Quellbaum. Die versionierten Test61-Dateien bleiben unverändert.

## 1. Was der Sprung tatsächlich erfordert

Als einheitlichen Punkt für „130k“ wählen wir **131.072 frische Positionen** in einem Slot, 262.144 Kapazität, vorab geladenes Modell, leerer KV-Zustand, kein Slot-Resume, keine übernommenen Checkpoints. Bei gleichbleibendem Zielmodell und Arbeitsprofil müssen beide Leistungsziele im **selben** vollständigen Lauf erreicht werden. Eine reine Textmessung, ein Verlauf mit Bildern und eine Sitzung mit Werkzeugen werden getrennt berichtet. Ein Präfix von 131.072 plus 2.048 neue Tokens ist ein Zusatztest.

| Kennzahl | Ausgangspunkt | Ziel | Zeitbudget |
| --- | --- | --- | --- |
| Kalter PP | In der ersten Serie 124.271 neue bei 2.048 vorhandenen Positionen in 188,972 s, 657,62 t/s | mindestens 2.000 t/s | 65,536 s bei 131.072 frisch, 62,136 s für die beobachteten 124.271 |
| TG nahe 130k | 33,57 t/s über drei Antworten mit Eingaben von 126.319 bis 143.411 Positionen | mindestens 50, Ausbauziel 70 t/s | höchstens 20,00 bzw. 14,29 ms je weiterem Token |
| Nutzwert | 54 Aufrufe in 21 Gruppen, Ausgabe am Server bestätigt | korrekte Antwort oder persistente Änderung mit Rücklesen | Dauer vom Auftrag bis zum nachgewiesenen Ergebnis einschließlich Rückfragen, Fehlern und Wiederholungen |

Die Annäherung beim PP erfordert den Faktor 3,04 bzw. eine Zeitverkürzung um 67,1 %. Bei einem als unabhängig angenommenen Zeitanteil von 50 % liefert selbst dessen vollständiger Wegfall höchstens Faktor 2. Wenn ein einziger Bereich 80 % der Ausgangszeit beansprucht, müsste er allein rund 6,2-mal schneller werden. Ein einzelner Kernelgewinn von wenigen Prozent erklärt diese Lücke nicht. Deshalb immer die Zeitanteile prüfen und die Ersparnis des gesamten Auftrags messen. Für eine unveränderte Arbeitsmenge gilt `neue Zeit / alte Zeit = 1 − Anteil + Anteil / Beschleunigung`.

### Der entscheidende Messpunkt im langen Prefill

Für den Auftrag mit 124.271 frischen Positionen gibt es 61 passende `MTP_PROC`-Zeilen. Sie umfassen genau die 60 vollständigen Batches und den Rest von 1.391 Zeilen. Der vorher abgebrochene Auftrag liegt außerhalb dieses Intervalls.

| Reihenfolge | Zeilen | `get_h` in s | `dft_decode` in s |
| --- | ---: | ---: | ---: |
| 1–15 | 30.720 | 27,375 | 0,073 |
| 16–30 | 30.720 | 39,242 | 0,069 |
| 31–45 | 30.720 | 49,426 | 0,148 |
| 46–60 | 30.720 | 66,494 | 0,098 |
| 61 | 1.391 | 0,000 | 0,004 |
| Gesamt aus ungerundeten Summen der Logwerte | 124.271 | **182,537** | **0,391** |

`common/speculative.cpp` 2125–2251 nimmt `get_h` um die Abfrage der Target-Zwischenzustände auf. `src/llama-context.cpp` 5079–5095 synchronisiert beim Abruf von `llama_get_embeddings_nextn` und `_lead`. Die Datenübertragung wird zuvor asynchron eingereiht (u. a. 2701–2730). `tools/server/server-context.cpp` 10100–10111 wartet bei `has_output` schon im Zielpfad. Dadurch kann sich dieselbe GPU-Arbeit an verschiedenen Stellen der CPU-Zeitmessung niederschlagen. Der Restblock mit 0,0 ms beim Abruf illustriert die Abgrenzung.

**Folgerung.** Weder 182,537 s Kopierkosten noch 0,391 s reine Drafterkosten sind belegt. Ein Entfernen der Synchronisation oder des MTP-KV-Aufbaus wäre fachlich falsch. Zuerst Zielgraph, verfügbare Hidden States, Übertragung und MTP-Nachführung auf einer gemeinsamen Zeitleiste trennen. Getrennt erfassen, ob eine vorherige GPU-Operation noch läuft. Keine Summierung überlappender Fenster.

## 2. Vorgeschlagene Änderungsfolge

### 62A · Messbarkeit und Kontrollgruppen

1. Im Server eingehende Route direkt am Handler klassifizieren. Für `/apply-template`, Generierung und sonstige Konvertierungen je Anfrage nur Kategorie, Rollenanzahl am Ende, Fehlergrund und anonymen laufenden Zähler erfassen. Den Ursprung beim Aufruf von `oaicompat_chat_params_parse` explizit mitgeben. Gemeinsamen globalen Zustand bei parallelen HTTP-Anfragen vermeiden. Keine Inhalte, Werkzeugargumente, IDs oder Schlüssel in die Logs schreiben.
2. An Start und tatsächlicher Entscheidung zwischen vorhandenem Tabellenwert, wirksamem Limit, gewählter Breite, eingesetzter Breite und Gründen für Rückfall unterscheiden. Die Herkunft darf nur ein überprüfbarer Setzpunkt bestätigen. Ein ähnlich aussehender Tabellenwert beweist keinen Standard. Bei unklarer Herkunft weiter sperren und den freien Regler im separaten, kontrollierten Prozess prüfen.
3. In der Diagnoseschicht die bisherigen `Q4R_NANO34`-, `MTP_PROC`-, `Q4R_SERVER_WINDOW`- und `Q4R_ROUND36`-Werte um tatsächliche Startpfade und GPU-Zeitstichproben ergänzen. Ereignisse je Stream mit späterer Auswertung in begrenztem Puffer. Bei Graph-Capture keine unzulässigen Events oder Synchronisationen. Bei unklarer Streamzuordnung Messung als unvollständig markieren und einen separaten synchronisierten Lauf nutzen. Keine Synchronisation im regulären Leistungslauf.
4. Getrennte Kontrollen bei 16k, 32k, 64k, 131.072 und optional 220k. Gleiche Gewichte, KV-Formate und Batch-Geometrie. Zuerst normales Test61 gegen denselben Zustand ohne MTP, jeweils mit eigenem frischen Slot. Ein echter Direktlauf muss Nullvorschläge **und** fehlenden Draft-Graphen zeigen. Die eingebaute Nachführung kann bei einem bloßen Breitenlimit weiterlaufen. Je einen Verlauf mit und ohne neuen Bildblock ausführen.

### 62B · Langer Prefill zuerst

**Erster Versuch mit vorhandenem Code.** `src/models/nemochonk.cpp::build_mqa` (529–750), `src/prefill54.h` und `src/prefill60.h`. Test61 unverändert gegen `Q4R_NANO_PREFILL60=1`. Die 25 vollen Graphproben im neuen und die 172 im vorherigen Nano-Log zeigen keinen als fusioniert erkannten Pfad. Der Modellpfad berechnet zuerst Indexer-Scores und Top-k-IDs, dann die Attention über eine Maske oder die ausgewählten KV-Zeilen. Für die kurze Prüfung mit vier Zeilen existiert bereits kompakte Attention.

- F16-KV, ein KV-Kopf mit Dimension 256, korrekte Ausrichtung, tatsächliche GPU-Unterstützung, kausale Sichtbarkeit einschließlich Löchern, Flash-Attention, Profil und alle expliziten Vetos kontrollieren. `Q4R_NANO60_TRACE=1` nur zur Diagnose. Getrennte Zähler für Kandidat, Graph, tatsächlichen Aufruf und Rückfall. `ggml/src/ggml-cuda/fattn.cu` 841–858 führt beim direkten Pfad den Gather-Kernel aus. Der optionale Referenzvergleich benötigt zusätzlichen Speicher.
- Die Auswahl von 2.048 aus 131.072 Zellen entspricht rechnerisch 1,56 % der Zellen. Diese Relation beschreibt die Größe der Auswahl. Indexer und Top-k sehen weiterhin die volle relevante Zeile. Auch eine dichte Maske kann bereits Arbeit sparen. Aus der Relation folgt kein 64-facher Durchsatz.
- **Konkretes Risiko aus dem CPU-Test.** Bei 2.048 Zeilen, K=2.048, 16 Query-Köpfen und 131.072 Zellen liefert der bisherige Streifenplan vier Abschnitte à 512. Der experimentelle 64-MiB-Plan liefert Gruppen bis 1.536, Streifenbreite 48 und **43 Abschnitte**. Das sind je MQA-Schicht gut zehnmal so viele Schleifendurchläufe. Gemessen wurde die Planung, keine HIP-Laufzeit. Daher die Anzahl von Graphknoten und Kernelstarts neben den gelesenen Bytes abgleichen. Der Maximalwert von 64 MiB betrifft die berechneten temporären Bereiche je Streifen. Gewichte, dauerhafter KV und Backend-Arbeitsbereich kommen hinzu.
- Wenn der Gather-Kernel gewinnt, der Gesamtgraph aber durch viele kleine Indexer-Aufträge verliert, **den Zuschnitt von Indexer und Attention trennen**. Einen größeren Score-Abschnitt einmal berechnen, seine Top-k-IDs als Views in kleineren Gather-Abschnitten verwenden. Speicherbedarf über die gesamte Lebensdauer überlappender Bereiche vorab abschätzen. Keine Wiederverwendung von Scores zwischen verschiedenen Queries. Bei unzulässiger Form, Layout, Budget oder Backend-Freigabe zurück zum bisherigen Graphen.
- Für den ganzen Auftrag den Beitrag getrennter Blöcke bestimmen. Bei 131.072 Zellen, 2.048 Zeilen und acht MQA-Schichten entstehen rechnerisch 8 GiB FP32-Scorewerte pro vollem Batch über alle Schichten, sofern jede Zelle ausgewertet wird. Das ist ein logisches Datenvolumen, keine gleichzeitige Reservierung oder gemessene DRAM-Last.

**Zweiter Versuch nach Zeitprofil.** Falls Score-Schreiben und Selektion dominieren, in `ggml/src/ggml-cuda/lightning-indexer.cu` und `top-k.cu` einen gesonderten exakten Auswahlpfad prüfen. [Gufo #2240](https://github.com/gufo-org/gufo/pull/2240) liefert die Verfahrensidee. Ein künstlicher [CPU-Test](../verification/analysis62/host_plan.cpp) prüft bereits eine Variante.

1. Mindestens K verschiedene sichtbare, endliche Elemente einer Zeile mit identischer Score-Arithmetik bewerten. Der K-größte Stichprobenwert ist eine untere Schranke für den K-größten Wert der Gesamtzeile.
2. Alle relevanten Zellen berücksichtigen. Werte **streng unterhalb** der Schranke können entfallen. Gleichstände behalten. Keine Schätzung eines Ergebnisses nur aus Stichproben. Bei zu wenigen Elementen, nicht endlichen sichtbaren Werten, abweichender Maskensemantik oder einem vollen Kandidatenpuffer ohne ausreichenden Platz den originalen Pfad vollständig ausführen.
3. Vor jeder Freigabe mit der konkreten HIP-Reihenfolge bei Gleichständen und den realen Scorewerten abgleichen. Der lokale Test nutzt einen eigenen definierten Tie-Break. Abweichende Rundung zwischen Stichprobe und Gesamtscan kann die Schranke unzulässig machen. Dann verwerfen oder eine nachgewiesen konservative Grenze verwenden. Graph-Capture und Pufferlebensdauer explizit prüfen.
4. Bei Standard-Blockgröße 1.024 liegt in `top-k.cu` 1295–1305 und 1379–1408 eine Grenze für die zeilenweise HIP-Auswahl bei 131.072 Spalten. Vor, auf und hinter dieser Grenze gegen tatsächlich gepaddete `cells` testen. Bei 131.328 Zellen ergeben sich im bisherigen Streifenplan bereits sechs statt vier Abschnitte. Einen Sprung der Latenz nicht pauschal dem Top-k-Kernel zuschreiben.

**Dritter Versuch gegen die Grundkosten.** Schon die erste 16,6k-Eingabe erreicht nur rund 1.210 t/s. Falls der frühe Teil einer langen Eingabe trotz günstiger Indexer-Geometrie zu langsam bleibt, die 512 Experten mit zehn aktiven Routen, MXFP4-Matrixprodukte und die übrigen Netzschichten profilieren. Unter `ggml/src/ggml-cuda/mmq.cu` 785–833 den vorhandenen Paarpfad gegen denselben Pfad mit zusätzlicher W1-Aufteilung testen (`Q4R_NANO_PAIR54=1`, danach zusätzlich `Q4R_NANO_W1_60=1`). Nur bei bestätigtem Dispatch werten. Referenzgewichte und Routenzuordnung unverändert halten. Für HC zunächst `Q4R_HC_TRACE`, Form und Logits abgleichen. Die Ein-Token-Überlappung im MoE-Pfad ist keine Optimierung für volle Prefill-Batches.

### 62C · Decode vom Zeitbudget her entwickeln

| Messung | Ausgaben je Prüfung | Effektive Zeit je Runde | Bei gleicher Ausbeute für 50 t/s | Für 70 t/s | Obergrenze bei heutiger Dauer und drei garantierten Treffern |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agent, 7.247 Prüfungen | 2,470 | 65,132 ms | 49,394 ms | 35,282 ms | 61,41 t/s |
| Nahe 130k, 2.775 Prüfungen | 2,298 | 68,462 ms | 45,968 ms | 32,834 ms | 58,43 t/s |
| 220k, 2.901 Prüfungen | 2,358 | 71,480 ms | 47,170 ms | 33,693 ms | 55,96 t/s |

`Ausbeute = (gen − Zahl der Antworten) / Prüfungen`. Die effektive Zeit teilt die gesamte Decode-Dauer durch die Prüfungen und enthält laufende Nebenkosten. Die Obergrenze ist bedingt durch vier Ausgaben je Runde und unveränderte Kosten. Für 50 t/s nahe 130k müssen bei gleicher Ausbeute rund 22,5 ms je Runde entfallen, für 70 rund 35,6 ms. Selbst eine perfekte Annahme der bisherigen drei Vorschläge genügt bei unveränderter Dauer für 70 nicht.

**Erste konkrete Entscheidung.** Breite 1 / 2 / 3 mit identischen Aufgaben, tatsächlich bestätigter Wahl und deaktivierten Kopien getrennt prüfen. Wenn die ersten Positionen dieselbe Trefferhäufigkeit behielten, müsste Breite 2 nahe 130k unter 62,10 ms, Breite 1 unter 50,12 ms kommen, um die bisherige Breite 3 zu schlagen. Im neuen Agentenlauf liegen diese Grenzen bei 57,59 bzw. 45,23 ms. Das sind Entscheidungshilfen. Andere Breiten verändern Folgepfad, Akzeptanz und Kosten. Anschließend wieder automatische Wahl und Kopien getrennt zuschalten.

- `tools/server/server-context.cpp` 2756–2773, 2983–2992, 5434–5450, 5509–5511, 8248–8272 und 8403–8449. Eine einzige Freigabe für beide Reglerpfade vorbereiten. Bestehende Tabellen standardmäßig respektieren. Nur ohne Vorgaben oder bei nachweislich vom eigenen Launcher gesetzten Standardgrenzen regeln. Das wirksame Minimum aus drei, angefordertem und initialisiertem Limit, aktueller Bedienvorgabe, Tabellenwert und verbleibendem Platz verwenden. Bei Null keine Vorschläge. Eine Änderung zur Laufzeit beendet den Versuch. Keine Uhrzeitsteuerung für explizit gesetzte Sampling-Seeds. `Q4R_NANO60_WIDTH` kann bei gesperrtem Regler keinen gültigen Versuch erzwingen.
- `tools/server/nano60.h` und `realtime45.h`. Den vorhandenen Kostenvergleich pro ausgegebenem Token verwenden. Proben nur für vollständig gemessene, tatsächlich angeforderte Modellrunden. Kopien, Fehlversuche, Replay und auffällige Wiederholungen nicht als Trainingsgewinn werten. Bei Medien dürfen Kopien die Grenze zwischen Text und Bild nicht überschreiten. Die Freigabe der Breitenwahl darf diese Schutzregel nicht lockern.
- `common/speculative.cpp` 2089–2258, 2355–2504 und `accept` ab 2588. MTP bildet den KV-Zustand aus verschobenen Zielzuständen nach. Eigene Draft-Zustände sind kein sicherer Ersatz. Erst Kette aus Hidden-Row-Abruf, Vorschlag, Host-Sampling, Verifikation, Nachführung und Rollback messen. Beim letzten Vorschlag wird der Hidden-Row-Abruf bereits teilweise vermieden. Als ersten lokalen Eingriff Transfers und redundantes Warten innerhalb derselben gültigen Batch untersuchen. Device-Puffer nur bei gesicherter Streamabhängigkeit und Lebensdauer. Rollback, Teilannahme und Wiederaufsetzen müssen dieselben gültigen Positionen herstellen.
- `common/sampling.cpp` 1685–1759 und `server-context.cpp` 10479 ff. Bei messbaren Kosten temporäre Speicher wiederverwenden. Ein Wegfall des Sampler-Clones ist nur im vorhandenen sicheren PART-/RS-Fall mit ausreichendem Rollback zulässig. Keine Änderung der Zufallszahlenfolge, Grammatik, Präsenzstrafe oder der probabilistischen Annahme. Während Replay bleibt der Clone erhalten.
- **Ausbaupfad.** Wenn ein optimierter linearer Pfad die Zeitgrenze verfehlt, erst dann kontrolliert höhere Ausbeute erproben. Einen getrennten Prüfgraphen für alternative Vorschläge mit korrekten Elternzuständen untersuchen. [Gufo #2248](https://github.com/gufo-org/gufo/pull/2248) betrifft greedy. Für Sampling 0,6 ist ein exakter Verteilungsnachweis nötig. Keine eigenmächtige Erhöhung von `n_max` oder Austausch des MTP-Kopfes. Bei fehlender Gleichwertigkeit den linearen Pfad behalten.

### 62D · Agentenqualität parallel absichern

Der Test61-Server soll ungültige Nachrichtenfolgen weiterhin erkennen. Der [Feldbefund zu Studio #24800](FIELD61B.md) ändert die Priorität. Zuerst eine Budgetanfrage von einer fehlgeschlagenen Generierung unterscheiden. Auf einem bestätigten Studio-Stand mit dem Fix 1–5 Aufrufe prüfen, dabei frühe und letzte Ergebnislänge sowie Kürzungen anonym zählen. Keine echten Home-Assistant-Schreiboperationen.

Für den [isolierten Helfertest](../verification/test62/README.md) aus demselben Ausgangszustand mit und ohne MTP, mit und ohne zulässige Kopien, Reihenfolgevarianten und identischem Schema prüfen. Zwei mehrzeilige Formeln mit sechs bzw. fünf Ersetzungen, sonst unveränderte Berechnung und Nachbarfelder. Teiländerung und vollständige Konfiguration, fehlende oder veraltete Bestätigung, UTF-8-Stückelung, doppelte Nachricht, offene und abgebrochene Flows, Neustart und Rücklesen abdecken. Ein verlorener Rückkanal darf keine doppelte Änderung bewirken. Text und Thinking dürfen keine Ersatzaktion auslösen. Neben TG zählen erste erfolgreiche Ausführung, Anzahl Wiederholungen, vollständiger Werkzeugverlauf, bestätigter Zustand und Dauer bis dahin.

### 62E · Flash begrenzen, Muse bewahren

Die neun Bildabschnitte kosten unter Test61 rund 11,84 s mehr, der übrige Prefill rund 6,07 s weniger als beim Original. Für Flash nur `process_mtmd_chunk` und seinen Callback (2200–2249) mit gemeinsamer Zeitmessung aufschlüsseln. Im selben Build n-Gramm bzw. Direktpfad, Einzel-MTP und MTP mit geparktem Paar trennen. Nur einen belegten redundanten Vorgang entfernen. Prefix, Bildpositionen, Übernahme neuer Bilder, VRAM-Grenzen, automatischer Medienwechsel und Rückkehr zum Textbetrieb sind Pflichtkontrollen. Keine eigene neue Flash-Engine. Für Muse nur Start-, Lade- und Ausgaberegression, keine neue Optimierung.

## 3. Auswirkungen und Rückfall

| Änderung | Reichweite und Hauptrisiko | Abnahme vor Übernahme | Rückfall |
| --- | --- | --- | --- |
| HTTP-Kategorie und Zeitmessung | Alle Serverrouten, mögliche Logflut, Datenabfluss oder Verzerrung | Parallele Requests, rein numerische Zähler, keine Argumente, Messung im Zeitlauf aus | Instrumentierung ausschalten |
| Slot-Freigabe für Nano | Unterschiedliche Wahl im normalen und Echtzeitpfad, Überschreiben einer Nutzergrenze | Tabellen, Null, unbekannte Herkunft, Live-Änderung, Seed, Restplatz, Replay und Medien testen | Unveränderte Test61-Zulassung |
| Direkter Gather | Nur geeignete Nano-MQA-Batches, VRAM-Spitzen, Maskenfehler, viele Starts | Effektiver Dispatch, gleiche sichtbare Zellen, Hüllkurve des Speichers, Logit- und Aufgabenvergleich | Bisheriger Maskenpfad |
| Gefiltertes Top-k | Geteilte HIP-Kernel könnten andere Modelle treffen, insbesondere Flash | Auf Nano und geprüfte Formen begrenzen, exakte IDs inkl. Gleichständen, kein Überlauf, andere Familien unverändert | Vollständige Selektion derselben Zeile |
| W1 und MXFP4 | Fehler an Experten- und Kachelgrenzen | Routen und Ausgaben bei leerem, kurzem und vollem Expertentile gegen Referenz | Paarpfad ohne Aufteilung bzw. Basispfad |
| MTP und Sampler | Falscher KV-Zustand nach Ablehnung, andere Verteilung, verlorene Tools | Annahmelängen 0–3, Stop, Seed, Grammar, Checkpoint, Bilder und Budgetende. Keine falsche oder doppelte Änderung | Bestehende Nachführung mit Clone |
| Gemeinsamer Bild-Callback | Flash, Nano, alle Nutzer des Bildhelfers | Identische Medienpositionen und korrekter Text nach Bild, keine zusätzliche Bildberechnung beim Cachetreffer | Ursprünglicher Callback |

## 4. Reihenfolge der Freigabe

1. Test61 unverändert sichern. Kandidaten als neue, einzeln abschaltbare Test62-Änderungen auf dem geprüften Quellstand vorbereiten. Eine Rücknahme muss die bisherigen Entscheidungen tatsächlich wiederherstellen. Keine neuen Vorgaben für andere Modellfamilien.
2. Im kleinen Kontrolllauf mit adversen Masken und realen Tokenformen prüfen. Dann getrennt auf gfx1151 die Dispatch-Wege, Zeitanteile und Qualität belegen. Erst danach die wirksamen Kandidaten kombinieren. CPU-Befunde allein berechtigen zu keiner HIP-Freigabe.
3. [Messprotokoll](BENCHMARK_PROTOCOL.md) mit mindestens drei wechselnden Paaren pro verbleibender Variante. Kandidaten mit weniger als etwa 5 % Vorteil im betroffenen Auftrag oder innerhalb der Streuung nachrangig behandeln. Das ist die Auswahlgrenze für Experimente. Die oben genannten absoluten Ziele bleiben separat sichtbar. Unklare Effekte mit weiteren Paaren prüfen.
4. Ergebnis je Test als erreicht, verfehlt, nicht ausgeführt oder blockiert ausweisen. Separate Felder für Kaltstart, Folgeauftrag, TG, VRAM, Stabilität und korrekte Agentenwirkung. Durchsatz bei Schleifen, verkürztem Kontext oder geänderten Qualitätsparametern ist kein Erfolg. Nur das vollständig geprüfte Windows-x64-HIP-Paket mit Geschwisterordner `.kpack` kommt als nächste Studio-Version infrage.
