# Test16 complete diagnostic candidate

**Test16 native and complete portable CI PASS (2026-12-09), physical GPU/Unsloth NOT_RUN.** Native [48403709478](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48403709478), exact source d221daaaef1b059f027254f03c26a7182f1d3cfb, engine artifact 16335518310 SHA256 `8ec4c4cf0aaa597038b9ea4e5583fa478759f584b941a5b69b3f8ee177f2272e`, exact pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable qualification 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) both jobs PASS, including mandatory actual native header/profile probes, runtime/PE/PathFix/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499) outer 149577992 bytes SHA256 `020ebc4d04dd59ff27845d73f337d234d62e9c26f6594827712f65b5e7414543`, expires 2026-12-16 21:38:16 UTC. Inner ZIP 149577798 bytes SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16338376286) 19527 bytes SHA256 `89369968ed55c529791d2ebaa8ad1eaaca767e24e6a2411af121b244cc13b774`, expires 2027-03-09 21:31:09 UTC. Verified CI logs and API metadata; no independent binary download or physical GPU execution. [Test15 rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470).

Use the newest complete package, not raw engine or research archives. Extract the entire ZIP including hip/ and sibling .kpack/, select hip in existing Unsloth Studio; preserve original engine independently. No operator script/SDK/install. Same model/head/KV/settings and existing procedure below; no actual requantization, experimental Top-K default off. Corrected offline benchmark client 122 tests PASS. No intermediate operator test requested. Prior versions in the following historical instructions are superseded by Test16 for the newest-candidate run.

---

# Latest complete real-system candidate: Test15

[Complete Test15 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470) — CI PASS, physical GPU NOT_RUN. [Test14 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553). No intermediate test requested while Test16 cumulative native compile pending. When an operator test is explicitly requested, use the same procedure below but the newest complete candidate in STATUS; preserve original backend and exact model/settings. Never use raw engine or research ZIP. Extract complete package with hip and sibling .kpack.

---

# Current real-system candidate

