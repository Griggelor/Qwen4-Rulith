# Test49 · optionale Nano-Positionsmaske

**Experiment in Test49.** `Q4R_NANO_MASK49=1` aktiviert den Versuch nur bei NEMOCHONK, kausaler Flash Attention, nicht-SWA-Cache, einem Textslot, einer Sequenz und einem vollständig auf einem CUDA-/ROCm-Gerät liegenden Modell. ALiBi, Training, Pipeline-Parallelität, gemischte Eingaben, negative Abfragepositionen und Tokens mit mehreren Sequenz-IDs fallen auf die dichte Maske zurück. `Q4R_PROFILE=0` und `Q4R_COMPAT45=1` sperren den Versuch. Muse bleibt auf seinem bisherigen Schalter. Standardmäßig ist der Versuch aus.

Die Eingabe enthält physische KV-Positionen und Abfragepositionen. Der vorhandene mask44-Operator expandiert sie zu F16. Die expandierte Maske wird vom Nano-Indexer und der Attention über denselben Hybrid-Eingang verwendet. Der Positionsleser berücksichtigt das Cache-Fenster (`kv_off`) und Sequenzzugehörigkeit. Graph-Reuse prüft Fenster, Dimensionen und aktuelle Eignung erneut. Ein reservierter Graph ohne konkrete Token-Eingabe fällt auf die dichte Variante zurück.

`Q4R_NANO_MASK49 source=graph` meldet Graphknoten und Bytegrößen, keinen ausgeführten Kernel. `Q4R_MASK44_LAUNCH` meldet den vorhandenen Backend-Aufruf, ist global und nicht Nano-spezifisch. Er allein belegt deshalb keine Zuordnung zu einem Nano-Graphen. Bei K KV-Zellen und T Abfragen fallen 4 × (K + T) Bytes Positionseingabe und weiterhin 2 × K × T Bytes expandierte Maske an.

Die integrierte C++17-Syntaxprüfung ist bestanden. Der bestehende CPU-Test des Maskenoperators bestätigt die F16-Bitmuster bei Lücken und variierter Positionsreihenfolge. Der tatsächliche Aufruf für Nano auf HIP, die Parität bei Reuse und KV-Verschiebungen und der Arbeitssatz bleiben zu prüfen. Den aktuellen Bauzustand zeigt die [Chronik](STATUS.md).
