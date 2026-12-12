# Strix Halo und Qwen4 Q8_0 · Hardware-Recherche vom 12.12.2026

**Entscheidung** — Zuerst [Test18 im Echtsystem prüfen](ECHTSYSTEM_TEST.md). Nach dem Restore und dem Vergleich ohne MTP gegen internes MTP mit maximal zwei Vorschlägen hat MTP 3 die höchste Priorität für eine Zusatzmessung. MTP 4 testet eine mögliche Grenze im QSA-Pfad. Keine neue Voreinstellung, kein neuer Build. Für Test18 stehen physische GPU- und NPU-Messungen aus.

Diese Notiz ergänzt die [bisherige Analyse](PERFORMANCE_RESEARCH_2026-12-10.md), die [CPU/GPU/NPU-Roadmap](HETEROGENEOUS_ROADMAP.md) und den [Entwicklungsstand R1–R7](DEVELOPMENT_R1_R7.md). Ziel bleiben mindestens 50, idealerweise 60–80 tatsächlich ausgegebene Tokens/s bei etwa 200.000 belegten Tokens im Fenster von 262.144. Das entspricht 20,0 / 16,7 / 12,5 ms je Ausgabetoken. Bei 200 GB/s angenommener verfügbarer Bandbreite blieben 4,0 / 3,33 / 2,5 GB je Ausgabetoken. Die tatsächlich verfügbare Bandbreite ist offen.

## 1. Was der Vergleich auf derselben GPU zeigt