**Latest complete portable remains [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, native/portable CI PASS; expiry 2026-12-16 20:24:05 UTC. [Exact Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md); [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). Actual GPU, Unsloth stability and 200K throughput NOT_RUN. No intermediate operator test requested.

Test15 and Test16 remain unqualified for delivery at this checkpoint. Keep the prior complete candidate and original backend; use newest complete candidate when specifically requested, not raw engine or research archives. No change to ordinary test procedure.

---

# Consolidated real-system test — current candidate

**Latest complete portable: [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, both native and portable CI PASS, 35 actual native synthetic header probes, exact PathFix/runtime/PE/ZIP gates. Native run 48380175313, engine source 40864cdff352c15a3df479fbf05ed9bd9d60e668, exact pin 4f7f26b79db681edc561eecb083f235588019238. Outer ZIP 149512253 bytes SHA256 `dddfeaafcbdae11d77d6976ded609e858fbe320370ec1e6d54b0c4ab6ee25aef`, expires 2026-12-16 20:24:05 UTC. Inner ZIP 149512059 bytes SHA256 `4e6afe1888844e665919f412b9a2a3738c8ffff3e46ab974d267f33edddb7f2b`. [Full archived Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md). [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). No real GPU results or independent download.

No intermediate test requested while cumulative Test15 pending. When requested, use the same procedure below but select the latest verified complete candidate from STATUS, not raw engine or research ZIP. Preserve original installed backend and exact model/settings; independent fallback. No model quantization change.

---

Historical Test13 procedure:

# Konsolidierter Echtsystemtest — Test13

**Status: native Windows/HIP- und Portable-CI vollständig bestanden; echter Strix-Halo-/Unsloth-Test steht aus.** Test13 ist ein Diagnosekandidat, kein stabiler Produktionsrelease.

## 1. Bereitstellung

- [Test13 herunterladen](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735); äußeres Actions-ZIP, darin vollständiges Qwen4-Rulith_Portable_gfx1151_Test13.zip. Verfügbar bis 16.12.2026 19:07 MEZ (18:07:37 UTC). Innere ZIP-Datei 149501556 Bytes, SHA-256 e25e8354e7bf8f8550587c52e7cb48116351ef0746411af396b40c294caf4555. [Exakte Herkunft, äußere Prüfsumme, Audit](STATUS.md).
- Beide ZIP-Ebenen vollständig in einen **neuen** Ordner entpacken. hip/ und .kpack/ müssen nebeneinander liegen; vorhandenes Backend und Modell unverändert lassen. In Unsloth Studio hip als Custom Backend wählen. Keine Installation, kein SDK, keine Python-/PowerShell-Skripte, keine alten DLLs kopieren.
- [Test12 als unabhängig gepackter Vergleich/Rückfallstand](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973) ist optional, nicht vor Test13 erforderlich. Test02-PathFix bzw. bisher funktionierendes Backend weiterhin behalten. Keine Zwischentests erbeten.

## 2. Qwen4 — normaler Test

Unsloth Qwen4-35B-A3B Q8_0, vorhandener kompatibler MTP-Head bzw. gewählte vorhandene Konfiguration, bisherige Sampling-/KV-/Loader-/Offload-Einstellungen unverändert. Ziel 262144 Kontextfenster, kein stilles Umstellen von Modell, Quantisierung, Draft-Cap oder Sampling. Zunächst eine kurze normale Coding-Anfrage, dann typisches Coding mit wachsendem oder vorhandenem langem Kontext, möglichst bis etwa 200.000 tatsächlich belegt. Falls nötig die bestehenden Einstellungen/Head-Version im Testbericht nennen, nicht erraten.

- Normaler Text plausibel, kein Absturz oder Hänger, kein auffälliger Qualitäts-/Cache-Rückschritt.
- Tatsächlich belegter Kontext (nicht nur eingestelltes Fenster), sichtbarer Output-Durchsatz, Prefill bei neuem Prompt und Wiederverwendung des Cache beobachten.
- Bei langen Arbeitsläufen normale Logs erhalten; besonders Bereich um 200K. Ein einzelner subjektiver t/s-Wert ohne Kontext, Ausgabeumfang und Einstellungen ist keine kontrollierte Leistungsmessung.
- Goal: >=50 Output-t/s bei ungefähr 200K tatsächlich belegtem Kontext, 60–80 erwünscht. Ein normaler Lauf liefert Beobachtung, kontrollierter Benchmark folgt bei Bedarf.

## 3. Flash-Next — Kompatibilitätsprüfung

Gleiche bislang verwendete Flash-Next Variante (EXL3 oder verfügbares Standard-GGUF/Mixed), Projektor und Einstellungen. Text, dann Bild im normalen Betrieb; nach Möglichkeit bisherige lange Bild-Anfrage (vorheriger Fehler um ca. 70K Promptposition) reproduzieren. Test13 soll beide Modellfamilien unterstützen; echter Flash-Next Langkontext-Vision-Fall bleibt offen. Kein Modellwechsel als stiller Workaround. Bei Fehler zum bisherigen Backend zurückkehren, vollständigen Logabschnitt sichern. PathFix ist in beiden neuen ZIPs enthalten; lokale Katalogprüfung ist nicht gleich erfolgreicher Bildlauf.

## 4. Für die spätere Auswertung

Normale Unsloth-/llama-server-Logs reichen zunächst; keine zusätzliche Einstellung nötig. Log möglichst vom Start des betreffenden Servers bis Request-Ende oder Fehler behalten, separat pro Modell/Prozess. Zur privaten Analyse übergeben, nicht in das öffentliche Repository kopieren; sensible Pfade, Prompts und Code können im Original stehen. Zusätzlich kurz Modellvariante, gewählten Drafter, Context/Batch/KV/Sampling (soweit bekannt), auffällige Geschwindigkeit/Fehler und Zeitpunkt nennen. Keine speziellen Skripte oder manuelle Logs erzeugen.

Entwicklerauswertung (nicht durch Operator):

- Q4R_ROCBLAS_PATH local=1, Q4R_PERF_AUTO, Q4R_MOE_DEFAULTS, Q4R_RUNTIME_DEFAULTS, Q4R_QSA_PAIR_DEFAULT, Q4R_PROFILE, ggf. Q4R_SPEC_NORMALIZED; Headerprofil/CLI-Auswahl sind Konfiguration, nicht automatisch echte Kernel-Aktivierung.
- Q4R_QSA_PAIR_DECODE, Q4R_QSA_WAVE32_DECODE, PLE-/Q8-/MoE-/MTP-Dispatch, adaptive Marker; bei QSA Pair tatsächliche Blockkey-Anzahl und Query-Breite. Nicht aus Kontextlänge ableiten.
- Q4R_REQUEST, Q4R_DECODE_PROGRESS, Q4R_SERVER_WINDOW: gewichteter Prefill/Decode, Akzeptanz, Cache, Klon/Restore-Zähler, Kontextendbereiche. CPU-Zeitanteile sind keine GPU-Kernelzeiten. Fault triage: konkrete Marker und Signaturen, keine automatische Ursachenzuschreibung.
- Falls echte GPU-Parität oder isolierte Performance untersucht werden muss, separate kontrollierte Phase (8K/200K, gleiche exakte Modell-/Head-/Input-/Output-/Settings-Identität, mehrere Wiederholungen, Vergleich auf derselben Engine, Check-Modus getrennt von Throughput). Siehe BENCHMARK_PROTOCOL.md. Keine GPU-Behauptung aus CI oder Host-Modellen.

## 5. Freigabestatus

Native Quellcode-/HIP- und Paketqualifikation PASS (inkl. tatsächlichem MTP/DFlash Header-Probe), 30 portable Host-Fixtures je Plattform, 97 Benchmark-/Diagnose-Clienttests. Der Ersttest darf Test13 als kumulativen Kandidaten nutzen. Physische GPU-Parität, reale Qwen4-200K-Leistung, Flash-Next-Langbild-Replay und mehrstündige Stabilität sind noch nicht nachgewiesen. Keine stabile Freigabe, keine behauptete Beschleunigung. Neue Kernels erst anhand tatsächlicher Engpassdaten weiter optimieren; bei konkretem Fehler gezielt korrigieren.
