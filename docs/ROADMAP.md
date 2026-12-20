# Entwicklungsroadmap · Test45

[Stand und Anleitung](TEST45.md) · [Prüfprotokoll](BENCHMARK_PROTOCOL.md) · [Chronik](STATUS.md)

## Erste Priorität · Bestehende Erweiterungen erhalten

**Vor der nächsten Erweiterung der Automatik prüfen wir, was Test45 im Betrieb tatsächlich nutzt.** Die [Bestandsaufnahme mit Abnahmetests](REGRESSION45.md) unterscheidet einen bestätigten Schalterfehler, umgangene Verfahren und neue Einsatzfälle. Alle folgenden Aufgaben sind offen.

- [ ] **Wörterbuch korrigieren.** `Q4R_COPY43=0` muss bei geeigneten Anfragen wieder die gekoppelte Kopiertiefe wählen. Die aktive Test45-Steuerung schaltet damit derzeit die Suche ab. Die sechs dokumentierten Schalterfälle automatisiert prüfen.
- [ ] **Regler vergleichbar halten.** Die Modellpausen bei Muse und Nano, die MTP-Anpassung bei Flash und Nano, die Muse-Tiefenwahl sowie die Übernahme von Zeitwerten bei Nano-Fortsetzungen wieder einzeln prüfbar machen. Jede Runde genau einem Regler zuordnen und explizite Einstellungen erhalten.
- [ ] **Kopiertiefe belegen.** Bei Modellgrenze drei die bisherigen exakten Kopien bis sieben bei Flash-MTP mit Sampling und Muse-DFlash2 sowie bis fünf bei Nano-MTP mit Sampling nachweisen, sofern genügend Platz und Rücknahmezustand vorhanden sind. Greedy-MTP, Flash-DFlash2 und Dualbetrieb separat auf längere Kopien prüfen.
- [ ] **Diagnose erhalten.** Lexikon, Phrasen, zweites Suffix, die vier TLAR-Vergleiche und die Statistik pro Quelle mit und ohne Echtzeitsteuerung prüfen. Für jeden umgangenen Pfad den Grund und für jeden gewählten Pfad die tatsächliche Ausführung zeigen.

**Vor dem nächsten Standardwechsel** die bewährte Steuerung, das unveränderte Test45-Paket und den Kandidaten mit denselben Eingaben vergleichen. Funktionsgleichheit, Kosten und Speicher getrennt nach Modell dokumentieren. Solange ein Vorteil ungeklärt ist, bleibt der bisherige Pfad als Vergleich erhalten. Die nachfolgenden Geräteversuche und Forschungsaufgaben bleiben auf der Roadmap.

## 1 · Vom externen Befund zur eigenen Messung

