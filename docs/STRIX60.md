# Strix Halo · Recherche und Versuchsplan für Test60

**22.12.2026** · [Roadmap](ROADMAP.md) · [Test59 im Feld](FIELD59.md) · [Langer Nano-Lauf](AGENT59.md) · [Messverfahren](BENCHMARK_PROTOCOL.md)

**Empfehlung für die nächste Runde.** Bei Nano den vorhandenen direkten KV-Zugriff im langen Kontext erreichbar machen und die Auswahl der Draft-Länge nach realen Kosten prüfen. Bei Flash Next den Start mit MTP gegen den bisherigen Wechsel zwischen beiden Draftern messen. Bei Muse zuerst exakte Kopien bei Dateiänderungen untersuchen. Die neun abgelehnten Anfragen erhalten einen eigenen Funktionstest.

[Ausgangsbasis](../research/test44/source-lock.json) ist die Rulith-Engine `e71cd5c66` mit unseren nachfolgenden Änderungen bis [Test59](https://github.com/Griggelor/Qwen4-Rulith/tree/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23). Der geprüfte [Rulith-Zweig](https://github.com/rulith-dev/llama.cpp/commits/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/) endet beim gleichen Engine-Stand. Die breiten Muse-Prefills ab 512 Zeilen aus [b4d394af](https://github.com/rulith-dev/llama.cpp/commit/b4d394af562473a288824be1b3c0113eac6f197d) gehören bereits zu dieser Basis. Eine erneute Übernahme entfällt. Alle unten genannten Fremdwerte stammen von den jeweiligen Projekten. Keine fremden Quellen importiert, keine Änderung an Engine, Modellen, Sampling, Cacheformat, Installation oder Paket.

## 1 · Lokaler Befund bei Nano

### Wo der vorhandene Planer an seine Grenze stößt

Das [Test54-Verfahren](PREFILL54.md) liegt auch im [Test59-Inventar](../research/test59/expected.json). Zwei unabhängige Bedingungen sind relevant.

1. Im Langlauf war der Projektor geladen. Die automatischen Profile 53 und 54 waren aus. `Q4R_NANO38 enabled=0` und `Q4R_NANO36 bound=0 learn=0` passen zur festen MTP-Breite. Die Protokolle zeigen 86 Zielgraphen mit mindestens 512 Zeilen und `compact=0 fused=0`, bis zu 256 MiB in `score_max_bytes`. Das sind Graphangaben. Ob ein bestimmter HIP-Kernel tatsächlich ausgeführt wurde, muss separat gemessen werden.
2. Selbst bei aktivierter Option begrenzt `prefill54::plan` die direkten Gather-Streifen auf maximal 32 und die berücksichtigten Zwischendaten auf 64 MiB je Streifen. Bei der realen Geometrie mit 16 Query-Köpfen, Top-k 2.048 und einer Kopfbreite von 256 kostet jede Zeile rechnerisch `8 × cells + 65.536` Bytes. Eine volle Gruppe mit 2.048 Zeilen braucht mindestens 64 Zeilen je Streifen. Das passt bis genau 122.880 Cacheplätze. Danach fällt diese Form auf das vorherige Verfahren zurück. Bei den Folgeanfragen 2 bis 8 sind 13 volle 2.048er-Zielblöcke oberhalb dieser Präfixlänge protokolliert. Die genaue physische Zellzahl je Schicht muss der neue Marker liefern.

**PASS für den isolierten CPU-Test.** Den unveränderten Inhalt von `src/prefill54.h` aus dem [Patch](../research/test54/engine.patch) extrahiert und über 723 Bytes und SHA-256 `1f227de80c792ed7d3d4b22a502eaefb66829911ed1755a56430bcd8ef5aae1f` gegen Test59 geprüft. Mit C++17, GCC und UBSan für jede ganze Zellzahl von 4.096 bis 262.144 und jede der vier Blockgrößen den Originalplaner gegen die Grenzformel geprüft. Alle 1.032.196 Fälle bestanden, einschließlich der Obergrenzen für Streifen und Speicher. Bei 512, 1.024, 1.536 und 2.048 Zeilen liegt die letzte zulässige Zellzahl innerhalb der Testreihe bei 262.144, 253.952, 166.570 bzw. 122.880. 512 Zeilen wurden nur bis zum Testende geprüft.

| Cacheplätze | 512 Zeilen | 1.024 Zeilen | 1.536 Zeilen | 2.048 Zeilen |
| ---: | ---: | ---: | ---: | ---: |
| 65.536 | 5 | 10 | 14 | 19 |
| 122.880 | 8 | 16 | 24 | 32 |
| 122.881 | 11 | 22 | 32 | Rückfall |
| 131.072 | 11 | 22 | 32 | Rückfall |
| 163.840 | 11 | 22 | 32 | Rückfall |
| 172.032 | 16 | 32 | Rückfall | Rückfall |
| 187.392 | 16 | 32 | Rückfall | Rückfall |
| 262.144 | 32 | Rückfall | Rückfall | Rückfall |

Tabellenwerte sind benötigte Streifen für den jeweiligen Block. Das 64-MiB-Limit umfasst weder alle Backend-Arbeitsbereiche noch das dauerhafte KV. Freigabe und Geschwindigkeit auf der GPU sind **NOT_RUN**. Die Analyse beweist keine alleinige Ursache der gemessenen Verlangsamung.

### Geplanter Vergleich

- Dasselbe Textpräfix ohne Projektor, mit geladenem Projektor ohne Bild und mit echter Bildhistorie verarbeiten. Bei Medienzusätzen die echte Positionsfolge, Sichtbarkeitsmasken und Bildgrenzen beibehalten. In beiden Nano-Protokollen meldet der Vision-Warmstart `IM2COL` für F32 als nicht unterstützt. Den tatsächlichen Gerätewechsel und seine Zeit bei einem echten Bild prüfen. Für die zwölf bildfreien Nachträge fehlt ein Hinweis auf erneute Bildarbeit.
- Zuerst 2.048 mit identischem Profil vergleichen. Dann den direkten Pfad je Blockgröße ein- und ausschalten. 1.024 und 512 als erste Kontrollen, 1.536 zusätzlich an der ersten Grenze. Kandidat für die Automatik ist die größte **gemessen günstige** zulässige Größe je tatsächlicher Zellzahl. Explizite Obergrenzen respektieren. Bis zur Abnahme bleibt die bisherige Auswahl erhalten.
- Ganze Blöcke kleiner zu machen kann die Expertensortierung und den Durchsatz der übrigen Schichten verschlechtern. Deshalb als getrennten Entwurf nur die Attention in zulässige Teilgruppen zerlegen. Keine globale Erhöhung der Reserven. Ohne gültigen Plan, bei Formabweichung oder fehlender Backend-Unterstützung auf den bestehenden Pfad zurückgehen. Den [gemeinsamen Expertenpfad](EXPERT54.md) separat ausweisen.
- Je Messpunkt geplante und echte Zeilen, physische Zellen, Streifen, Auswahl- oder Rückfallgrund, tatsächlichen Kernelstart, Zeit für Indexer, Top-k, Attention, Experten, GDP, Zielwartezeit und Nachführung erfassen. Asynchrone Messungen und synchronisierte Diagnose trennen. Logits, Auswahl-IDs, Masken, Bildpositionen, Cache nach Rücknahme sowie den nächsten Turn gegen die Referenz prüfen.

## 2 · Was andere Engines zeigen

### hipEngine · Nano auf derselben GPU-Familie

[Release 0.10.1](https://github.com/shisa-ai/hipEngine/releases/tag/v0.10.1) und [Rohmessung](https://github.com/shisa-ai/hipEngine/blob/v0.10.1/benchmarks/results/2026-12-21-nemochonk-gfx1151-release.json) vom 21.12. melden auf gfx1151 bei 512 Eingaben und 129 Ausgaben einen Prefill-Anstieg von 897,2 auf 1.378,3 t/s und Decode von 27,8 auf 44,6 t/s. Im [separaten Test](https://github.com/shisa-ai/hipEngine/blob/v0.10.1/benchmarks/results/2026-12-21-nemochonk-gfx1151-bench.json) stehen 2.363,9 t/s bei 16.384 Eingaben und 61,9 t/s für den kurzen adaptiven MTP-Versuch mit 24 Ausgaben. Aussagekräftiger für den Decode ist die [Serverreihe](https://github.com/shisa-ai/hipEngine/blob/1fb993bca17b1583a15c043b01be16d454677437/docs/model-cards/MODEL-NEMOCHONK.md) über neun Prompts mit Kontextlimit 8.192. Dieselben 1.529 Ausgabe-IDs ergaben 44,16 t/s direkt und 53,47 t/s mit MTP. Der [Qualitätsvergleich](https://github.com/shisa-ai/hipEngine/blob/v0.10.1/benchmarks/results/2026-12-21-nemochonk-quality-gate-v0101.json) misst den Abstand zur eigenen strikten Referenz. Die Ausgaben änderten sich gegenüber der älteren Version.

Linux, eigene Gewichtsaufbereitung aus Safetensors, andere Projektionen und FP8 im Indexer bzw. KV unterscheiden sich von unserem Windows-GGUF-Lauf mit F16-KV. Die Werte belegen Spielraum auf dieser Hardwarefamilie. Eine Hochrechnung auf 187k mit Bildern wäre unbegründet.

**Nutzbare Arbeit.** hipEngine kombiniert gruppierte MXFP4-Experten, blockweise Indexbewertung, Radix-Top-k, Sparse Attention und eine schnellere Verifikation. Unser Pfad sortiert Experten bereits. Die [nachfolgende W1-Änderung](https://github.com/shisa-ai/hipEngine/commit/856284b0d28983051c75be0c513be6b03721f094) trennt die erste Projektion mit 128 Threads von W2. Ein [entsprechender W2-Versuch](https://github.com/shisa-ai/hipEngine/commit/b32440dd1f5097e6fe7d15a82c9f757b24f74ec0) wurde verworfen. Die [128er-Attention-Kachel](https://github.com/shisa-ai/hipEngine/commit/da407ea24236679bf72e1ee99810b60fb1bb7b9a) ist ein weiterer Messkandidat. Diese Änderungen separat vom Release-Benchmark behandeln. Bei dominantem Expertenanteil zuerst W1 isolieren, bei dominanter Auswahl eine identische Top-k-Auswahl mit stabilen Gleichständen und begrenztem Zwischenspeicher prüfen. Keine pauschale Übernahme von 16k-Blöcken, Quantisierung oder geänderter Reduktionsreihenfolge.

### faf · Lange Eingaben und Werkzeugtext

Der [Strix-Vergleich](https://github.com/Cheblan/faf/blob/0655469b03ca12d5345182a1a4c05d6b420fc2fd/README.md) nennt für die 128k-Kategorie folgende Werte. Die verlinkten JSON-Dateien enthalten je drei warme Messungen mit einem Codekorpus. Der Zielwert beträgt jeweils 131.072 Tokens.

| Variante | Tatsächliche Tokens | Prefill, Mittelwert |
| --- | ---: | ---: |
| [Nano speedy-ht4](https://github.com/Cheblan/faf/blob/0655469b03ca12d5345182a1a4c05d6b420fc2fd/docs/benchmarks/2.1.0/mistral5-nano-speedy-ht4/benchmark_prefill_scaling.json) | 117.247 | 1.940,2 t/s |
| [Nano near-native](https://github.com/Cheblan/faf/blob/0655469b03ca12d5345182a1a4c05d6b420fc2fd/docs/benchmarks/2.1.0/mistral5-nano-near-native/benchmark_prefill_scaling.json) | 117.245 | 1.915,2 t/s |
| [Thinking-Cap Flash-Next](https://github.com/Cheblan/faf/blob/0655469b03ca12d5345182a1a4c05d6b420fc2fd/docs/benchmarks/2.1.0/thinking-cap-qwen3.8-fn/benchmark_prefill_scaling.json) | 123.835 | 1.856,8 t/s |

Arch Linux, eigenes Packformat, Q8-KV, 8.192er Blöcke, warmer Arbeitsspeicher, deaktivierter Promptcache und andere Eingaben. Das ist ein technisch interessanter Langkontextvergleich. Unsere Eingaben mit einem bzw. neun Bildern und das Windows-HIP-Paket bleiben eigenständige Messreihen.

**Direkt prüfbar** ist die [Wahl der Kopierlänge](https://github.com/Cheblan/faf/blob/0655469b03ca12d5345182a1a4c05d6b420fc2fd/serve/suffix_draft.hpp) nach erwarteten bestätigten Tokens pro Verifikationszeit. Für nummerierten Werkzeugtext nur in der Suchansicht eindeutig erkennbare Zeilennummern ausblenden. Originaltexte, Positionen, Sampler und die vom Zielmodell verifizierten Tokens bleiben maßgeblich. Eine zweite Variante nutzt die Übereinstimmung mit dem ersten ohnehin vorhandenen MTP-Vorschlag. Die Kosten einer zusätzlich erzwungenen MTP-Runde wären gegenzurechnen. Keine Kopien über Rollen-, Werkzeug- oder Bildgrenzen. [faf #149](https://github.com/Cheblan/faf/pull/149) dokumentiert einen Wechsel der Rechenwege bei 9 bis 16 Zeilen. Genau diese Übergänge benötigen bei uns eine eigene Paritätsprüfung.

### Muse Glimmer 1.5 · Enger Versuch für Dateiänderungen

Die [Muse-Experimente E14 bis E24](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/8c06dd01e9e1ddb32d46a93226816c7f84cbfc2d/docs/models/muse-glimmer-1.5-30b/EXPERIMENTS.md) auf Strix Halo nennen bei E24 für das Umbenennen eines Bezeichners im Quelltext mit DFlash2 und Sampling 192,5 → 216,2 t/s (+12,3 %). In der gemischten Suite mit E23 und E24 zusammen waren es nur +0,8 % beim Sampling und +1,3 % bei Greedy. Die [GGUF-Messung](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/8c06dd01e9e1ddb32d46a93226816c7f84cbfc2d/docs/models/muse-glimmer-1.5-30b/BENCHMARKS.md) ohne Drafter meldet für UD-Q4_K_XL 438,9 t/s Prefill bei 2.048 Tokens. Die Experimente verwenden überwiegend native INT4-Gewichte. Die hohen Kopierraten gelten für stark wiederholten Text.

Unser [Wörterbuch](TEST43_COPY.md) kennt lange 24-Token-Treffer und bei Muse bis zu sieben exakte Vorschläge bereits. In der ersten Test59-Muse-Antwort lieferten 40 Kopierrunden 117 von 144 bestätigten Vorschlägen und insgesamt 157 Ausgaben in 4,286 s (36,63 t/s). Fünf Runden erreichten sieben Vorschläge. Der zweite Auftrag hatte nur zwei Kopierrunden mit einem Treffer. Die Auswahl der Runden verzerrt einen direkten Geschwindigkeitsvergleich.

**Versuch** mit echten Dateidifferenzen, neuem Code, strukturierten Antworten und freier Prosa. Zuerst Länge und Kosten bis sieben messen. Im Beobachtungsmodus die Zahl längerer Treffer zählen. Nur bei genügend langen, eindeutigen Treffern die Kopiergrenze versuchsweise bis 15 öffnen. Davor Ausgabepuffer einschließlich Anker, Rücknahme, KV, Grammatik, Stopps, Teilannahme und Verifikation bis 16 Zeilen prüfen. Die neuronale DFlash2-Breite bleibt getrennt. Für längere Muse-Kontexte zusätzlich prüfen, ob lokale Attention bereits nur die benötigten KV-Abschnitte liest und ob mehrere Prüfzeilen dieselben K/V-Kacheln erneut laden. E14, E16 und E17 messen Teiloperationen.

### Flash Next und weitere Gegenprüfungen

- [Gufo #2290](https://github.com/gufo-org/gufo/pull/2290) wurde am 22.12. deutscher Zeit integriert. Bei Qwen4-35B-A3B stehen +8,47 % MTP im Hauptvergleich und +5,13 % bei weiteren Aufgaben. Bei Flash Next waren es 62,87 → 63,10 t/s (+0,35 %) im Greedy-Test mit anderen Gewichten. Einzelne Flash-Prefills verloren rund 2 bis 3 %. Daher bleibt der lokale Wechsel zwischen MTP und DFlash2 wichtiger. Die gemeldeten Auditfehler in beiden Vergleichsständen bleiben eine zusätzliche Einschränkung.
- [Gufo #2250](https://github.com/gufo-org/gufo/pull/2250) vermeidet eine volle Score-Matrix durch Kandidatenbildung, exakte Nachrechnung und abgesicherten Rückfall. Qwen4 erreichte bei 128k lediglich +0,6 %, bei 1M +32,4 % in Einzelmessungen. Flash Next wurde dort nicht gemessen. Keine Übernahme eines Schwellwerts oder einer Näherung in die Nano-Auswahl.
- [halo-box #376](https://github.com/halo-box/strix-llama.cpp/pull/376) nahm die gemeinsam verwendeten QSA-Eingaben wieder zurück. [llama.cpp #28195](https://github.com/ggml-org/llama.cpp/pull/28195) betrifft bestimmte RDNA3.5-MMQ-Formate. Vor einem Versuch mit unserem angepassten GGML sind Datentyp und reale Nutzung zu belegen. Kein allgemeiner Nachweis für EXL3 oder MXFP4.
- Gufo #2273, #2274 und #2277 bleiben gemäß [bisheriger Entscheidung](VRAM59.md) zurückgestellt. Keine erneute Integration oder Änderung des Test59-Pakets.

## 3 · Übernahmebedingungen

Pro Hypothese eine abschaltbare Änderung mit derselben Ausgangsversion. Erst CPU-Prüfungen und synthetische Grenzfälle, dann tatsächliche Ausführung und numerischer Vergleich auf Windows HIP. Sampling, Tokenisierung, Werkzeuge, Bildpositionen, vollständiger Kontext und Rücknahme bleiben erhalten. Für fremden Code vor jeder Übernahme Herkunft und Lizenz prüfen. Ein kürzerer Kernel allein begründet keine Freigabe. Die [Roadmap](ROADMAP.md) und das [Messprotokoll](BENCHMARK_PROTOCOL.md) legen die Reihenfolge und die Vergleichsgruppen fest.
