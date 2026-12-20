# Test39 · Was TLAR, Annul und Crucible für Nano und Muse bringen können

20. Dezember 2026 · [Status](STATUS.md) · [Test39](TEST39.md) · [Gerätebasis und erste Versuche](TEST39_PREFILL.md) · [Architekturanalyse](TEST35_ARCHITECTURE_AUDIT.md)

**Empfehlung für die nächste Runde.** Nano hat für 1.000 bis 2.000 neue Eingabetoken pro Sekunde die besseren Voraussetzungen. Dort zuerst die breiten linearen Projektionen und die Gruppierung der Experten messen, parallel den kleineren rekurrenten Zustand prüfen. Bei Muse zuerst ermitteln, wie dicht die echten Q4_K-Matrizen an die Rechengrenze kommen. Für kurze Folgefragen ist ein Treffer im Präfixcache bei beiden Modellen weiterhin am wertvollsten. TLAR betrifft die Ausgabe.

Der Stand ist eine Untersuchung mit drei reproduzierbaren Offline-Prüfungen. Server, Profile, Quantisierung, Sampling und Test39-ZIP bleiben unverändert. **NOT_RUN** für Test39 mit den beiden Originalmodellen auf der 8060S. Alle fremden Durchsätze sind Angaben der jeweiligen Projekte.

## Was die veröffentlichten Zahlen tatsächlich messen

