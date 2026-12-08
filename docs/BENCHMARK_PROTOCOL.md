# Benchmark and acceptance protocol

Use the same model file hashes, effective request sampling, prompt/template, context size, KV types, offload, slots and output budget for A/B. Baseline A is the currently installed engine; B is the independently reproduced build. Distinguish their revisions.

First compare Qwen4 GGUF at 8K and 200K actual occupied tokens, MTP off and fixed 1/2 drafts, at 262144 window and one slot. Then 17K, 32K, 64K, 128K, 170K and 226K; at least three repeats of key cases, warmup and median/spread. Preserve known direct-read loader flags (--load-mode none --lazy-mode on-direct) if verified in concrete build help. Record prompt tokens after template, generated tokens and effective sampling. Measure prefill, TTFT, decode and total task time separately.

Instrument QSA/indexer projection, scoring, top-k, gather, attention, draft, verify, rollback, MoE, PLE, GDN and launch/sync. Log dispatch and fallback reasons, cache types, shapes, batch, streams. Measure with and without profiling. Keep instrumentation optional.

Correctness: compare selected indices, causal masking, padding, quantized KV, rollback, cache restore, greedy output and sampling verification; test retrieval and actual coding/tool tasks, not just repeated tokens. No silent context reduction or quantization changes. Test prefix reuse with exact unchanged prefix and correct invalidation after edits, direct server before Unsloth. Record CPU/GPU memory and file I/O.

Gates: build + packaging; measured bottleneck; QSA correctness and speed; updated MTP correctness and net speed; EXL3 format/roundtrip and speed; actual Unsloth integration and multi-hour stability. Target >=50 t/s at ~200K; 60–80 desired, not yet measured. Flash-Next regression and rollback must remain supported.
