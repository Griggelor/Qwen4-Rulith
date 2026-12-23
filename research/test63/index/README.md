# Test63: Nano-Indexer

Der experimentelle HIP-Pfad packt vier Köpfe und bis zu vier Token in eine 16×16-WMMA-Kachel. `apply.py` exportiert `apply(root: pathlib.Path)` und patcht ausschließlich `ggml/src/ggml-cuda/lightning-indexer.cu` des angepinnten Engines `rulith-dev/llama.cpp@e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944`. Die Anker müssen eindeutig sein; mehrfaches Anwenden und abweichender Quelltext werden abgewiesen. `packed63.cuh` muss neben `apply.py` liegen. Diese Hilfen dokumentieren den isolierten Entwurf. Die Auslieferung wird ausschließlich über [engine.patch](../engine.patch) aufgebaut.

Der Pfad ist standardmäßig aus. Er verlangt gleichzeitig `Q4R_NANO_INDEX63=1`, einen vom Nano-Graphen gesetzten Ausgabenamen mit Präfix `q4r63_nano_index`, gfx1151/RDNA3.5 und die bestehenden Indexer-Guards einschließlich F16/F32-Keys, vier Köpfen und Dimension 128 sowie T=1–4. Die integrierte Nano-Modellimplementierung setzt den Namen bei passender Geometrie und aktiver Anforderung. T=5/16 und alle übrigen Fälle behalten den bisherigen Dispatch. Die Auswahl der Top-k und das Sampling bleiben unverändert.

`q4r63_nano_index_launch_count()` gibt einen atomaren Prozesszähler für erfolgreich eingereihte neue Kernelstarts aus. Bei Graph-Capture zählt er die Aufzeichnung, nicht Replay-Ausführungen; für Replay ist externe Tracing-Instrumentierung nötig. Ein Zählerstand alleine belegt keine GPU-Ausführung oder Korrektheit.

CPU-Prüfung: `python verification/test63/index/test_index63.py`. Sie prüft insbesondere die originale Float-Bitabbildung, getrennte lokale Top-k-Mengen und den exakten Merge für zwei/vier/acht Bereiche, die Lane-Zuordnung und Patchanker. Die Top-k-Sequenz der parallelen Radix ist für größere Werte nicht allgemein stabil; der Test beweist die Menge, nicht diese Sequenz oder Attention-Parität. Verdeckte Slots werden wie im Original nicht eigenmächtig aus der Auswahl entfernt.

- **PASS:** CPU-Prüfung und Anwenden auf die angepinnte Originaldatei; Guard für wiederholtes Anwenden geprüft.
- **PASS** für den [Windows-HIP-Bau und die CPU-Kontrollen](../../../verification/test63/README.md). [Statischer Codebefund](../../../verification/analysis63/INDEX_ISA.md) mit 8 statt 32 WMMA-Fundstellen und höherer F16-Registerzahl.
- **NOT_RUN** für den echten GPU-Differenztest für F16/F32, Streams, Lücken und Masken, dreifacher Referenzlauf, Ergebnisreihenfolge, Attention und nächste Logits, Zeiten und Graph-Replay.
- **NOT_RUN:** I2-GPU-Implementierung; deren Sequenzvertrag ist noch ungeklärt. Der CPU-Mengenvergleich ist kein Ersatz dafür.

Keine Freigabe zur automatischen Aktivierung ohne diese Nachweise.
