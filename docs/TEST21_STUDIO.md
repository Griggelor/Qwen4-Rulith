# Test21 · Qwen4 Q8_0 · Strix Halo

[Measured baseline](TEST20_STUDIO.md)

## Chronology

- 2026-12-13 · Test20 measured. Target width 3 dispatched and checked, at least 12544 score strips compared without a reported mismatch. Reference 33.36 tokens/s, fresh 32.94. Round latency lower, overall throughput gain unproven. Keep the reference. Investigate target key reuse and proposal alignment independently.

- 2026-12-13 · [Target cache](../research/test21_cache) and independent proposal compiled into one experimental source, default OFF. Host planner tests PASS including 400 randomized transactions. Preflight uses actual compact metadata and global writes, full rebuild on layout change or over eight dirty records. Explicit scheduler fence before commit, diagnostic full F16 read-back on all ten target indexer layers. CPU GGML, native build, model parity, quality and timing pending. No new MoE default.
