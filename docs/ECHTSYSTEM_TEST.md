# Echtsystemtest — Test18, aktueller Diagnosekandidat

**Checked checkpoint (2026-12-13).** [Corrected follow-up 49106080177](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080177) complete native Windows HIP SUCCESS, no export. [Test19 native 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) source/actual server compile SUCCESS; still gated on older verify run 49106080160. [Portable 49108698707](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698707) 44 fixtures PASS and exact export gate running. [Ranked shadow 49109072738](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109072738) lifecycle host fixture PASS; actual memory/graph compile in progress at inspection. Atomic bounded observation counter correction in successor commit, no native build. [Test19 physical qualification](TEST19_PHYSICAL_QUALIFICATION.md) defines isolated switches and matched checks; script-free preselected activation path still not established. All experiments remain OFF by default, no new portable artifact or physical GPU/throughput claim. Test18 preserved.

**Test19 portable preparation (2026-12-13).** [Exact native candidate 49106884807](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) actual source-host/server compile SUCCESS; Linux final source SHA256 `7eb245b4421a912d641b55617b5ba9ad1e3e865f5acfd70094d22e6ea35d5749` (34 modified/new files, source commit `260facc7f5271e2abfcf2984981c7c609af989d3`). Corrected Gather host/source/graph [49106633698](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106633698) SUCCESS; corrected MTP2 native [49106080159](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080159) SUCCESS. Added [Test19 portable workflow](../.github/workflows/windows-test19-portable.yml) with checked source pin, actual successful export provenance and artifact ID/hash/size frozen from API and recorded in audit (no fabricated artifact pin), independent reconstruction of extended export policy from immutable historical review, full existing PathFix/OpenMP/PE/native 50-case profile/ZIP gates. Fixtures and native packaging pending; native Test19 still gated on predecessor builds. No GPU result, no new portable artifact yet. All new experiments default OFF; initial Test19 package is a diagnostic baseline, not a speed claim. Preserve Test18, no operator setup scripts.

**Physical MTP2 observation (2026-12-13).** [Anonymized evidence](TEST18_MTP2_ECHTSYSTEM_2026-12-13.md): nine real Studio requests, 126–135.5K occupied, 34.32 counted t/s, 29.53–40.02 displayed t/s, 59.65% acceptance, 953 clone skips, zero restore markers. Embedded MTP active despite auto-profile exclusion with mmproj. Target/verify dominates sampled cycle wall. Cold/append execution observed; matched AR/200K/restore/quality/Flash-Next/stability NOT_RUN. [MTP2 cycle research](../research/mtp2_cycle/) stages independent default-off hidden-row deferral, first-candidate margin cap, and separately qualified R1 direct-scan; source anchors/reverse and 10 local helper cases PASS; full native CI pending, no new package. Preserve Test18 and prioritize target verification and image-aware QSA correctness.

**Entscheidung vom 12.12.2026** — Wir testen das vorhandene Paket auf Strix Halo unter Windows x64 mit HIP (gfx1151) in Unsloth Studio. Die Prüfung von Code, Tests und CI-Protokollen ergab keinen neuen Befund, der vor diesem Test einen weiteren Build erfordert. Die Freigabe für den Dauerbetrieb steht aus.

Das aktualisierte Unsloth-Modell wurde laut Betreiber bereits heruntergeladen. Für den Test verwenden wir Qwen4-35B-A3B Q8_0 GGUF mit dem eingebetteten MTP-Head. Welche Dateien Studio tatsächlich lädt und ob der Head aktiv ist, bleibt zu prüfen. Für den ersten Lauf genügen die normalen Studio-Logs. Modell, bisherige Installation und Einstellungen bleiben erhalten.

**Test18** ist zusätzlich als [byteidentisches inneres ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48967657965/artifacts/16613663548) bis 11.01.2027 um 12:18 MEZ verfügbar. Die ursprüngliche Build- und Paketprüfung bleibt maßgeblich.

