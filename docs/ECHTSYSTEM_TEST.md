# Test15 completed checkpoint — 2026-12-09

**Test15 native and complete portable CI PASS (2026-12-09); physical GPU/Unsloth NOT_RUN.** Native [48398084144](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48398084144), exact source 38b0a22cf6434a599fc24c894cd193a1d8febb4a, engine 16334812479 SHA256 `ab6dbd91279bb267b2e3eb46b0a702693d17ae016b6bb6319d8e73d7fcc88404`, exact pin 081b1f2cac28c5b5feffc3c0a980de60cdeb7f68. [Portable qualification 48406419169](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169) both jobs PASS, mandatory PathFix/dependency/PE/native header probe/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470) outer 149529839 bytes SHA256 `ff1ce88315e3df8e1a08568b71434db239125b4cd4882f52bb6bb8ff1f3c3104`, expires 2026-12-16 21:14:42 UTC. Inner ZIP 149529645 bytes SHA256 `fabbda61444003f60d1578335a54a00f5496a5a7f6e0880e2e8ad54a4ca5db31`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16335963753) 19524 bytes SHA256 `146e5da9da6bc75a9145ee749049f29063d8697c023bab240bedb6a051d8c3a9`, expires 2027-03-09 21:12:22 UTC. CI logs/API verified; no independent binary download or physical GPU execution. [Test14 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553).

Subsequent development: [Test16](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties). No intermediate operator test requested. Keep this complete candidate and earlier fallbacks independently selectable; no actual model quantization change. For real-system test use Test15 instead of the earlier version mentioned below. Prior checkpoints are historical and superseded where they say native/portable pending.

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
