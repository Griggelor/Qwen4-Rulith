# Test63 Nano Complete R4 · Bildprojektion und Wiederanlauf

[Ein Test in Studio](START_HERE.md) · [Prüfsumme](PORTABLE.md) · [Testdetails](../verification/test63/README.md) · [Roadmap](ROADMAP.md)

**[Nachtrag zum Gerätetest](FIELD63R4.md).** Zwei Bilder erfolgreich, beim dritten Abbruch auf der CPU. [Korrektur in R5](TEST63R5.md).

## Fehler und Eingriff

Im [R3-Feldlauf](FIELD63R3.md) liegen am ersten Bildblock ungültige Werte vor. Position 41.548 entspricht der vierten Projektorzeile (Index 3) von 857. Das Ziel hatte bereits 39.497 neue Textpositionen neben 2.048 übernommenen verarbeitet. Der fertige Prompt mit 115.370 Einträgen passt in 262.144 Plätze. Für diese Anfrage fehlt ein Hinweis auf einen Kontextüberlauf oder Sampling als Auslöser. Die erste betroffene HIP-Operation ist unbekannt. Die spätere Prüfung im R3-Callback bleibt als unabhängige zweite Schranke bestehen.

1. [stage_r4.py](../verification/test63/r4/stage_r4.py) setzt auf den festgelegten R3-Quellen auf. Beide Pfade über `process_mtmd_chunk` und `add_prompt_mixed` nutzen die gemeinsame Bildkodierung. Nach `mtmd_batch_encode` und vor der Übergabe des Bildes an den Zielgraphen prüft [vision63r4.h](../verification/test63/r4/vision63r4.h) die Ausgabebereiche aller neu kodierten Bilder im Batch. MTMD kontrolliert Projektorbreite und Ausgabebereiche. R4 prüft den Zeiger, die Dimensionen und die Exponentenbits der Floatwerte. Beim ersten Fehler verwirft R4 den gesamten betroffenen Batch.
2. Bei angefordertem GPU-Offload und einem Kodierfehler oder ungültigen Werten lädt der Slot denselben Projektor einmal separat auf der CPU, ohne Flash Attention. Der zweite Batch verwendet dieselben vorverarbeiteten Bildblöcke in derselben Reihenfolge. Jede zurückgegebene Zeile muss gültig sein. Kein Bild entfällt, kein Wert wird mit Null aufgefüllt. Das Textmodell, MTP und bereits gültiger Text bleiben auf ihrem bisherigen Pfad. Die zusätzliche Projektorkopie benötigt RAM und kann den ersten Bildaufruf deutlich verlängern.
3. Nur nach erfolgreicher Wiederholung verarbeitet dieser Slot weitere Bilder der Anfrage direkt auf der CPU. Beim Reset wird zuerst der Batch freigegeben, dann der CPU-Projektor. Die nächste Anfrage beginnt wieder auf dem primären Pfad. Bei expliziter CPU-Vorgabe gibt es keinen weiteren Ersatzversuch. Scheitert die Wiederholung ebenfalls, greift der kontrollierte Abbruch mit Bereinigung. Nach Übergabe an das Ziel gibt es keinen automatischen zweiten Decode. Auch einen Prozessabsturz im Treiber kann dieser Schutz nicht abfangen.
4. Der Komplettstarter fordert gruppierten Prefill (PP62) wieder für das erkannte separate 40-Block-Ziel und die Variante mit integriertem Kopf an. Die explizite Vorgabe hat Vorrang. Index, Gather, MTP, Expertendiagnose und Mix-Zähler behalten die Complete-Konfiguration. Der adaptive Tabellenregler behält seine eigenen Zulassungskriterien für den integrierten Kopf. Eine aktive Option beweist keinen GPU-Dispatch. Die Jinja-, Tool-, Sampling-, Cache- und MTP-Schutzmaßnahmen bleiben erhalten. Keine Änderung der Quantisierung, des Samplings oder der Kontextgrenze.

## Log lesen

| Signal | Aussage |
|---|---|
| `Q4R_ROUTE63R3 split=1` und `grouped_requested=1` | Vorwahl beim separaten Ziel. Für ausgeführte Arbeit zusätzlich `Q4R_NANO_PREFILL62 dispatch=1`, `Q4R_INDEX63` und `Q4R_GATHER63` prüfen. |
| `Q4R_VISION63R4 stage=config` und, falls vorhanden, `CLIP using … backend` | Konfiguration neben tatsächlicher Backend-Auswahl. `route=gpu` steht für angeforderten Offload, der auf einem CPU-Rechner auch intern zur CPU führen kann. |
| `stage=predecode` | Startposition des Bildblocks im Prompt, Zeilenzahl und Breite. Bei ungültigen Werten zusätzlich erste Zeile, Spalte sowie NaN und Inf dieser Zeile. |
| `stage=load`, `stage=retry` | Ladezeit und Gesamtdauer der Wiederholung in µs. Die Gesamtdauer enthält das Laden. `ok=1 sticky=1` bestätigt den Wechsel. Spätere Bildblöcke separat berücksichtigen. |
| `stage=reject before_target=1` | Bild vor Übergabe verworfen. Bei gültiger Vorprüfung und späterem Fehler als Nächstes Übertragung, Synchronisierung und Zielgraph untersuchen. |
| `Q4R_IMAGE57`, `Q4R_CARRY63R3`, `Q4R_END55` | Bild-Decode, Zustandsübergabe und Abschluss getrennt prüfen. Endliche Werte allein belegen keine sinnvolle Bildantwort. |

Die Standardmessung braucht keine weiteren Schalter. Für Entwickler prüft `Q4R_VISION_AB63R4=1` den ersten gültigen Offload-Batch zusätzlich mit der CPU und protokolliert maximale absolute Abweichung und RMS. Die primäre gültige Ausgabe bleibt maßgeblich. `Q4R_VISION_FA63R4=0` deaktiviert Flash Attention nur für den Nano-Projektor. `Q4R_VISION_OPS63R4=1` prüft zusammenhängende F16/F32-Ausgaben von IM2COL und FLASH_ATTN_EXT, soweit der Backend-Callback sie erfasst. Das verändert die Zeitmessung und eventuell die Ausführungsreihenfolge. `Q4R_VISION_RETRY63R4=0` unterbindet die Wiederholung und lässt die Vorprüfung aktiv. [Lokale Auswertung](../verification/test63/metrics/README.md) für vollständige und abgebrochene Läufe.

## Beleg und Grenzen

[Host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51382343391) · [Paket und Scans](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851551) · [CPU-Prüfungen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/51384851605)

Das ausgelieferte Archiv wurde separat von GitHub geladen und ausgehend von den geprüften Eingängen dateiweise abgeglichen. Der synthetische Windows-Server hat auf CPU die 857- und 509-Zeilen-Fälle mit gültiger Übergabe sowie die beiden negativen Fälle mit anschließender Textanfrage bestanden. Der erfolgreiche Ersatz einer ungültigen Primärausgabe durch eine gültige Zweitausgabe ist im isolierten C++-Test mit kontrolliertem Backend geprüft. Beim integrierten CPU-Lauf mit absichtlich defektem Projektor scheitern beide Berechnungen erwartungsgemäß. Ohne Strix-Halo-Hardware fehlen der endgültige Nachweis des Ersatzpfads am betroffenen Bild und eine Leistungs- oder Qualitätsaussage.