[Komplettes Test18-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272), native und portable CI PASS. [Exakte Herkunft, Hashes und Ablaufdatum](PORTABLE.md). Physischer GPU-/Studio-Test NOT_RUN. Kein stabiler Release, keine neue Performancebehauptung. Keine erneute Installation oder Nutzer-Skripte.

## Ablauf in Unsloth Studio

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken. `hip/` und `.kpack/` nebeneinander belassen und nur `hip` als Custom Backend in Unsloth Studio wählen. Bisheriges Backend sowie Test16/17 unverändert behalten.
2. Den ursprünglichen Absturz separat prüfen. Möglichst denselben Checkpoint mit demselben Modell, internem MTP und unveränderten Einstellungen wiederherstellen. Normales Log vom Start bis Request-Ende oder Fehler privat aufbewahren. Nicht aus einem kalten erfolgreichen Request auf den korrigierten Restore schließen.
3. Den Kaltlauf und normalen Codingbetrieb separat vergleichen. Bei gleichem Modell, Backend und tatsächlich belegtem Kontext (8K, dann ca. 200K) einmal ohne MTP und einmal mit explizitem internem MTP arbeiten (maximal zwei Draft-Tokens, sofern in der vorhandenen Oberfläche wählbar). Kein externer Drafter als stiller Ersatz. Decode, Prefill, sichtbare Latenz, Cache-Wiederverwendung und Ausgabeverhalten getrennt bewerten.
4. Flash-Next mit bisherigem Modell, Projektor und Einstellungen für Text und eine lange Bildanfrage testen. Das bisherige Backend als Rückfalloption behalten. Mehrstündiger Codingbetrieb und tatsächliche GPU-Parität bleiben eigene Gates.

## Optionale Messungen zur Hardware-Recherche

Zuerst den ursprünglichen Restore und den Vergleich ohne MTP gegen internes MTP mit höchstens zwei Draft-Tokens abschließen. Wenn Studio die Auswahl erlaubt, anschließend dieselben Aufgaben mit Limit 3 und bei langem Kontext auch mit Limit 4 wiederholen. Jede Variante separat starten und die tatsächliche Belegung festhalten. Keine zusätzlichen Skripte oder Änderungen an der Installation.

| Belegter Kontext | MTP aus | Limit 2 | Limit 3 | Limit 4 |
|---|---|---|---|---|
| 8.192 | Basis | Basis | Zusatz | Optional |
| 32K bis 64K, gleicher Stand je Vergleich | Zusatz | Zusatz | Zusatz | Optional |
| Rund 200.000 | Basis | Basis | Zusatz | Zusatz |

Alle Zusatzmessungen stehen aus. Neue Funktionen, Änderungen vorhandenen Codes und frei formulierte Erklärungen getrennt auswerten. Bei identischen Aufgaben die Ausgabequalität und die Zeit pro bestätigtem Token vergleichen. Bei drei Vorschlägen passen bis zu vier Verify-Zeilen in den aktuellen QSA-Pair-Pfad. Bei vier Vorschlägen kann die fünfte Zeile diese Grenze überschreiten. Die tatsächliche Ausführung ergibt sich erst aus den Diagnosewerten. [Quellen, Grenzen und weitere Versuche](HARDWARE_RESEARCH_2026-12-12.md).

## Was als Ergebnis zählt

Alle Zeilen beziehen sich auf Test18. Bei der Auswertung pro Prüfung und Variante `PASS`, `FAIL`, `BLOCKED` oder `NOT_RUN` und einen kurzen, anonymisierten Befund festhalten. Rohlogs, Prompts, Code, lokale Pfade und Modellinformationen mit privaten Bezügen bleiben außerhalb von GitHub.