| Referenz | Umsetzung und Entscheidung |
| --- | --- |
| [NAPKIN](https://github.com/mavizao/napkin), Apache 2.0 | Eigenständige Auswahl anhand der Rundenkosten, Zählervorschläge, erneute Proben sowie ein Flash-Experiment mit zwei residenten Köpfen. Kein externer Quellcode, keine Übernahme fremder Leistungszahlen. |
| [llama.cpp #35200](https://github.com/ggml-org/llama.cpp/pull/35200) | Die extern berichteten 31 von 31 angenommenen Einzelvorschlägen blieben selten. Deshalb folgt das Skipgramm nach den bewährten Quellen und bietet genau ein Token an. Rundenanteil und Suchzeit mitmessen. Suffix-Konsens dient als zusätzliche Kontrolle. Verzweigte Verifikation ist vorerst zurückgestellt. |
| [llama.cpp #35260](https://github.com/ggml-org/llama.cpp/issues/35260) | Bei Muse kann das Wiederholen weit entfernter Textstellen die erzielte DFlash-Akzeptanz beeinflussen. Wir schalten den Kopf bei langen Eingaben nicht pauschal ab. Exakte Kopien erhalten Entfernungsgruppen. Unabhängige Coding-Aufgaben und ausdrücklich verlangte Kopien bei gleicher Kontextlänge vergleichen. |
| [Inco Flash Next](https://huggingface.co/incoai/Qwen3.8-Flash-Next-DFlash2-GGUF) und [Konvertierung](https://huggingface.co/skeggsguy/Qwen3.8-Flash-Next-DFlash2-GGUF) | Eigene Zulassung anhand der tatsächlichen GGUFs, Schichteingänge mit Mittelwert der vier Streams, vollständiger nichtkausaler Block, separater Rücknahmezustand. Die Prüfung des realen Zielmodells ist noch offen. |

## 2 · Abnahme nach Modell

Die folgenden Messungen werden je mit demselben Template, Gewichtssatz, Kontext, KV-Format und Ausgabelimit ausgeführt. Greedy-Gleichheit einschließlich Ablehnungen und Fortsetzungen kommt zuerst. Bei Sampling die Verteilung und die Verifikation getrennt prüfen. Für Zeitmessungen mindestens drei Durchgänge in wechselnder Reihenfolge verwenden. Präfixwiederverwendung und Kaltstart getrennt betrachten.

1. **Flash Next** mit Einzel-MTP, DFlash2 und dem Dualversuch gegen direkte Zielausgabe vergleichen. Bei Kopierfehlern den ersten abweichenden Token, Wiederherstellung und QSA-/PLE-Zustand prüfen. Bildhistorien bleiben auf dem etablierten Pfad. Zusätzlichen Arbeitssatz des zweiten Kopfes und die Kosten der SWA-Sicherung messen.
2. **Muse** mit identischen Ausgabelängen erst frei schreiben, dann Text aus 512, 2.048, 2.049, 8.192 und 32.768 Tokens Entfernung wiederholen lassen. Durchgänge mit ausgeschalteter Suche, exakten Treffern, vollständigem Wörterbuch und Beobachtungslauf vergleichen. Den Prefill-Puffer unabhängig zuschalten.
3. **Nano** zuerst ohne MTP den Fall mit 7.359 Tokens auf der Radeon bei 2.048, 4.096 und anschließend 8.192 prüfen. Erst bei stabiler Basis MTP, Teilannahmen und Präfixwiederverwendung vergleichen. F16 und Q8_0 getrennt behandeln. Die experimentellen Test44-HIP-Varianten bleiben einzeln schaltbar.

## 3 · Weiterführende Experimente

Die vorhandenen [Test44-Optionen für Muse und Nano](TEST44.md) sind Teil des Test45-Baus. Ihre Auswahl auf gfx1151 ist separat nachzuweisen. Das NPU/GPU-Prefill von NAPKIN, persistente Radix-Checkpoints in 2.048er-Abständen und verzweigte Zielprüfung bleiben Forschungsaufgaben. Vor einer Umsetzung werden Geräteverfügbarkeit, Transferzeiten, exakte Wiederherstellung und Arbeitssatz gegen die vorhandenen Checkpoints geprüft. Sie sind keine Funktionen des Test45-Pakets.

## Ausgangsplan Test44 · historisch

Die [native Windows-Integration](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) und [CPU-Prüfung](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455805) sind abgeschlossen. Folgende Ziele und Messwerte dienen dem Vergleich mit älteren Ständen.

## Ziele und Ausgangswerte

Drafter und Wörterbuch sind der Kern unserer eigenen Arbeit. Für die Engine-Integration hat Muse Vorrang, Nano läuft parallel. Flash Next dient als Langzeitvergleich für den gemeinsamen Code und als erster Anwendungsfall für die Beiträge an Rulith. Andere Modellfamilien bleiben außerhalb dieser Runde.

| Bereich | Was wir bereits wissen | Woran wir die nächste Runde beurteilen |
| --- | --- | --- |
| Muse Glimmer 1.5 INT4, DFlash-2 | Test42 A12 mit 8.806 frischen Tokens bei 401,29 Token/s. Fünf Antworten im Mittel bei 23,68 Token/s im Decode. | Kurzes Prefill zunächst in Richtung 550–600 Token/s. Den Originalprompt separat gegen A12 messen. Bei freier Ausgabe die Zeit je bestätigtem Token senken. |
| Nano MXFP4, internes MTP | Test42 A15 mit 7.359 Tokens bei 313,89 Token/s. Drei frühere Abbrüche mit Batch 8.192. | Kurzes Prefill über 1.000 Token/s anstreben. Stabilität bei expliziten großen Batches und die Skalierung bis 200K belegen. |
| Flash Next, Q8_0-KV | 129 Antworten bis 152.666 Tokens Endkontext. 41,91 Token/s über den Lauf. Alle exakten Kopien blieben bei höchstens drei Tokens. | Bei gleicher Modellgrenze die Gesamtdauer mit und ohne Wörterbuch sowie mit erweiterten Kopien messen. Text, Bilder und Wiederaufnahme trennen. |

Die Ziele für kurze Eingaben beziehen sich auf 2.048 Tokens. Die Zahlen von Rulith stammen aus anderen Versuchen. Unser weiterführendes Ziel von 1.000–2.000 Token/s für das Prefill bleibt für Muse ein Forschungsziel. Die [Aufwandsrechnung](TEST44_ANALYSE.md) begründet, weshalb dafür voraussichtlich weniger Rechenarbeit pro Token nötig ist. Die [historischen Gerätedaten](TEST42_RESULTS.md) sind Referenzen für die Versuchsauswahl.

## 1 · Vergleichsbasis herstellen

1. Den [Distributionsstand 6e7df911](https://github.com/rulith-dev/rulith-inference/blob/6e7df9112413385732abebf101c7328094e6166d/bootstrap/UPSTREAM.json) mit dem [Engine-Stand e71cd5c6](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944) und dem Windows-ROCm-Pin `10.2.0a20260925` separat festschreiben. Die [bisherige Sperrdatei](../source-lock.json), älteren Bauanleitungen und Pakete erhalten.
2. Unverändertes 0.10.0, Test43 und den späteren kombinierten Kandidaten mit denselben Gewichten und Einstellungen vergleichen. Bei 29 überlappenden Dateien gab es 13 Textkonflikte mit 33 Konfliktstellen und zwei eigenständige Fassungen von `nemochonk.cpp`. Die [Dateiliste](../verification/analysis44/overlap.json) leitet die manuelle Zusammenführung. Auch die 15 textuell konfliktfreien Dateien funktional prüfen.
3. Pro Start Engine-Revision, eigene Build-ID, wirksame Schalter, Modell- und KV-Typ, angeforderte und tatsächliche Batchgrößen ausgeben. Ein gemeinsamer Upstream-Hash reicht zur Paketzuordnung nicht aus. Direkte Gewichtsladung, Studio-Schnittstelle, explizite Einstellungen und Flash-Mediengrenzen erhalten.

**Für den Abschluss dieser Etappe** brauchen wir einen reproduzierbaren Referenzbau, geprüfte Quelldateien und je Modell einen kurzen Referenzlauf. Für jede übernommene Optimierung müssen Messpunkte für den tatsächlich verwendeten Pfad und die Rückfallvariante vorhanden sein.

## 2 · Drafter und Wörterbuch erhalten und messen

Die Modellgrenze steuert den Rechenaufwand des Drafters. Exakte Kopien haben eine eigene Grenze, sofern Ausgabeplätze, Restkontext und Rollback-Fenster ausreichen. Null bleibt eine Sperre. Das Zielmodell prüft jedes vorgeschlagene Token. Der [Test43-Vertrag](TEST43_COPY.md) gilt auch nach dem Wechsel der Engine.

| Versuch | Vergleich bei unverändertem Rest | Entscheidung |
| --- | --- | --- |
| Drafter | Ohne Drafter, feste Tiefen 1, 2 und 3, dann Auto bis 3. Muse mit 4 gesondert untersuchen. Modellpausen gegen vollständige Abschaltung messen. | Zeit je ausgegebenem Token, angenommene Positionen, Rundenkosten, fortgeführter Zustand und Qualität. Wörterbuchtreffer dürfen die Modellstatistik nicht verzerren. |
| Exakte Kopien | Bei Modellgrenze 3 zuerst ohne Wörterbuch, dann nur exakte Treffer bis 3, danach Lexikon und Phrasen einzeln ergänzen. | Latenz der ganzen Antwort und Suchkosten bei freier Sprache, Code, Werkzeugaufrufen und Wiederholungen getrennt ausweisen. |
| Längere Kopien | Bei gleichem Modell und gleicher Drafter-Tiefe gekoppelte Kopien gegen bis zu 7 bei Flash und Muse beziehungsweise 5 bei Nano. | Reservierung und tatsächlich geprüfte Positionen ab 4 protokollieren. Teiltreffer, Abbruch, Übernahme des zusätzlichen Ziel-Tokens, Bildgrenzen und Wiederaufnahme prüfen. |
| Langlauf | Flash mit Text, Bildern und bearbeiteten Präfixen. Checkpoint-Auswahl und erneut ausgewertete Tokens bei gleichem Speicherbudget vergleichen. | Prefill, Bildzeiten, belegter Speicher, gespeicherte Bytes und Wartezeiten getrennt zählen. Den bestehenden QSA-Pfad als Kontrolle bewahren. |

Der [Flash-Lauf](TEST44_FLASH.md) belegt die Nutzung des Wörterbuchs bis Tiefe 3. Für längere Kopien fehlen Gerätedaten. Die vier [TLAR-Varianten](TEST40_TLAR.md) bleiben bis zu einem belastbaren Vergleich im Beobachtungsmodus.

## 3 · Prefill und RAM parallel verbessern

### Muse zuerst

- Den breiten BLAS-Pfad von 0.10.0 gegen MMQ und die lokale Attention separat prüfen. Bei geeigneten Q4_K-Matrizen die FP16-Erweiterung nur vorübergehend halten. Die bestehende Modellquantisierung beibehalten.
- Explizite logische und physische Batchgrößen erhalten. Bei 4.096 oder 8.192 Tokens nur geeignete Matrixprodukte entlang der Tokenachse in Stücke bis 2.048 teilen. Reststücke, letzte Schicht, kleine Verifikationsbreiten und Konflikte mit vorhandenen Kernelvarianten einzeln prüfen.
- Zuerst die globale kausale Maske für eine Textsequenz durch Positionsdaten ersetzen. Die lokale Maske als Kontrolle erhalten. Im A12-Szenario erklären beide dichten Masken rechnerisch 4.192 von 4.784,42 MiB Host-Rechenpuffer. Eine echte Ersparnis erfordert auch eine angepasste Graphreservierung. Speicher für DFlash, Checkpoints, Arbeitssatz und Dateizugriffe getrennt messen. Die Ursache der SSD-Aktivität ist offen.

### Nano parallel

1. Den Absturz unabhängig von Sparse Attention untersuchen. Mit 7.359 Tokens ohne MTP bei 2.048, 4.096 und 8.192 die letzte erfolgreiche GPU-Operation und die fehlerhafte Form bestimmen. Den alten Residualpfad gezielt mit den neuen HC-Kerneln vergleichen. Diagnose mit Synchronisation getrennt messen. Die Test43-Begrenzung ist eine Zwischenlösung.
2. Nach stabiler Referenz die MXFP4-Experten, QKV-Projektionen, Faltung und DeltaProduct-Schritte getrennt testen. Danach MTP, Rücknahme und Fortsetzung wieder einschalten. Eine neue Implementierung darf explizite Batches nicht stillschweigend verkleinern.
3. Für längere Kontexte die [Nano-Versuchsreihe](TEST44_SPARSE.md) durchführen. Die Änderung aus #35176 braucht im Rulith-Zweig einen passenden HIP-Pfad. Den vorhandenen direkten Gather für kurze Prüfungen bewahren. F16 zuerst prüfen, Q8_0 separat qualifizieren.
4. Eine kompakte Maske für Nano muss bereits bei der Indexauswahl korrekt sein. Den Indexer, Top-k, sichtbare Positionen und Attention gemeinsam prüfen. Die dichte Rückfallvariante bleibt für ungeprüfte Fälle verfügbar.

## 4 · Entscheidung über Testpaket und PRs

| Prüfung | Mindestnachweis für die jeweilige Aussage |
| --- | --- |
| Funktion | Greedy-Vergleich ohne Draft, dann mit Draft. Bei numerisch veränderten Kerneln Logits, erste Abweichung und Qualitätswirkung dokumentieren. Sampling separat auf korrekte Verifikation, Ablehnung und Rücknahme testen. |
| Messung | Gleiche Modell- und Kopf-Hashes, Template, Sampling, Ausgabelimit, Slot, KV-Typen und Geräteprofil. Erst Kaltstart, dann warme Läufe und Präfixwiederverwendung. Mindestens drei Wiederholungen in wechselnder Reihenfolge, Median und Streuung. |
| Kontext | Ein Slot bei 262.144 konfigurierten Plätzen. 2.048 frische Tokens, Originalprompts, dann ungefähr 8K, 32K, 100K und 200K tatsächlich belegt. Lange Texte mit und ohne Bilder, exakte Wiederholungen und freie Antworten trennen. |
| Geschwindigkeit | Zeit bis zum ersten Token, Prefill je neuem Token, Decode ab dem zweiten Token, gesamte Antwortzeit und Prozessspeicher melden. Auswahl im Graphen und tatsächlichen HIP-Aufruf belegen. Bei unklarer Parität oder fehlendem Nettogewinn den bewährten Pfad beibehalten. |
| Auslieferung | Windows-x64-HIP neu bauen. Vollständiges portables ZIP mit `hip/` und benachbartem `.kpack/`, Abhängigkeiten, Lizenzhinweisen und Prüfsummen unabhängig prüfen. Kein eingefrorenes DeepSeek-Paket. Studio- und Gerätetests getrennt vom Bau ausweisen. |
| Rückgabe an Rulith | [Beitragsplan](../contrib/rulith/README.md) mit eng begrenzten Änderungen, Vergleichsmessungen, Negativtests und Herkunft. Die fremden Sparse-PRs bleiben als Vorarbeiten gekennzeichnet. |

