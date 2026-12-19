# Test34 · Nano in Unsloth Studio

**Experiment für Windows x64, Radeon 8060S (gfx1151).** [Test34-Studio-gfx1151.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672) · [Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012) · [CPU-Vergleich](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50410181765) · [Änderungen](TEST34.md) · [Test33](TEST33_STUDIO.md)

**[Aktuelle Messungen](TEST34_AUTO_ANALYSIS.md)** Nano erreichte bei 2.048 / 2.048 ohne MTP 292,51 tok/s im kalten Prefill. Bei Flash-Next EXL3 mit passendem MTP-Kopf, einem Slot und Standard-Seed ist Maximum 3 die geprüfte adaptive Einstellung mit oder ohne Projektor. Ein Maximum von 4 schaltete in diesem Build bei Flash-Next auf eine feste effektive Tiefe von 3. Die [Erweiterungen für Test35](TEST35_PLAN.md) sind geplant.

## Start

Das GitHub-Archiv und die darin enthaltene ZIP-Datei in einen neuen Ordner entpacken. Die Unterordner `hip`, `.kpack` und `ds41` zusammenlassen. In Studio den Ordner **hip** aus Test34 wählen. Die bisherige Installation behalten. Keine Skripte oder zusätzlichen DLLs erforderlich.

Beide Teile der vorhandenen Nano MXFP4_MOE im selben Modellordner lassen. Mit einem Slot und ohne Bildprojektor testen. Die ersten Vergleiche mit identischen KV-Einstellungen, unverändertem Sampling, gleichem Prompt, gleichem Kontext und gleicher Ausgabegrenze durchführen. Der bestehende Q8_0-Cache ist geeignet. Bei F16 ist zusätzlich kompaktes Lesen möglich. Ein Wechsel des Cache-Formats verändert den Vergleich.

**Hinweis aus [Test33](TEST33_RESULTS.md)** Zwei kalte Nano-Prompts mit je 24.213 Tokens scheiterten bei Batch und physischer Batchgröße 8.192 in rocBLAS, einmal auch ohne MTP. Für den ersten kurzen Texttest im Log `Q4R_PROFILE ... mmproj=0` prüfen. Auch ein reiner Textchat kann den Projektor geladen haben. Bei aktivem Projektor ist Nano-Auto-MTP gesperrt. Die Absturzursache bleibt offen.

**[Erste Test34-Ergebnisse](TEST34_RESULTS.md)** Vier Sitzungen liefen bei Batch 2.048 und physischer Batchgröße 512 ohne Projektor. Für einen direkten Vergleich den langen Prompt bei ausgeschaltetem MTP ohne Cache-Wiederverwendung mit physischer Batchgröße 512, 1.024 und 2.048 testen. Die logische Batchgröße bei 2.048 belassen. Im ersten `Q4R_PREFILL33` des Hauptmodells zählt `actual`. Für den MTP-Vergleich die stabilen Werte beibehalten. Bei erneutem Fehler auf die funktionierende Einstellung oder Stock zurückgehen.

| Durchlauf | In Studio einstellen | Prüfen |
| --- | --- | --- |
| 1 | Speculative Decoding aus | Kalter Prefill und fortlaufende Textausgabe, anschließend eine zweite Nachricht. |
| 2 | Ausschließlich MTP, Minimum 0 oder 1, Maximum 2 | Eingebauter NextN-Kopf, kein externer Drafter, kein zusätzliches N-Gramm-Verfahren. Standard-Seed für die adaptive Auswahl. |
| 3 | Ausschließlich MTP, Minimum 0 oder 1, Maximum 3 | Vergleich mit Maximum 2 bei gleichem Prompt und Ausgabelimit. |

Die Auswahl **MTP** aktiviert das Draft-Verfahren. Bei erfolgreicher Freigabe ermittelt Rulith die passende Tiefe intern. Bei Maximum 4 und 5 blieb der breite Regler in den ersten Tests gesperrt. Trotz `pure=1` zeigten die Logs `mtp_only=0`, `Q4R_WIDE34 eligible=0` und `Q4R_MTP_LIMIT ... capacity=3`. Diese Läufe erlauben keine Aussage zur Geschwindigkeit mit vier oder fünf Vorschlägen. Das Studio-Menü „Auto“ kann ein anderes Verfahren wählen. Änderungen der Ladeparameter bei Bedarf mit erneutem Laden übernehmen. Für einen festen Vergleich bei einem einzigen Vorschlag Maximum 1 wählen.

## Log lesen

