# Dual-Verifikation mit simulierten Zuständen

`python3 verification/analysis49/dual.py work/rulith/src/llama.cpp` extrahiert fünf Methoden unmittelbar aus `common/speculative.cpp`, kompiliert sie mit C++17 und führt sie gegen deterministische Host-Doubles aus: `propose_external`, `verify_selected_target`, `commit_selected_target`, `decode_selected_rows` und `catch_up_selected_rows`.

Die Prüfung deckt Kandidatentiefen 1 bis 7, für jede Tiefe alle akzeptierten Präfixlängen und drei Rückrollkapazitäten (0, 3 und 7) ab. Sie prüft Zielpositionen, verzögertes Catch-up beider Draft-Kontexte, vollständige und partielle Annahme sowie Replay und begrenztes Trimmen. Zusätzlich prüft sie leere, zu lange und ungültige Kandidaten, veraltetes Ticket und Zielposition, SWA-Ablehnung sowie simulierte Fehler beim Speichern, Dekodieren, Wiederherstellen, Trimmen und Catch-up einschließlich Poisoning. Ergebnis im vorliegenden Lauf: bestanden.

Die Doubles simulieren Positionen, Rückgabewerte und Aufrufzahlen. Insbesondere sind `propose_selected`, `rewind_draft_cycle` und `commit_target_prefix` vereinfacht. Die Zustandswiederherstellung und das Modellverhalten werden nicht realistisch nachgebildet. Der Test belegt weder Korrektheit echter Dual-Modelle noch GPU-, KV-Cache-, Tensor- oder Sampling-Verhalten und ersetzt keinen Integrationstest. Die Dual-Konfiguration bleibt auf Tiefe drei begrenzt.
