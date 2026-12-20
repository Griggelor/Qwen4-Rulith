# Test45 · Flash Next, Muse, Nano

Aktiver Zweig [test45-realtime-flash-muse-nano](https://github.com/Griggelor/Qwen4-Rulith/tree/test45-realtime-flash-muse-nano). [Test45, Prüfstand und Bedienung](TEST45.md). Der [native Test44-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) ist erfolgreich. Die folgenden älteren Einträge dokumentieren den Verlauf.

---

# Entwicklungsroadmap · Test44

20. Dezember 2026 · [Projektstand](STATUS.md) · [Analyse von Muse und Nano](TEST44_ANALYSE.md) · [Flash-Agentenlauf](TEST44_FLASH.md) · [Sparse Attention](TEST44_SPARSE.md) · [Beiträge für Rulith](../contrib/rulith/README.md)

**Nächster Schritt** ist ein separater Windows-HIP-Referenzbau von [Rulith 0.10.0](https://github.com/rulith-dev/rulith-inference/releases/tag/v0.10.0) auf gfx1151. Damit vergleichen wir unsere Änderungen einzeln. [Test43](TEST43.md) auf Rulith 0.9.0 bleibt das letzte geprüfte Windows-Paket. Die Studio-Prüfung von Test43 mit echten Modellen ist offen. Es gibt noch keinen Test44-Build.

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

**Stand am 20. Dezember** · Quellanalyse und lokale Prüfungen sind dokumentiert. Integration, Windows-Bau von Test44, Radeon-Messungen der neuen Varianten und Einreichung der PRs stehen aus. Der [Statusverlauf](STATUS.md) hält die Nachweise fest. [Prüfprotokoll](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) und [Wiederholung der lokalen Checks](../verification/analysis44/README.md) ergänzen diese Roadmap.
