# Nano · Sparse Attention auf der Radeon 8060S

20. Dezember 2026 · [Roadmap](ROADMAP.md) · [Nano-Absturz und Residualpfad](TEST44_ANALYSE.md) · [CPU-Prüfung](../verification/analysis44/sparse.py)

**Entscheidung.** Die Weitergabe der Top-k-Grenze und den AMD-Kernel gemeinsam als isolierte Variante für lange Kontexte prüfen. Die bestehende Auswahl für kurze Verifikationsrunden als Vergleich erhalten. Die Zahl 2.048 bezeichnet hier die Obergrenze für ausgewählte KV-Positionen je Abfrage im untersuchten Nano-Fall. Sie ist unabhängig von der [Test43-Begrenzung der Batchgröße](TEST43_MEMORY.md).

## Was in den drei Quellständen fehlt oder vorhanden ist

| Stand | Geprüfte Eigenschaft | Konsequenz für die Portierung |
| --- | --- | --- |
| [llama.cpp #35176](https://github.com/ggml-org/llama.cpp/pull/35176), offen, [Stand 8874766a](https://github.com/ggml-org/llama.cpp/commit/8874766a40dc6cb2f4a28335419fae83ec15d404) | Bei eigener Nano-Maske die modellabhängige Grenze `indexer_top_k` als `n_kv_max` weiterreichen. In diesem Graphen gleichzeitig `kv_rows` weglassen. Ohne eigene Maske bleibt die Grenze null. | Den Parameter nur für einen nachweislich begrenzten Satz sichtbarer Positionen setzen. Die Signaturen unterscheiden sich von Rulith. |
| [llama.cpp #30370](https://github.com/ggml-org/llama.cpp/pull/30370) und [#32741](https://github.com/ggml-org/llama.cpp/pull/32741) | Eingegliedert am 29. November und 18. Dezember. Der zweite Beitrag optimiert die Maskenverdichtung und erweitert die Auswahl auf RDNA. [gfx1151 liegt im RDNA3.5-Zweig](https://github.com/ggml-org/llama.cpp/blob/e922afc6eaafefa3aafe1ef5a806643171b46841/ggml/src/ggml-cuda/common.cuh#L74-L92). | Verwendeten AMD-Code samt Abhängigkeiten und Tests isolieren. Die veröffentlichten Messungen decken unsere Konfiguration nicht ab. |
| [Rulith 0.10.0 Nano](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/models/nemochonk.cpp#L430-L487) | Nano legt die Top-k-Maske an. [Der Aufruf](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/src/llama-graph.cpp#L3397-L3400) übergibt null. [Die generische Verdichtung](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/fattn.cu#L110-L156) ist dort auf HIP nicht verfügbar. | Der Graph-Patch allein reicht nicht. Rulith besitzt zusätzlich einen eigenen [direkten Gather](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/ggml/src/ggml-cuda/fattn.cu#L788-L823). Dessen Schnittstelle und die Flash-QSA-Pfade schützen. |
| Qwen4-Rulith bis Test43 | [Test34](../research/test34/nano.patch) verwendet Top-k-IDs und tatsächliche Sichtbarkeit für kurze F16-Anfragen. [Test36](../research/test36/engine.patch) verlangt ungeteilte Abfragen. Große Score-Matrizen werden in Streifen berechnet. | Die bestehende Obergrenze von sechs Abfragen betrifft den kompakten Gather. Die Streifen begrenzen den Zwischenspeicher und beschleunigen die Attention nicht zwangsläufig. Der optionale fusionierte Gather ist separat zu messen. |

Der Autor von #35176 meldet für 100K auf vier Tesla P40 etwa 226 → 404 Token/s im Prefill und 16,5 → 27,7–33,9 Token/s im Decode. Er nutzte dafür zusätzlich einen lokalen Patch für den P40-Kernel. Diese externen Zahlen belegen keinen isolierten Gewinn des Graph-Patches auf AMD.

## Was lokal geprüft wurde

Der [Test](../verification/analysis44/README.md) extrahiert die [AMD-Auswahlfunktion](https://github.com/ggml-org/llama.cpp/blob/e922afc6eaafefa3aafe1ef5a806643171b46841/ggml/src/ggml-cuda/fattn.cu#L359-L401) aus der Basis von #35176 und die beiden lokalen Größenprüfungen. Mit synthetischen Tensorbeschreibungen, 14 KV-Größen und 13 Abfragebreiten bestanden **182 Kombinationen**. Die AMD-Funktion akzeptierte 121, die lokale Größenprüfung 39. Das Raster enthält auch rein synthetische Formen. Aus diesen Anzahlen folgt keine erwartete Trefferquote oder Beschleunigung.

Bei einer passenden Maske, ohne Bias, Softcap oder zusätzliche Zeilenliste und mit Top-k 2.048 gilt im geprüften RDNA3-Zweig Folgendes.

| KV-Zellen | Auswahlregel im geprüften AMD-Code |
| --- | --- |
| unter 4.096 | Keine Verdichtung |
| 4.096 bis unter 8.192 | Anzahl Abfragen × 2.048 darf höchstens viermal der KV-Zahl entsprechen |
| ab 8.192 | Diese einzelne Größenprüfung lässt auch breite Prefill-Blöcke zu |

Der Test prüft ebenfalls die Ablehnung bei fehlender Maske, Grenze null oder gesetzter Zeilenliste. [Weitere Auswahlregeln](https://github.com/ggml-org/llama.cpp/blob/e922afc6eaafefa3aafe1ef5a806643171b46841/ggml/src/ggml-cuda/fattn.cu#L1123-L1134) und [kompilierte Varianten](https://github.com/ggml-org/llama.cpp/blob/e922afc6eaafefa3aafe1ef5a806643171b46841/ggml/src/ggml-cuda/fattn-tile.cuh#L435-L444) entscheiden über die reale Ausführung. Insbesondere kann quantisierter KV-Speicher eine Umwandlung zu F16 erfordern. Wegen [früherer Abweichungen mit Q8_0](TEST34.md#decode-and-verification) bleibt der neue Versuch zunächst auf F16 beschränkt. Keine automatische Änderung des KV-Typs.

## Versuchsfolge auf gfx1151

1. **Kontrollen** · Rulith 0.10.0 mit unverändertem Nano-Pfad sowie den vorhandenen kompakten Gather mit denselben Gewichten testen. Getrennt erfassen, ob Ziel, MTP oder ein reiner Cache-Schreibvorgang läuft.
2. **AMD-Pfad** · Graph und HIP-Unterstützung zusammen portieren. Die tatsächliche Top-k-Breite aus den Modellparametern lesen. Fälle ohne Auswahl, gepolsterte Zellen und Abfragen mit weniger als K sichtbaren Positionen gegen die dichte Referenz prüfen. Das Weiterreichen einer Obergrenze darf die Positionen nicht auf die letzten K Tokens beschränken.
3. **Direkter Vergleich** · Die vorhandenen Top-k-IDs versuchsweise auch für größere Abfrageblöcke nutzen. Das könnte den Umweg über eine dichte Maske und erneute Verdichtung sparen. Sichtbarkeit pro Abfrage erhalten. Die Berechnung der Indexer-Scores über den bisherigen Kontext bleibt eine eigene Kostenstelle.
4. **Messpunkte** · Unterhalb und oberhalb der Auswahlgrenzen sowie bei 32K, 100K und 200K belegt testen. Decode mit 1–6 Zeilen und Prefill mit 512, 2.048 und größeren expliziten Batches unterscheiden. Indexer, Top-k, Maske, Gather, KV-Konvertierung, Attention, Speicher und Gesamtzeit erfassen. Den tatsächlich gestarteten Kernel protokollieren.
5. **Freigabe** · Sichtbarkeit, ausgewählte Positionen, Logits, lange Suchaufgaben, Rollback und Modellfortsetzung prüfen. Den Versuch bei Abweichungen isolieren. Die Untersuchung des Nano-Absturzes bei großen Batches bleibt unabhängig. Für Muse ergibt sich aus #35176 kein direkter Pfad. Flash Next behält sein separates QSA-Verfahren.
