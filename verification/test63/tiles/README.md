# I1 · CPU-Differenztest

`python verification/test63/tiles/test_i1.py` (Python 3 und NumPy erforderlich). Zwei Tests vergleichen die Vierkopf-Referenz und die gepackte Wave32-Zuordnung einschließlich Head-Reduktion und Maskenaddition bitweise unter demselben skalaren FP32-Akkumulationsmodell. Abgedeckt sind F16/F32-Keys, zwei bzw. drei Streams, geteilte und getrennte Masken, T=1–4, Löcher, vollständig maskierte Tails, Kachelenden 1/15/16/17/63/64/65/79, Null, Half-Rundungsgrenze und 65504. Gepaddete NumPy-Sichten prüfen die logische Indizierung.

**PASS:** 2 CPU-Tests. **NOT_RUN:** HIP-Build, tatsächliche WMMA-Rundungsreihenfolge und -Instruktionen, GPU-Byte-Strides, Graph-Replay, mehrfache GPU-Streams, Top-k/Attention und Performanz. Der CPU-Test bildet eine gemeinsame, explizite FP32-Akkumulation ab; er beweist keine Bitgleichheit von Hardware-WMMA oder Compiler-FMA. Der ursprüngliche Prune54-Zweig ist hier nicht aktiviert, wie beim gepackten Dispatch vorgesehen.