| Quelle und Modell | Eingabe | Gemeldeter Prefill in tok/s | Bedeutung für uns |
| --- | ---: | ---: | --- |
| [Test38](TEST38_RESULTS.md) · Nano MXFP4 | 23.288 | 331,22 | Zwei kalte Anfragen, Windows HIP. |
| [Annul · Nano](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/docs/MISTRAL5-NANO-CATALYST-AQL-BENCHMARKS.md) | 2.048 / 5.120 / 32.768 | 881,47 / 923,72 / 822,08 | FP16-KV, HTTP, MXFP4 mit MTP. |
| Annul · Nano, nächste Variante | dieselben | 941,44 / 949,25 / 858,39 | TQ4-KV mit weiteren Änderungen. Bei 32k +4,4 %, KV-Band 418,50 → 129,94 MiB. Kein isolierter Effekt des KV-Formats. |
| [Gufochonk](https://github.com/boomskats/gufochonk/blob/928944dd158fa3ca5ac26203b2d3d8476f117d53/README.md) · Nano | 30.641 | 596,8 | HIP, Q8 und MXFP4. Die 326,4 der dortigen Vulkan-Referenz enthalten auch andere dichte Gewichte. |
| [Crucible v0.46.2](https://github.com/jaedync/crucible-strix-halo/blob/523823bbfb975a3badf9662d914d406808259220/CHANGELOG.md#L201-L209) · Nano | 2k / 16k | 1.213,0 → 1.691,0 / 1.097,4 → 1.504,0 | Fünf alternierende Paare auf der 8060S. Gemeinsames Kernelpaket, +39,4 % und +37,1 %. |
| [Crucible v0.50.0](https://github.com/jaedync/crucible-strix-halo/blob/523823bbfb975a3badf9662d914d406808259220/README.md) · Nano | 16k | 2.515 | [Gemischte 4,41 Bit je Gewicht](https://github.com/jaedync/crucible-strix-halo/blob/523823bbfb975a3badf9662d914d406808259220/docs/NEMOCHONK_DESIGN.md), unter anderem Q4/Q5/Q6 zur Ladezeit. Kein Vergleich mit unveränderten Rulith-Gewichten. |
| Test38 · Muse Original INT4 mit DFlash-2 | 11.335–16.124 | 413,93 | Drei kalte Anfragen. Mögliche parallele Last bleibt enthalten. |
| [Annul · Muse](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/docs/MUSE-GLIMMER-15-BENCHMARKS.md) | 2.048 / 5.120 / 32.768 | 364,91 / 357,92 / 332,93 | Interner Benchmark mit MXFP4 und Q8_0 für Embedding und Ausgabekopf. Bei 2.048 zuvor 337,74. Die Tabelle belegt keine identische DFlash-Konfiguration. |
| [Annul · Inkling 2 Mini](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/docs/STRIX-HALO-CATALYST-AQL-BENCHMARKS.md) | 32,9k | 3.075 | Anderes Modell und Gewichtsformat. Für Nano und Muse kein Messpunkt. |

Annul betreibt diese AMD-Pfade auf Linux über Catalyst-AQL direkt am Kernel-Treiber mit offline kompilierten GPU-Kernels. Den Linux-Unterbau müssen wir für Windows HIP nicht übernehmen. Die Verfahren im Graphen, die Reihenfolge der Datenzugriffe und die Arbeitsaufteilung sind nützlich. Test38 misst fertige Anfragen mit `cached=0`. Prozessstart, Zeit bis zum ersten sichtbaren Text, interne Blockzeiten, wiederverwendeter Kontext und mehrere gleichzeitige Streams sind getrennte Größen.

## Nano · Welche Arbeit sich wirklich lohnt

### 1. Die unscheinbaren Projektionen mitmessen

Für die [tatsächlichen Matrixformen](https://github.com/jaedync/crucible-strix-halo/blob/523823bbfb975a3badf9662d914d406808259220/docs/NEMOCHONK_DESIGN.md) ergibt die [Rechnung](../verification/analysis39/prefill_budget.py) **10,293 Milliarden äquivalente Operationen pro Position** in den ausgewählten Projektionen. Jede Multiplikation mit Addition zählt zweimal. Das Modell umfasst 32 GDP-Mischer, acht Attention-Mischer, vier dichte und 28 geroutete FFNs. Einzelne übersprungene letzte Zeilen sind vernachlässigt. Der Rechenumfang entspricht bei 1.000 bzw. 2.000 tok/s rund 10,3 bzw. 20,6 TOPS zuzüglich weiterer Arbeit.

| Gruppe | Anteil an den gezählten Projektionen |
| --- | ---: |
| Eingangs-, Steuer- und Ausgangsprojektionen der GDP-Schichten | 38,3 % |
| Geroutete W1/W2-Experten, zehn je Token | 34,2 % |
| Gemeinsame Experten, Router und Projektionen über 768 Kanäle | 17,1 % |
| Vier dichte FFNs | 5,9 % |
| DSA-Projektionen einschließlich Indexer | 4,5 % |

Die Anteile sind **keine Laufzeitanteile**. Rekurrenz, Faltung, Attention, Indexsuche, Aktivierungen, Residualströme, Ausgabekopf, Assistent und Datenbewegung kommen hinzu. Gerade die 38,3 % dürfen der Delta-Rekurrenz nicht als Zeitgewinn zugerechnet werden. Sechs Projektionen desselben normierten Eingangs (Q, K, V, Gate, Alpha, Beta) sind ein Kandidat für einmalige Aktivierungsaufbereitung. Vorher mit der GPU-Zeitleiste zählen, wie oft derselbe Eingang tatsächlich umgewandelt wird. Nur bei gleicher Skalierung, Rundung, Reihenfolge und Tensoransicht teilen. Die Ausgabeprojektion hat einen anderen Eingang.

**Quellenkonflikt.** Annuls Nano-Tabelle zählt 30 GDP, zehn DSA und 36 MoE, der KV-Text neun DSA. Der [Loader](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_gguf_loader.hpp#L271) erkennt GDP am Faltungstensor. Die [Test38-Formen](TEST39_PREFILL.md) zeigen 32 GDN-Aufrufe, acht Attention-Knoten und 56 Expertenprodukte. Deshalb die geladenen Tensorformen prüfen und keine externen Schichtzahlen in einen Dispatcher übernehmen.

### 2. N5 in zwei getrennten Schritten testen

Crucibles interessanterer Vorher-nachher-Test ist v0.46.2 mit gepackten Aktivierungen, gruppierten W2-Zeilen, Wave32-Reduktion und parallelem, in FP32 geordnetem GDP-Scan. Der [spätere Sprung](https://github.com/jaedync/crucible-strix-halo/blob/523823bbfb975a3badf9662d914d406808259220/CHANGELOG.md#L190-L199) enthält geänderte Gewichtspräzision. Annuls [Überlappung der MoE-Abkürzung](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_engine.hpp#L2812-L2819) greift nur bei `M <= 7`. Für große Prompts sind dort der [breitere Q8-Pfad](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_engine.hpp#L2659) und die [gebündelten Experten](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_engine.hpp#L3767) relevant.

**Neue Kontrollbedingung für N5.** Der [reguläre Planer](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cu#L190-L235) wählt auf RDNA3.5 nach mittlerer Zeilenzahl und zulässiger Kachelbreite. Der [kompakte Planer](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh) hat eigene Stufen. Bei 2.048 Token und 512 Experten ist der Mittelwert 40. Regulär kommt bei passenden [Konfigurationen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq-config-rdna3-5.cuh) J=48 infrage, kompakt J=64. Bei 1.024 sind es 32 und 48. Ein direkter Vergleich verändert unter Umständen zwei Dinge zugleich.

| Promptblock | Zeilen je Experte im Mittel | J=16 | J=32 | J=48 | J=64 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 512 | 10 | 60,9 % | 31,3 % | 20,8 % | 15,6 % |
| 1.024 | 20 | 70,0 % | 62,2 % | 41,7 % | 31,3 % |
| 2.048 | 40 | 84,0 % | 66,2 % | 76,4 % | 62,5 % |
| 4.096 | 80 | 91,4 % | 83,4 % | 81,9 % | 63,7 % |

Synthetische Belegung der **nichtleeren** Kacheln. Unter unabhängiger gleichmäßiger Auswahl von zehn verschiedenen Experten pro Token gilt je Experte `X ~ Binomial(N, 10/512)`. Die Tabelle berechnet `E[X] / E[J × ceil(X/J)]`. Reale Routen können stark konzentriert sein. Leere Arbeitsgruppen, Ladeaufwand, Höhe, Registerdruck und Wiederverwendung sind nicht enthalten. Eine schmale Kachel kann bei besserer Belegung langsamer sein.

1. **N5a** mit denselben Zeilen und zunächst derselben gültigen Breite auf beiden Seiten vergleichen. Dann erst die Breite separat variieren. Die bestehende [Quellprobe](../verification/analysis39/compact39.py) lässt erzwungene Breiten bewusst außen vor. Eine neue Probe muss Planung, Auffüllspeicher, Deskriptoren und Ausführung gemeinsam prüfen. Je Richtung die echte Breite, Histogramme der Zeilenzahl, leere Blöcke, belegte Kacheln und Zeit protokollieren. 4.096 bleibt eine spätere Speicherprobe außerhalb von N5.
2. **N5b** erst danach. Das Routing einmal sortieren, Expertengrenzen weiterreichen und bei identischer Reihenfolge die Aktivierungen bis nach W2 gruppiert lassen. [Rulith](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cu#L290-L315) quantisiert bei gemeinsamem W1-Eingang bereits einmal je Token. `ids_src1` ist dann eine inverse Zuordnung. Für W2 braucht man eine andere Richtung. Nur bewiesen gemeinsame Daten wiederverwenden, die Polsterung von `ids_dst` und Deskriptoren an die jeweilige Breite binden. Vor dem gewichteten Zusammenführen die originale Top-10-Reihenfolge wiederherstellen. Kein Zurücklesen der Routen zur CPU.

### 3. N6 mit einem kleineren Zustand und weniger Ausgaben

[Unser Graph](https://github.com/Griggelor/Qwen4-Rulith/blob/98f553ca59947b8c5631ac310d7b9402d9d1a833/research/test33/nemochonk.cpp#L363-L409) bildet drei Updates pro Token ab. Er setzt Q vor dem letzten Update auf null, führt den Zerfall nur beim ersten Schritt aus, füllt die 64 V-Kanäle auf 128 auf und verwendet anschließend die ersten 64 Werte jeder dritten Ausgabe. Der [WY-Pfad](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gated_delta_net.cu#L665-L678) kann bei einer Sequenz auf gfx1151 bereits WMMA einsetzen. [Seine Implementierung](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gdn-wy.cuh#L93-L143) verwendet acht Wave32-Gruppen je Kopf und [schreibt die einzelnen Schritte](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gdn-wy.cuh#L231-L261). Das ist die relevante Vergleichsbasis, wenn `FORK_GDN_WY` tatsächlich greift.

Annul [trennt beim Prefill](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_engine.hpp#L2893-L2895) ab 32 Zeilen unter weiteren Bedingungen [Faltung und Normierung](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_kernels.hpp#L3193) von der [Rekurrenz](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/nemochonk_aql_kernels.hpp#L3309-L3330). Vier Arbeitsgruppen je Kopf bearbeiten unabhängig je 16 Wertkanäle, insgesamt 96 Gruppen bei 24 Köpfen. Annul nutzt dabei auch FP16-Zwischenwerte. Das ist eine eigene Präzisionsentscheidung.

| Logische Größe bei 2.048 Token | Quadratisch, drei Ausgaben | Rechteckig, eine Ausgabe |
| --- | ---: | ---: |
| FP32-Ausgabetensor je Schicht | 72 MiB | 12 MiB |
| Reiner FP32-Zustand, 32 Schichten | 48 MiB | 24 MiB |

Pro Schicht sind es rechnerisch 60 MiB weniger Ausgabewerte. Über alle 32 Schichten ergeben sich 1.920 MiB weniger logische Schreibmenge pro Block. Das ist weder gleichzeitig belegter Speicher noch gemessener DRAM-Verkehr. Beim Beibehalten der bisherigen Zustandsgrenze bleiben 48 MiB reserviert.

**CPU-Prüfung PASS.** Die [unabhängige Referenz](../verification/analysis39/gdp_reference.cpp) vergleicht den quadratischen und den rechteckigen seriellen FP32-Ablauf mit identischer Reihenfolge je Spalte. Nichtleerer Anfangszustand in den genutzten Spalten, sonst null. Eingaben nach der Faltung, ein Kopf, Bandbreiten 16 und 32, Fortsetzung nach bis zu elf Token. Bei 1, 5, 6, 15, 16, 17, 31, 32, 33, 127 und 2.048 Token stimmen alle genutzten Ausgaben und der aktive Endzustand bitgenau überein. Die ungenutzten Spalten bleiben null. Das prüft die Zerlegung. Es prüft weder die Rundung des WMMA-Verfahrens noch die Cacheintegration.

**Nächster Versuch.** Zuerst eine Version mit unveränderter äußerer Zustandsform. Innen 64 aktive Spalten, Vergleich von 2 × 32 und 4 × 16 je Kopf. Alle drei Updates seriell lassen. Bei einer WY-Variante beachten, dass eine 16er-Kachel mitten in einer Dreiergruppe endet. Allein weniger Ausgaben zu schreiben spart die übrigen WMMA-Operationen noch nicht. Mehr Gruppen können die gemeinsame Berechnung der Dreiecksmatrix vervielfachen. Daher die geordnete FP32-Variante gegen das bestehende WY und eine spezialisierte WY-Variante messen. Die Testmatrix umfasst Blockgrenzen, ungerade Reste, Folgeprompt, Zustandskopie, Zurücksetzen und MTP-Rollback. Bei Schnappschüssen, mehreren Sequenzen oder unbekannten Formen zunächst den bisherigen Pfad behalten.

## Muse · Wie dicht liegen 1.000 tok/s an der Rechengrenze?

Grundlage sind [Muse-Graph](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/muse-glimmer.cpp), [Muse-Konfiguration](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/docs/MUSE-GLIMMER-15-BENCHMARKS.md), [AMD-Gerätedaten](https://www.amd.com/en/products/processors/laptop/ryzen-pro/ai-max-pro-300-series/amd-ryzen-ai-max-plus-pro-395.html), [AMD-Matrixrechner](https://github.com/ROCm/amd_matrix_instruction_calculator/blob/2ef9189/matrix_calculator.py#L2301-L2434) und die [Zuordnung zur 8060S](https://1bit.gg/hrx.html). Das Rechenmodell unterstellt 20 WGP, 1.024 FP16- bzw. IU8-Operationen je WGP und Takt und maximal 2,9 GHz. Das ergibt **59,392 TOPS** für diese dichten Matrixpfade. Der tatsächlich anliegende Takt ist zu messen.

- Die 52 vollständigen Schichten ergeben `2 × 52 × 6656 × (3 × 19968 + 3 × 4096 + 512)` oder **50,327 Milliarden** lineare Operationen je Token. Einzelne übersprungene Zeilen im letzten Block sind hier nicht abgezogen.
- Für QK und PV kommen pro zulässigem Positionspaar `4 × 32 × 128` Operationen hinzu. Angenommen sind 13 volle und 39 Schichten mit Fenster 2.048, inklusive aktueller Position. Die [Rechnung](../verification/analysis39/prefill_budget.py) zählt nur kausal sichtbare Paare und keine aufgefüllten Blöcke.
- Die Rechnung idealisiert Entpacken, Skalen, Normalisierung, Softmax, Speicherverkehr, Leerlauf, Ausgabekopf und DFlash als kostenlos. Sie beschreibt ein Szenario ohne Änderung der dichten Rechenarbeit. Sie ist keine allgemeine Obergrenze für jedes denkbare Verfahren.

| Kalte Eingabe | Projektionen plus QK/PV in GOp/Token | Ideal bei 2,9 GHz in tok/s | Anteil der Spitze für 1.000 tok/s |
| ---: | ---: | ---: | ---: |
| 2.048 | 51,200 | 1.160 | 86,2 % |
| 11.335 | 52,725 | 1.126 | 88,8 % |
| 16.124 | 53,270 | 1.115 | 89,7 % |
| 32.768 | 55,085 | 1.078 | 92,7 % |

Bei 2,5 GHz wären es für 16.124 Token idealisiert 961 tok/s. Für 2.000 wären bei 2,9 GHz rund 179 % der angesetzten Leistung nötig. Die Bezeichnung INT4 der Datei gibt keine INT4×INT4-Ausführung vor. Beim [Q4_K-Pfad mit Q8_1-Aktivierungen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cuh) ist eine Seite acht Bit breit. Die Zerlegung in zwei Vierbitprodukte kostet zwei Matrixoperationen. Eine echte Verringerung der Aktivierungspräzision bedürfte einer separaten Qualitätsentscheidung. Keine neue Quantisierungsvariante in diesem Versuch.

1. **G5 mit Zeitbudget.** Die [bestehende Quellprobe](../verification/analysis39/dense39.py) für beide FFN-Formen getrennt ausführen. Für 2.048 Zeilen stehen bei 1.000 tok/s insgesamt 2.048 ms zur Verfügung, im Mittel 39,38 ms je Schicht. Verbrauchen die 156 vollständigen FFN-Matrixprodukte allein im Mittel mehr als 13,13 ms, liegt die 1.000er-Marke bei diesem Arbeitsumfang bereits außer Reichweite. Den tatsächlich gekürzten letzten Block separat berücksichtigen. Keine Hochrechnung aus einer einzelnen schnellsten Matrix.
2. **Gate, Up und Rückprojektion.** Vorher die tatsächlich aktiven [Fusionen](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/ggml-cuda.cu#L7078-L7124) sowie Anzahl der Eingangsquantisierungen messen. Bei zwei separaten großen Produkten dieselbe normalisierte Eingabe einmal aufbereiten und Gate/Up gemeinsam planen. [Annuls SwiGLU mit direktem Q8-Ausgang](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/muse_aql_kernels.hpp#L5075) ist dafür interessant. Ein Zwischenfeld mit 2.048 × 19.968 FP32-Werten belegt 156 MiB. Nur dann direkt für Down packen, wenn Blockformat, Skalen, Clamping und Rundung exakt zum vorhandenen Konsumenten passen. Im Einzelvergleich Registerdruck, Speicherlast und Zeit erfassen.
3. **Restarbeit.** [Annuls Kombination aus Residualaddition, Normierung und DFlash-Abgriff](https://github.com/Kith-Precision-Services/annul/blob/c3af43e7a841ffc25be75bd8d13c285240596592/keel/include/kps/keel/muse_aql_kernels.hpp#L582) spart separate Schritte. Vor einem Nachbau prüfen, welcher Zwischentensor bei Muse abgegriffen wird und ob er genau dieselbe Präzision behält. Die in Test38 sichtbare lange erste Wartezeit umfasst die Zielrechnung. Als Kopiermessung wäre sie irreführend.
4. **Fenster prüfen.** [Rulith begrenzt den SWA-Cache](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-kv-cache-iswa.cpp#L73-L104) üblicherweise bereits auf Fenster plus Teilcharge. Es wäre falsch, 39 voll quadratische Schichten als Einsparung zu verbuchen. Erst tatsächliche K/V-Blöcke und vollständig maskierte Bereiche erfassen. Nur ganze, nachweislich unsichtbare Kacheln auslassen. Ringumlauf, Positionsversatz und volle Schichten getrennt prüfen.

Für einen langen identischen Dokumentanfang ist Wiederverwendung schneller als erneute Berechnung. Einen stabilen gemeinsamen Anfang möglichst im selben Slot halten. Einen Treffer nur bei identischen Token, Modell, Adapter, Positionen, Kontext- und Medienzustand zulassen. Bei Nano gehören Faltungs- und GDP-Zustand dazu. Neue und wiederverwendete Token sowie Zeit bis zur ersten sichtbaren Ausgabe separat zählen. Ein schneller Folgeturn verbessert die Nutzererfahrung, aber nicht die kalte Vergleichsrate.

## TLAR · Was dem Chat-Lexikon noch fehlt

[Trajectory-Retrieval Speculative Decoding](https://arxiv.org/abs/2610.07350) sucht nur im bereits erzeugten Teil der aktuellen Antwort. Vier vorangehende Token bilden den Schlüssel, eine Abweichung ist erlaubt. Die vier folgenden historischen Token müssen bereits feststehen. Die Standardkonfiguration beginnt nach 512 erzeugten Token und steuert ein bis vier Kandidaten über frühere Verifikationsergebnisse. Der geglättete Wert sinkt auch in Pausen, mit Halbwertszeit 32, Mindestwert 0,05 und regelmäßigen Proben alle 32 Schritte. Der gemeinsame Kandidatenbaum entfernt doppelte Präfixe und wird vom Zielmodell geprüft.

In Tabelle 29 auf einer B200 mit einer Sequenz steigt Mistral 24B von 78,42 auf 78,58 tok/s mit TLAR zusätzlich zu SmallDraft (+0,2 %). Erst das budgetierte Paket aus STAND, TLAR und SmallDraft erreicht 81,64 (+4,1 %). Qwen3-8B erreicht in Tabelle 30 +5,8 % bzw. +8,3 %. Die Modelle, der Baum und die GPU unterscheiden sich von Nano/MTP und Muse/DFlash-2. Test39 wählt pro Runde eine Quelle. Ein Treffer kann eine noch bessere Primärvorhersage verdrängen.

### Eigener Versuch mit den bestehenden Quellen

Die [Offline-Probe](../verification/analysis39/tlar_probe.cpp) verwendet die beiden öffentlichen [Test38-Fälle](../verification/analysis38/sources.py) und zusätzlich TEST39_PREFILL mit TEST38_RESULTS und TEST39 als Vorgeschichte. Sie zerlegt Markdown in groß-/kleinschreibungssensitive Wörter und Satzzeichen. Das sind **keine Modelltoken**. Je Text liegen die ersten zwölf und die letzten drei Positionen außerhalb der Wertung. Der ältere Verlauf ist nur für die bestehende Kombination aus exakter Suche, Lexikon und Phrasen zugänglich. Die neue Suche sieht ausschließlich bereits feststehende Teile des aktuellen Textes und wird nur bei einem vollständigen Fehlschlag aller drei Quellen geprüft.

Nach mehr als 512 Einheiten bleiben 5.717 Testpositionen. Die bestehenden Quellen bieten an 417 Positionen einen Vorschlag, davon 322 mit richtigem Anfang. An den übrigen 5.300 Positionen vergleichen wir die folgenden **alternativen** Regeln, jeweils höchstens drei Folgeeinheiten. Die letzte Spalte summiert die Länge der lückenlos richtigen Präfixe. Sie lässt sich nicht in eingesparte Ausgabetoken umrechnen.

| Regel | Vorschläge | Erster Treffer | Quote | Richtige Präfixeinheiten |
| --- | ---: | ---: | ---: | ---: |
| Vier exakt, jüngste Stelle | 51 | 14 | 27,5 % | 25 |
| Höchstens eine Abweichung, jüngste Stelle | 654 | 138 | 21,1 % | 234 |
| Zusätzlich letzte Einheit identisch | 456 | 107 | 23,5 % | 185 |
| Zusätzlich mindestens zwei Stimmen für denselben Anfang | 70 | 25 | 35,7 % | 31 |

Bei der Abstimmung zählen bis zu vier verschiedene jüngste Fundstellen mit gleicher letzter Einheit. Die größte Gruppe gewinnt, bei Gleichstand die jüngste. Von den 25 richtigen Anfängen stammen 18 aus dem Implementierungstext, sechs aus der Anleitung und nur einer aus dem Prefill-Text. Vor bzw. bei 512 Einheiten traf die unbeschränkte tolerante Suche 42 von 141, die Abstimmung acht von 13. Diese kleine Stichprobe begründet keine allgemeine Schwelle. Die beiden Kontrollfälle über alle Längen reproduzieren die bisherigen 248/202 und 223/163 Vorschläge/Anfangstreffer. Die Offline-Probe verwendet eine lineare Rückwärtssuche, einen Verlauf bis 16.384 Einheiten, keinen Baum, keine adaptive Steuerung und kein Zeitmodell.

### Konsequenz für die nächste Implementierung

- Vorerst eine **stille Vergleichsspur** für beide Modelle. Sie läuft nur, wenn keine vorhandene Textquelle anbietet. Ein Sperrintervall nach einem verworfenen Angebot bleibt wirksam. Kein Zugriff auf fremde Anfragen, Systemtexte, verborgene Zustände oder unbestätigte Entwürfe. Kein persistentes Wörterbuch. Spezialtoken und Mediengrenzen trennen die Historie.
- Höchstens vier maskierte Schlüssel für Vierergruppen im begrenzten Ring halten. Die echte Abweichung an den Token-IDs prüfen und doppelte Fundstellen entfernen. Zuerst eine lineare Fortsetzung mit einem Token bei Übereinstimmung von zwei Fundstellen testen. Tiefere Vorschläge separat bewerten. Eine neue Datenstruktur nur anlegen, wenn tatsächlich abgefragt wird.
- Im Schatten dieselben feststehenden Ausgaben mit dem Vorschlag vergleichen. Getrennt nach Modell, Antwortlänge, Quelle und Tiefe Suchzeit inklusive Fehlversuchen, zusätzliche richtige Präfixe und Überschneidung mit MTP bzw. DFlash zählen. Keine Promptinhalte speichern. Erfolg nur dem Anbieter zurechnen, dessen Token bestätigt wurden. Eine stille Probe kann keine gesparte GPU-Zeit beweisen.
- Bei einem anschließenden gepaarten Versuch für einen vorgeschlagenen Token ist der grobe Mindestwert `p > r × (t_suche + t_prüfung) − 1`. Dabei ist `p` die Annahmewahrscheinlichkeit, `r` die gemessene Rate der sonst gewählten Quelle in Token/s und die Zeit in Sekunden pro Versuch inklusive anteiliger Fehlversuche und Zustandsarbeit. Die Formel setzt ein garantiert ausgegebenes Zieltoken plus höchstens einen Treffer voraus. Bei Abbruch, abweichendem Sampling oder gemeinsamem Baum separat rechnen. Die vorhandene Zeitsteuerung hat Vorrang. Keine Umgehung des Zielsamplers.

## Reihenfolge und Abnahme

| Stufe | Geplanter Vergleich | Entscheidung |
| --- | --- | --- |
| 0 | Ein Slot, Modell geladen, leerer Promptcache, gleiches Gewicht und Leistungsprofil. 2k, 16k und die bisherigen Originalgrößen. | Kalte Endzeit, GPU-Takt, Zeit je Phase, Spitzenspeicher, Logits und erste sichtbare Ausgabe. Warme Wiederholung und MinionOne-Last separat. |
| 1 · Nano | Test39 ohne und mit MMB, dann N5a mit gleicher Breite, W1 und W2 einzeln. | Nach eingesparten Sekunden priorisieren. Die Logmeldung für eine Option belegt keinen Kernelaufruf. |
| 2 · Nano | Gemeinsame Aktivierungsaufbereitung und N5b bei teuren Projektionen. N6 bei teurer Rekurrenz. | Erst einzeln, dann kombiniert. Bei teurer Zustandsübertragung die drei Residualströme aus N7 prüfen. |
| 1 · Muse | G5, anschließend integrierte Gate/Up- und SwiGLU-Variante nur bei nachgewiesenen Zwischenkosten. | Reale Zeit mit dem Budget abgleichen. Gesonderte Probe für Fenster und DFlash nur bei sichtbarer Restzeit. |
| Decode | Zusätzliche TLAR-Regel auswerten, während der normale Entwurf aktiv bleibt. | Erst bei messbarem Zusatznutzen als wählbare Quelle erproben. |

Je Variante fünf alternierende Kontrollpaare, Reihenfolge wechseln, Einzelergebnisse und Median der gepaarten Differenzen ausweisen. In der Zeitleiste überlappende GPU-Arbeit nur einmal gegen die Wandzeit rechnen. Bei ungeklärtem Logit-, Sampling-, Cache- oder Rollback-Unterschied keine Freigabe. Gemeinsame Änderungen auch auf Flash-Next und Qwen4 prüfen. Kein neuer Backend-Zweig.

## Reproduktion für die Entwicklung

Grundlage ist [Test39 vor dieser Untersuchung](https://github.com/Griggelor/Qwen4-Rulith/tree/98f553ca59947b8c5631ac310d7b9402d9d1a833). Für die Textprobe den zusammengesetzten Test39-Quellbaum als `ENGINE` angeben. Die anderen beiden Prüfungen brauchen keine Engine und keine Modelle.

```sh
python verification/analysis38/sources.py "$ENGINE" g++
python verification/analysis39/tlar_probe.py "$ENGINE" g++
g++ -std=c++17 -O2 -ffp-contract=off verification/analysis39/gdp_reference.cpp -o gdp_reference
./gdp_reference
python verification/analysis39/prefill_budget.py
python verification/analysis39/prefill_budget.py --ghz 2.5 16124
```

**PASS** auf dem Linux-Host mit Python 3.12.16 und GCC 14.2.0. Für die Textprobe wurden die benötigten Test39-Header und der Lookup-Abschnitt aus den gepinnten Quellen und den Projektpatches rekonstruiert. Beide C++-Prüfungen liefen zusätzlich mit UBSan. Die Paarzählung wurde gegen direkte Summation geprüft, die synthetischen Verteilungen auf Masse und Erwartungswert. **NOT_RUN** für eine neue Windows-Kompilierung, reale Tokenizer, GPU-Kernels, Leistungs-, Qualitäts- und Speichervergleiche. Diese Untersuchung liefert keinen neuen Build.