| Prüfung | Beobachtung oder Vergleich | Stand am 12.12.2026 |
|---|---|---|
| Ursprünglicher Absturz | Prüfen, ob der betreffende Checkpoint geladen wurde und die Anfrage über die frühere Assertion `n_bid <= n_blocks` hinaus korrekt endet. Eine vollständige Neuberechnung gesondert markieren. | NOT_RUN |
| Internes MTP | Modellrevision, gewählten Modus und tatsächliche Draft-Aktivität getrennt belegen. Falls die Oberfläche keine Begrenzung auf zwei Tokens erlaubt, den tatsächlichen Modus festhalten. | NOT_RUN |
| Codingqualität | Dieselbe Aufgabe mit Test18 und einer funktionierenden Referenz-Engine bei gleichem Modell und gleichen Einstellungen lösen. Patch anwenden, Build und vorab festgelegte Funktionstests auswerten. | NOT_RUN |
| Langer Kontext und Cache | Vorgaben am Anfang, in der Mitte und am Ende abfragen. Eine frühere Datei ändern und prüfen, ob die Antwort den neuen Stand verwendet. Identische Eingabe nach Restore und nach vollständigem Neuaufbau vergleichen. | NOT_RUN |
| Leistung | Bei 8.192 und rund 200.000 belegten Tokens jeweils MTP aus und internes MTP vergleichen. Prefill, Zeit bis zur ersten sichtbaren Antwort, Decode, Gesamtdauer und Cache-Wiederverwendung getrennt erfassen. | NOT_RUN |
| Flash-Next | Text und die bisherige lange Bildanfrage mit demselben Projektor prüfen. Ergebnisse getrennt festhalten. | NOT_RUN |
| Dauerbetrieb | Dauer, belegten Kontext, Hänger, Abstürze, Wiederholungen und falsche Rückgriffe auf frühere Dateistände im mehrstündigen Codingbetrieb erfassen. | NOT_RUN |

Falls der ursprüngliche Checkpoint oder die damalige Modellrevision fehlt, die exakte Reproduktion als `BLOCKED` dokumentieren. Einen vergleichbaren Restore mit dem aktualisierten Modell getrennt auswerten. Die übrigen Prüfungen können unabhängig weiterlaufen.

## Auswertung auf Entwicklerseite

Der [kontrollierte Vergleich](BENCHMARK_PROTOCOL.md) verwendet für Test18 ausdrücklich den eingebetteten Head (`--mtp-source embedded`). Bei exakt 200.000 Prompt-Tokens im Fenster von 262.144 Tokens laufen nach dem Aufwärmen je mindestens drei Wiederholungen mit 512 Ausgabetokens, einmal ohne MTP und einmal mit maximal zwei Draft-Tokens. Für die reine Durchsatzmessung bleiben Profiling und Kernel-Prüfungen deaktiviert. Bei identischen Greedy-Ausgaben und geprüfter Laufzeitidentität gilt ein Medianplus von mindestens 10 % als belastbarer Hinweis auf einen MTP-Gewinn, wenn der langsamste MTP-Lauf schneller als der schnellste Vergleichslauf ist. Das absolute Ziel liegt unabhängig davon bei mindestens **50 Ausgabetokens/s**, angestrebt sind 60–80.

Der [Durchsatztest](../benchmarks/direct_bench.py) erzwingt die Ausgabelänge und ignoriert das natürliche Generierungsende. Gleiche Token-Hashes können auch bei zwei fachlich falschen Antworten auftreten. Deshalb werden die Codingaufgaben zusätzlich mit normalem Antwortende und unabhängigen Tests bewertet. Neue Implementierung, Dateiänderung und reine Übernahme vorhandener Textteile getrennt betrachten.

Bei deutlichem Einbruch zwischen 8K und 200K zuerst QSA/Indexer und Cache-Verhalten untersuchen. Bleibt der Durchsatz schon bei 8K niedrig, die Kosten der Q8-Projektionen, Experten, Hyper-Connections und GDN-Schichten messen. Bei geringem MTP-Gewinn die ausgegebenen Tokens je vollständigem Draft-/Verify-Zyklus und dessen Dauer prüfen. Die [Strix-Halo-Vergleiche](PERFORMANCE_RESEARCH_2026-12-10.md) liefern Hypothesen. Über die [Forschungskandidaten R1–R7](DEVELOPMENT_R1_R7.md) entscheiden wir anhand gemessener Kosten und nachgewiesener Korrektheit auf der Zielhardware.