| Meldung | Bedeutung |
| --- | --- |
| `Q4R_NANO34 on=1` | Test34 beobachtet einen verarbeiteten Nano-Graphen. `gpu`, `cpu` und `other` zählen ausgewählte Operationen. Die Zähler belegen keine bestimmte Kernel-Laufzeit. |
| `draft=1 outputs=0 idx=0` mit `moe=0 fa=0` | Beim Nachführen des Draft-Caches entfällt die Ausgabeberechnung. |
| `score_max_bytes`, `compact`, `fused` | Größter einzelner Score-Tensor im beobachteten Graphen, kompakte Attention-Form und direkter Gather-Pfad. Bei Q8_0 bleibt der reguläre Pfad aktiv. Hauptmodell (`draft=0`) und MTP-Kopf (`draft=1`) getrennt prüfen. Der Kopf hat standardmäßig einen eigenen F16-Cache und kann bei Q8_0 im Hauptmodell weiterhin `compact=1` melden. |
| `Q4R_FAMILY33 family=nano matched=1 embedded=1` | Der passende integrierte Kopf wurde erkannt. Bei deaktiviertem MTP fehlt er erwartungsgemäß. |
| `Q4R_GDP33` | Bei direktem Rollback 10 Zustandsebenen mit Maximum 3 oder 16 mit Maximum 5. |
| `Q4R_AUTO28_REQUEST allowed=1` | Die Anfrage erlaubt zeitbasierte Anpassung. Ein fester Seed kann diese bei Sampling abschalten. |
| `Q4R_AUTO28_CHOICE`, `Q4R_GATE32`, `Q4R_RESULT32` | Entscheidungen und Lookup für das kurze Fenster. Seltene Treffer sind bei neuem Text normal. |
| `Q4R_WIDE34 eligible=1`, `Q4R_CHOICE34` | Separater Regler für Maximum 4 oder 5. Die frühere Meldung `Q4R_AUTO28 ... reason=bounds` ist dann erwartbar. `probe=1` kennzeichnet Messungen, `probe=0` eine Auswahl. Negative Platzhalter in der Ratenliste sind noch ungemessene Tiefen. |
| `Q4R_REQUEST` | Tatsächliche Vorschläge und Annahmen, Verifikationen, Zeiten und Wiederherstellungen. Bei `drafted=0` ist kein Geschwindigkeitsgewinn durch angenommene Vorschläge belegt. |

## Vergleich und Fehlerfall

Nach dem Kurztest denselben längeren Chat mit etwa 21–23K belegten Tokens wie beim [Nano-Stock-Test](MISTRAL_NANO.md) verwenden. Frischen Text und eine gezielte Dateibearbeitung getrennt auswerten. Pro Versuch mindestens 256 neue Tokens anfordern. Für belastbare Zahlen Test33 und Test34 abwechseln, aufwärmen, mindestens dreimal messen und Median und Streuung dokumentieren. Kalten Prefill, Zeit bis zum ersten Token, Decode, volle Runde und gesamte Antwortzeit getrennt erfassen. Bei der Decode-Rate pro Antwort ein Token abziehen, weil das erste im Prefill entsteht. Stoppen, erneutes Öffnen und Weiterführen eines Chats mitprüfen. Die Schritte für längere Kontexte stehen im [Messprotokoll](BENCHMARK_PROTOCOL.md).

Bei abweichender Ausgabe, Speicherproblemen oder einem stillen Neustart zuerst den ursprünglichen Chat mit deaktiviertem MTP vergleichen. Bei Nano-Prefill-Fehlern die Stock-Engine separat auswählen. Keine privaten Chats, Gewichte oder Rohlogs ins Repository stellen.

## Optionale Diagnose für die Entwicklung

Für den normalen Test sind keine Umgebungsvariablen erforderlich. Prozessvariablen vor dem Start setzen und nach dem Vergleich entfernen.

- `Q4R_NANO34=0` schaltet die neuen Rechenwege ab. Für einen echten Versionsvergleich das separate Test33-Paket verwenden.
- `Q4R_NANO_STORE34=0`, `Q4R_NANO_STRIP34=0` und `Q4R_NANO_GATHER34=0` deaktivieren einzelne Optimierungen.
- `Q4R_NANO_FUSED34=1` ist ein zusätzlicher Versuch für passende F16-HIP-Graphen. Standardmäßig aus. `Q4R_NANO_ROLLBACK=0` erzwingt Checkpoints und verhindert den breiten Regler.
- `Q4R_NANO_TRACE34=0` deaktiviert die regulären Graphstichproben. `Q4R_NANO_SYNC34=1` wartet zur Diagnose auf den Backend-Abschluss. Das verfälscht Leistungsmessungen. Ohne Synchronisierung misst `host_us` nur die Einreichung, mit Synchronisierung den beobachteten Graphen einschließlich Wartezeit.
- Die [lokale Auswertung](../verification/test34/summarize.py) liest ein einzelnes Prozesslog und gibt nur Zahlen aus. Messfenster, Graphstichproben und Entscheidungen getrennt betrachten. Die Felder `compact_target_samples` und `compact_draft_samples` unterscheiden beide Kontexte. Die Häufigkeit der Entscheidungen gibt keine Tokenanteile an.

## Herkunft und Prüfsummen

[Quellstand](https://github.com/Griggelor/Qwen4-Rulith/tree/477d4f659cdf8a78ffda91920e585366d79d5a02) · 588 Dateien plus Manifest. GitHub nennt 2027-01-17T23:24:05Z als Ablaufdatum. Anmeldung bei GitHub kann erforderlich sein.

| Archiv | Bytes | SHA-256 |
| --- | ---: | --- |
| Test34-Studio-gfx1151.zip | 259868924 | `3108db1678ced75587dac94b500253ac423d4154b12b99ab457cef8f90875463` |
| Qwen4-Rulith_Portable_gfx1151_Test34-Studio.zip | 259868716 | `119a4cf1d1c07ab4e0e66aee0376a08956c04095c0d756a4afe4481825360533` |

Die Windows-Tests verwenden kleine synthetische Gewichte auf der CPU. Die [Messwerte auf der 8060S](TEST34_RESULTS.md) sind getrennt dokumentiert.