[Unabhängige Messreihe von sudoingX](https://github.com/sudoingX/qwen4-35b-mtp/blob/7c01d079a7039b3f9264794faafd8880a033b1b8/strix-halo/README.md) mit Ryzen AI Max+ 395, Radeon 8060S, 128 GB und Unsloth Qwen4-35B-A3B Q8_0. Die Werte sind externe Decode-Messungen in Tokens/s.

| Belegung bzw. Aufgabe | llama.cpp b13085, MTP 3 | Vulkan-Fork, MTP 3 | Vulkan-Fork, MTP 4 |
|---|---:|---:|---:|
| Kurzer Chat | 77,6 | 95,6 | 102,9 |
| 32.768 | 77,35 | 91,31 | 94,65 |
| 131.072 | 64,54 | 92,62 | 91,62 |
| 262.144 | 52,59 | 90,22 | 89,31 |
| 524.288 | 45,22 | 92,92 | 103,99 |
| 1.048.064 | 33,26 | 82,97 | 97,93 |

Linux, Vulkan/RADV, FP16-KV, festgelegter hoher GPU-Takt. Die Tiefenmessungen verwendeten ein Fenster von 1.048.576 Tokens, je eine Greedy-Fortsetzung von llama.cpp-Code mit 256 Ausgabetokens pro Tiefe. Im Fork begrenzen 32.768 Vokabulareinträge und 32K Aufmerksamkeit den Drafter, der teilweise Q4_0 verwendet. Das Zielmodell prüft die Vorschläge mit Q8_0. Bei MTP 3 stimmten die gespeicherten **letzten 160 Zeichen** der langen Antworten überein. Bei MTP 4 gab es Abweichungen bei 32K und 256K. Kurze Antworten schwankten zwischen Serverstarts. Die Tabelle belegt weder vollständige Tokenparität noch eine erreichbare Windows-HIP-Leistung. Insbesondere sind 90–100 t/s kein Abnahmeziel.

Der [separate Kurztest auf unverändertem llama.cpp](https://github.com/sudoingX/qwen4-35b-mtp/blob/7c01d079a7039b3f9264794faafd8880a033b1b8/sweeps/strix-halo.md) ergab im direkten Serverlauf ohne MTP 44,8 t/s und mit Limit 1 bis 5 jeweils 61,7 / 71,9 / 74,8 / 73,8 / 72,8 t/s. Jeweils Median aus drei Läufen nach Aufwärmen. Die Messreihen mit verschiedenen Startwegen getrennt auswerten. Die Ursache des Unterschieds bleibt offen.

## 2. Konkrete Grenze im Test18-Code

Der [Wave32-Pfad](../instrumentation/qsa_wave32_decode.json) lässt 2.048–65.536 Blockschlüssel und 1–8 Query-Zeilen zu. Zusätzlich müssen unter anderem Geräte-, Layout-, Varianten- und Sequenzbedingungen passen. Der darin liegende [Pair-Pfad](../instrumentation/qsa_pair_decode.json) verarbeitet pro Wave zwei Schlüssel und verlangt 8.192–65.536 Schlüssel sowie 1–4 Query-Zeilen.

| Eingestelltes Maximum | Zeilen bei vollständigem Verify mit einer zusätzlichen Zielzeile | Pair bei passender Schlüsselzahl grundsätzlich möglich |
|---|---:|---|
| Aus | 1 | Ja |
| 2 | 3 | Ja |
| 3 | 4 | Ja |
| 4 | 5 | Nein, bei verkürztem Verify erneut prüfen |
| 5–7 | 6–8 | Nein, bei verkürztem Verify erneut prüfen |

**Lokaler CPU-Test PASS.** Die beiden C++-Prädikate wurden gegen die Test18-Quellrevision `2445082d5d181e6f42ff2c6f2b5732c04a5415fc` abgeglichen, extrahiert und mit g++ im C++17-Modus ausgeführt. Für jede Breite 1–8 wurden die Schlüsselzahlen 2.048, 8.191, 8.192, 50.048, 65.536 und 65.537 geprüft. Bei den ersten zwei Zahlen war nur Wave32 zulässig, bei den nächsten drei zusätzlich Pair bis Breite 4, bei der letzten keines von beiden. Pair deaktiviert und Wave32 mit Sequenzmitgliedschaft wurden als Negativfälle geprüft. GPU-Ausführung und Geschwindigkeitsgewinn bleiben `NOT_RUN`.

Bei vier Tokens pro Block entsprechen 8K kompakter Text ungefähr 2.048 Schlüsseln. Ab etwa 32K kann Pair relevant werden. Tatsächliche Blockzahl, Padding, Vollfenster, Restore, tatsächlich erzeugte Drafts und Graphform entscheiden. Die [Test18-Marker](QSA_DIAGNOSTICS.md) für Auswahl, Matcher und Score-Dispatch nach Zielmodell und MTP trennen. Fehlende Marker erlauben keine Aussage über den ausgewählten Ersatzpfad. Rulith kann [beim passenden Decode-Matcher](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/ggml-cuda.cu#L5544-L5570) bereits aus dem Schlüsselcache rechnen. Den Vulkan-Gewinn durch vermiedene Kopien deshalb nicht doppelt ansetzen.

## 3. Rechnen nahe am Speicher

[AMD](https://www.amd.com/en/products/processors/desktops/ryzen/ryzen-ai-halo/ryzen-ai-max-plus-395.html) spezifiziert 16 Zen-5-Kerne, 40 RDNA-3.5-CUs, XDNA2 und LPDDR5X-8000 mit 256 GB/s theoretisch. Für eine Recheneinheit in den DRAM-Bänken wie bei [LPDDR5X-PIM](https://semiconductor.samsung.com/events/ocp-2026/) gibt es auf dieser Plattform keine dokumentierte Schnittstelle. CPU, GPU und NPU teilen die Speicherbandbreite. WMMA für ausreichend große Matrixblöcke, Integer-Dot, Wave32/DPP, Register und LDS sind die unmittelbar verfügbaren Mittel, Daten mehrfach zu verwenden. Ihre Auslastung auf dem Zielgerät ist unbekannt.

[Chips and Cheese](https://chipsandcheese.com/p/strix-halos-memory-subsystem-tackling) beobachtete 2 MiB GPU-L2, 32 MiB Speicher-Cache (MALL), knapp 1 TB/s bei cachefreundlichen Vulkan-Zugriffen und einen OpenCL-Pfad mit Host-Mapping ohne MALL-Nutzung. Der Cache lässt sich nicht als exklusiver Puffer reservieren. Die [HIP-Speicher-API](https://rocm.docs.amd.com/projects/HIP/en/latest/doxygen/html/group___memory.html) erlaubt direkten Zugriff auf geeigneten Hostspeicher. Die Cachewirkung unter Windows bleibt zu messen.

### Vorschlag für den MTP-Ausgabekopf

Zuerst am geladenen GGUF prüfen, welchen Kopf und Datentyp der Drafter tatsächlich verwendet. [Rulith](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/qwen4exp.cpp#L954-L990) kennt einen eigenen oder geteilten Kopf sowie einen optionalen Low-Rank-Vorfilter mit zusätzlichen Tensoren. Bei [2.048 Dimensionen und 248.320 Tokens](https://huggingface.co/Qwen/Qwen4-35B-A3B/blob/main/config.json) und unter der Annahme Q8_0 benötigt eine Zeile 2.048 × 34 / 32 = 2.176 Byte.

| Kandidaten | Vollständig gelesene Gewichte in MiB |
|---:|---:|
| 248.320 | 515,31 |
| 65.536 | 136 |
| 32.768 | 68 |
| 16.384 | 34 |
| 12.288 | 25,5 |
| 8.192 | 17 |
| 4.096 | 8,5 |

Bei 8.192 Kandidaten beträgt die Differenz rund 498 MiB je vollständigem Lesevorgang. Bei hypothetischen 200 GB/s entspräche das 2,61 ms reiner Übertragungszeit, vor Auswahl, Packen, Cache-Verdrängung und veränderter Akzeptanz. Das sind logische Datenmengen. Über den tatsächlichen DRAM-Verkehr oder den Gewinn pro Ausgabetoken entscheiden Messungen.

**Experiment** — Für den Drafter unveränderte Q8-Zeilen aus einer begrenzten, anfragebezogenen Kandidatenmenge auswählen. Häufige Tokens, aktuelle Bezeichner, jüngste Ausgaben und vorhandene Zielmodellkandidaten vergleichen. Eine feste Liste und den unveränderten Vollkopf als Kontrollen verwenden. Auswahl- und Aktualisierungszeit, Treffer bei seltenen Namen, tatsächlich akzeptierte Präfixlänge und komplette Zykluszeit messen. Bei Edit, Restore und Rollback den Zustand verwerfen oder korrekt zurücksetzen. Das Zielmodell prüft weiterhin über das volle Vokabular. Zunächst Greedy-Parität einschließlich Bonus-Token und Abbruch prüfen. Sampling, Grammatik und Tool-Aufrufe bleiben auf dem Referenzpfad, bis Verteilung, Korrektur und Zustandsübergänge geprüft sind. Verwandte Ansätze sind [DynaSpec](https://arxiv.org/abs/2510.13847) und [SpecVocab](https://arxiv.org/abs/2602.13836).

## 4. Reihenfolge der weiteren Versuche

Die Reihenfolge ist eine Arbeitshypothese. Ein beobachteter Fehler oder ein gemessener Engpass hat Vorrang.

| Rang | Versuch | Entscheidungskriterium |
|---:|---|---|
| 1 | Test18 mit MTP aus, 2, 3 und 4 vergleichen | Tatsächliche QSA-Geometrie, gleiche Ausgabe und Zeit je bestätigtem Token |
| 2 | Dynamische Kandidatenliste für den Drafter | Vorteil nach Auswahlkosten und abgelehnten Vorschlägen |
| 3 | MoE-Prefill in 8, 12, 16, 20 und 24 MiB großen Arbeitsmengen | Gate, Up, Aktivierung und Down zeitnah verarbeiten. Durchsatz und exakte Ausgabe vergleichen |
| 4 | [R6-Allokationen](../research/fabric_alloc/README.md) und [Cache-Test](../research/fabric_probe/README.md) | Geräte- und Host-Mapping mit identischen Zugriffen, Wiederverwendung und Verdrängung vergleichen |
| 5 | Graphen für häufige Breiten 1–5 wiederverwenden | CPU-Lücken, Graphneubau und erneute HIP-Aufzeichnung getrennt messen. Speicheradressen und Lebensdauer absichern |
| 6 | QSA-Eingangsdaten bei unverändertem Präfix inkrementell pflegen | Nur geänderte Blöcke nachführen. Bei Edit, Lücken, Bildpositionen, Restore oder Rollback vollständigen Referenzpfad verwenden |
| 7 | Pair auf Breiten 5–8 erweitern | Nur bei häufigen passenden Breiten. Registerbedarf, LDS, Speicherzugriffe und Parität gegen Wave32 messen |
| 8 | CPU und AVX-512 für Suffix-Suche, Bezeichner und PLE-Vorbereitung | Gegen vorhandene Vorabrufe und R5 vergleichen. Synchronisation und Bandbreitenkonkurrenz einrechnen |
| 9 | GPU und NPU für feste Prefill-Projektionen kombinieren | Getrennte Ausgabespalten mit identischer Q8-Arithmetik. Synchronisation, Stabilität und Zeit bis zur ersten Ausgabe prüfen |
| 10 | NPU während Decode für unabhängige Kandidatenvorbereitung | Nur weiterverfolgen, wenn Ergebnisse rechtzeitig vorliegen und der komplette Zyklus schneller wird |

**Messhinweise.** Die [aktive Blockschätzung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-memory-hybrid-idx.cpp#L2368-L2405) rundet im kompakten Fall auf 64 Blöcke. Bei vier Tokens je Block kann sich die Form ungefähr alle 256 Positionen ändern. [Graph-Wiederverwendung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-context.cpp#L1628-L1660) und [HIP Graphs](https://rocm.docs.amd.com/projects/HIP/en/docs-7.2.3/how-to/hip_runtime_api/hipgraph.html) getrennt betrachten. Bei 50.000 Blöcken umfassen die [potenziellen Metadatenfelder](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-memory-hybrid-idx.cpp#L1210-L1285) für Zellen, Positionen, Grenzen und Schlüsselzeilen grob 2 MB, sofern alle vorliegen. Die Schichten können sich Eingaben teilen. [Kopierkosten](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-memory-hybrid-idx.cpp#L1428-L1453) vor einer Änderung messen. Optional auf Entwicklerseite [Radeon GPU Profiler](https://gpuopen.com/rgp/) mit passender Treiberunterstützung verwenden. Profiling und Durchsatzläufe trennen.

**Externe Anhaltspunkte.** [Crucible v0.44.3](https://github.com/jaedync/crucible-strix-halo/blob/a174605dd6a142ed73d7da3a9ceadafe22c5afa7/CHANGELOG.md) meldet mit 24-MiB-Ringpuffer bei einem Code-Prefill 3.619,4 auf 3.700,0 t/s. [Gufo-Laguna](https://github.com/fewtarius/gufo-laguna/blob/442f251b3bddeaa80c72b680e5946e692f4c57d2/README.md) berichtet bei 8.192 Prompt-Tokens durch NPU-Unterstützung +9,5 % für Qwen3.6-35B-A3B, +28,2 % für Qwen3.8-27B und +17,3 % für Flash-Next. Andere Modelle und Rechenformate begrenzen die Übertragbarkeit. Der eigene [XDNA2-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48283477433) belegt die Kompilierung der Einzelkern- und 32-Tile-Prototypen. Vor parallelem Betrieb die Stabilität getrennt prüfen, auch wegen des [Linux-Fehlerberichts](https://github.com/ROCm/TheRock/issues/8709). Keine Treiber-, Takt- oder Firmwareänderungen und keine NPU-Abhängigkeit im portablen Test18.

Für jede spätere Übernahme gelten [Benchmarkprotokoll](BENCHMARK_PROTOCOL.md), identische Modell- und Laufzeitidentität, nachgewiesene Aktivierung, Ausgabe- und Cache-Korrektheit, Flash-Next-Regression und mehrstündiger Betrieb. Die erste Studio-Runde erfordert nur die üblichen privaten Logs.