Die Entwicklerauswertung nutzt zusätzlich Q4R_QSA_SELECT, Q4R_QSA_SCORE_GRAPH, Q4R_QSA_MATCH und rollenbezogene Schema-2-Graph/Score-Marker sowie Restore-Signaturen. Abwesenheit eines Markers beweist keinen Fallback. Die Entwicklerauswertung unterscheidet Restore-Timing/-Trace, danach beobachtete Generierungsmarker, erneute Vollverarbeitung und Fehlersignaturen je Startmarker. Das ist nur Log-Reihenfolge, kein Nachweis desselben Requests, erfolgreicher Wiederherstellung oder neuer Tokens. Durchsatzbeobachtungen werden zusätzlich getrennt nach positiven Draft-Zählern, null Draft mit positiven Verify-Zählern und beiden Zählern null. Die Progress-Zähler sind kumulativ; keine automatische Zuordnung zu AR/MTP oder einem konkreten Drafter. Test18 enthält keine R1–R7 Forschungsprogramme oder aktivierten Top-K-Tie-Scan. Siehe [aktuellen Status](STATUS.md).

---

# Archiv — Konsolidierter Echtsystemtest für Test16

Die folgenden Angaben gelten ausschließlich für den früheren Vergleichsstand. Für die aktuelle Runde gilt der Test18-Abschnitt oben.

**Test16 native and complete portable CI PASS (2026-12-09), physical GPU/Unsloth NOT_RUN.** Native [48403709478](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48403709478), exact source d221daaaef1b059f027254f03c26a7182f1d3cfb, engine artifact 16335518310 SHA256 `8ec4c4cf0aaa597038b9ea4e5583fa478759f584b941a5b69b3f8ee177f2272e`, exact pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable qualification 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) both jobs PASS, including mandatory actual native header/profile probes, runtime/PE/PathFix/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499) outer 149577992 bytes SHA256 `020ebc4d04dd59ff27845d73f337d234d62e9c26f6594827712f65b5e7414543`, expires 2026-12-16 21:38:16 UTC. Inner ZIP 149577798 bytes SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16338376286) 19527 bytes SHA256 `89369968ed55c529791d2ebaa8ad1eaaca767e24e6a2411af121b244cc13b774`, expires 2027-03-09 21:31:09 UTC. Verified CI logs and API metadata; no independent binary download or physical GPU execution. [Test15 rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470).


**Aktualisierte Bereitstellung:** [Current byte-identical Test16 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) expires 2027-01-09 20:03:04 UTC; outer SHA256 `563ca237602649f4b2f08cc61c54ab2be3efd485ae74c417453ac5aacab21be5`, 149577992 bytes; inner SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`, 149577798 bytes. Original portable CI [48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) remains the canonical qualification. Preservation [48635296128](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128) PASS; no rebuild, no engine/runtime change or new release.

Das folgende Vorgehen gilt ausschließlich für Test16. Experimenteller Top-K-Pfad bleibt standardmäßig deaktiviert. Keine Änderung von Modellgewichten oder Einstellungen.

## 1. Bereitstellung

- [Test16 herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031); äußeres Actions-ZIP, darin vollständiges Qwen4-Rulith_Portable_gfx1151_Test16.zip. Verfügbar bis 09.01.2027 21:03 MEZ (20:03:04 UTC). Innere ZIP-Datei 149577798 Bytes; SHA-256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`. [Exakte Herkunft und Audit](STATUS.md).
- Beide ZIP-Ebenen vollständig in einen **neuen** Ordner entpacken. hip/ und .kpack/ müssen nebeneinander liegen; vorhandenes Backend und Modell unverändert lassen. In Unsloth Studio hip als Custom Backend wählen. Keine Installation, kein SDK, keine Python-/PowerShell-Skripte, keine alten DLLs kopieren.
- [Test15 als unabhängig gepackter Vergleich/Rückfallstand](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470) ist optional, nicht vor Test16 erforderlich. Test02-PathFix bzw. bisher funktionierendes Backend weiterhin behalten. Keine Zwischentests erbeten.

