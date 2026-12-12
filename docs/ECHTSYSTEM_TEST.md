# Echtsystemtest — Test18, aktueller Diagnosekandidat

**Unveränderter Test18, zusätzlich gesichert:** [byteidentisches inneres ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48967657965/artifacts/16613663548), verfügbar bis 11.01.2027 12:18 MEZ. Kein neuer Build; beide ZIP-Ebenen entpacken. Originale Qualifikation bleibt maßgeblich.

[Komplettes Test18-ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272), native und portable CI PASS. [Exakte Herkunft, Hashes und Ablaufdatum](PORTABLE.md). Physischer GPU-/Studio-Test NOT_RUN. Kein stabiler Release, keine neue Performancebehauptung. Keine erneute Installation oder Nutzer-Skripte.

Für den späteren konsolidierten Test, nicht als zusätzlicher Zwischentest:

1. Beide ZIP-Ebenen in einen neuen Ordner entpacken; hip/ und .kpack/ nebeneinander belassen; nur hip als Custom Backend in Unsloth Studio wählen. Bisheriges Backend sowie Test16/17 unverändert behalten.
2. Absturz-Reproduktion separat: vorhandenes Qwen4-Q8_0-Modell, derselbe interne MTP-Head, unveränderte Einstellungen, derselbe Checkpoint-/Kontext-Restore. Normales Log vom Start bis Request-Ende oder Fehler privat aufbewahren. Nicht aus einem kalten erfolgreichen Request auf den korrigierten Restore schließen.
3. Separat Kaltlauf / normaler Codingbetrieb: identisches Modell, identischer tatsächlich belegter Kontext (8K, dann ca. 200K), gleiches Backend, MTP aus vs explizites internes MTP (maximal zwei Draft-Tokens, sofern in vorhandener UI wählbar). Kein externer Drafter als stiller Ersatz. Decode, Prefill, sichtbare Latenz, Cache-Wiederverwendung und Ausgabeverhalten getrennt bewerten.
4. Flash-Next mit bisherigem Modell/Projektor/Settings: Text und lange Bild-Anfrage; ursprünglichen Backend-Fallback unverändert lassen. Mehrstündiger Codingbetrieb und tatsächliche GPU-Parität bleiben eigene Gates.

Normale Logs reichen. Entwicklerauswertung nutzt zusätzlich Q4R_QSA_SELECT, Q4R_QSA_SCORE_GRAPH, Q4R_QSA_MATCH und rollenbezogene Schema-2-Graph/Score-Marker sowie Restore-Signaturen. Abwesenheit eines Markers beweist keinen Fallback. Die Entwicklerauswertung unterscheidet Restore-Timing/-Trace, danach beobachtete Generierungsmarker, erneute Vollverarbeitung und Fehlersignaturen je Startmarker. Das ist nur Log-Reihenfolge, kein Nachweis desselben Requests, erfolgreicher Wiederherstellung oder neuer Tokens. Durchsatzbeobachtungen werden zusätzlich getrennt nach positiven Draft-Zählern, null Draft mit positiven Verify-Zählern und beiden Zählern null. Die Progress-Zähler sind kumulativ; keine automatische Zuordnung zu AR/MTP oder einem konkreten Drafter. Test18 enthält keine R1–R7 Forschungsprogramme oder aktivierten Top-K-Tie-Scan. Siehe [aktuellen Status](STATUS.md).

---

# Konsolidierter Echtsystemtest — Test16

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