## 2. Qwen4 — normaler Test

**Erster Leistungsvergleich:** Test16 mit dem vorhandenen kompatiblen MTP-Head und maximal **zwei Draft-Tokens** (`fixed2`) gegen dasselbe Test16 mit Spekulation aus. Beide Läufe mit demselben Q8_0-Modell, derselben Coding-Aufgabe und möglichst gleichem tatsächlich belegtem Kontext, vergleichbarer Cache-Ausgangslage und gleichem Ausgabeumfang. Prefill und Ausgabe getrennt beobachten. Wenn Studio die Draft-Grenze nicht anbietet, die normale Test16-Runde mit der vorhandenen Konfiguration fahren und den verwendeten Modus im Bericht nennen. Der kontrollierte Vergleich kann dann separat auf Entwicklerseite erfolgen. Keine Änderungen an produktiven Einstellungen oder Modellen nötig.

Die erste Auswertung sucht bei exakt 200.000 Prompt-Tokens **mindestens 10 % mehr medianen Decode-Durchsatz** mit wiederholbaren Läufen und identischer Greedy-Ausgabe. **50 Output-Token/s** bleiben das separate absolute Projektziel. Der A/B-Vergleich bewertet den Nettoeffekt des gewählten MTP-Modus auf Test16. Für einen Vergleich mit der bisher benutzten Engine müssen MTP-Modus und übrige Einstellungen auf beiden Seiten gleich sein. Siehe [kontrolliertes Protokoll](BENCHMARK_PROTOCOL.md#test16-200k-decode-screening).

Unsloth Qwen4-35B-A3B Q8_0, vorhandener kompatibler MTP-Head bzw. gewählte vorhandene Konfiguration, bisherige Sampling-/KV-/Loader-/Offload-Einstellungen unverändert. Ziel 262144 Kontextfenster, kein stilles Umstellen von Modell, Quantisierung, Draft-Cap oder Sampling. Zunächst eine kurze normale Coding-Anfrage, dann typisches Coding mit wachsendem oder vorhandenem langem Kontext, möglichst bis etwa 200.000 tatsächlich belegt. Falls nötig die bestehenden Einstellungen/Head-Version im Testbericht nennen, nicht erraten.

- Normaler Text plausibel, kein Absturz oder Hänger, kein auffälliger Qualitäts-/Cache-Rückschritt.
- Tatsächlich belegter Kontext (nicht nur eingestelltes Fenster), sichtbarer Output-Durchsatz, Prefill bei neuem Prompt und Wiederverwendung des Cache beobachten.
- Bei langen Arbeitsläufen normale Logs erhalten; besonders Bereich um 200K. Ein einzelner subjektiver t/s-Wert ohne Kontext, Ausgabeumfang und Einstellungen ist keine kontrollierte Leistungsmessung.
- Ziel: >=50 Output-t/s bei ungefähr 200K tatsächlich belegtem Kontext, 60–80 erwünscht. Ein normaler Lauf liefert Beobachtung, kontrollierter Benchmark folgt bei Bedarf.

## 3. Flash-Next — Kompatibilitätsprüfung

Gleiche bislang verwendete Flash-Next Variante (EXL3 oder verfügbares Standard-GGUF/Mixed), Projektor und Einstellungen. Text, dann Bild im normalen Betrieb; nach Möglichkeit bisherige lange Bild-Anfrage (vorheriger Fehler um ca. 70K Promptposition) reproduzieren. Test16 soll beide Modellfamilien unterstützen; echter Flash-Next Langkontext-Vision-Fall bleibt offen. Kein Modellwechsel als stiller Workaround. Bei Fehler zum bisherigen Backend zurückkehren, vollständigen Logabschnitt sichern. PathFix ist in Test16 und Test15 enthalten; lokale Katalogprüfung ist nicht gleich erfolgreicher Bildlauf.

## 4. Für die spätere Auswertung

Normale Unsloth-/llama-server-Logs reichen zunächst; keine zusätzliche Einstellung nötig. Log möglichst vom Start des betreffenden Servers bis Request-Ende oder Fehler behalten, separat pro Modell/Prozess. Zur privaten Analyse übergeben, nicht in das öffentliche Repository kopieren; sensible Pfade, Prompts und Code können im Original stehen. Zusätzlich kurz Modellvariante, gewählten Drafter, Context/Batch/KV/Sampling (soweit bekannt), auffällige Geschwindigkeit/Fehler und Zeitpunkt nennen. Keine speziellen Skripte oder manuelle Logs erzeugen.

Entwicklerauswertung (nicht durch Operator):

Erste private Auswertung über `benchmarks/test16_intake.py`; getrennte Logs je Modellprozess, vollständige Beobachtungen nahe 200K (190K–210K Kontextende) und Hinweise auf mögliche Logvermischung, Fehler oder Diagnoseinstrumentierung. Kein automatischer Leistungs-, Paritäts- oder Stabilitätsnachweis.

- Q4R_ROCBLAS_PATH local=1, Q4R_PERF_AUTO, Q4R_MOE_DEFAULTS, Q4R_RUNTIME_DEFAULTS, Q4R_QSA_PAIR_DEFAULT, Q4R_PROFILE, ggf. Q4R_SPEC_NORMALIZED; Headerprofil/CLI-Auswahl sind Konfiguration, nicht automatisch echte Kernel-Aktivierung.
- Q4R_QSA_PAIR_DECODE, Q4R_QSA_WAVE32_DECODE, PLE-/Q8-/MoE-/MTP-Dispatch, adaptive Marker; bei QSA Pair tatsächliche Blockkey-Anzahl und Query-Breite. Nicht aus Kontextlänge ableiten.
- Q4R_REQUEST, Q4R_DECODE_PROGRESS, Q4R_SERVER_WINDOW: gewichteter Prefill/Decode, Akzeptanz, Cache, Klon/Restore-Zähler, Kontextendbereiche. CPU-Zeitanteile sind keine GPU-Kernelzeiten. Fault triage: konkrete Marker und Signaturen, keine automatische Ursachenzuschreibung.
- Falls echte GPU-Parität oder isolierte Performance untersucht werden muss, separate kontrollierte Phase (8K/200K, gleiche exakte Modell-/Head-/Input-/Output-/Settings-Identität, mehrere Wiederholungen, Vergleich auf derselben Engine, Check-Modus getrennt von Throughput). Siehe BENCHMARK_PROTOCOL.md. Keine GPU-Behauptung aus CI oder Host-Modellen.

## 5. Freigabestatus

Native Quellcode-/HIP- und Paketqualifikation PASS (inkl. tatsächlichem MTP/DFlash-Header-Probe). Test16 ist der aktuelle kumulative Diagnosekandidat, kein stabiler Produktionsrelease. Aktuelle Entwickler-Clienttests siehe [STATUS](STATUS.md); diese ändern das eingefrorene Binary nicht. Physische GPU-Parität, reale Qwen4-200K-Leistung, Flash-Next-Langbild-Replay und mehrstündige Stabilität sind noch nicht nachgewiesen. Keine behauptete Beschleunigung. Neue Kernels erst anhand tatsächlicher Engpassdaten weiter optimieren; bei konkretem Fehler gezielt korrigieren.

[Historische Anleitung und ältere Teststände](https://github.com/Griggelor/Qwen4-Rulith/blob/d34cd79f32d36306ea3a27a5c80a112e1af023d1/docs/ECHTSYSTEM_TEST.md).
