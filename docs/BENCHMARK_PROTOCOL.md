# Benchmark and acceptance protocol

Use the same model file hashes, effective request sampling, prompt/template, context size, KV types, offload, slots and output budget for A/B. Baseline A is the currently installed engine; B is the independently reproduced build. Distinguish their revisions.

Primary model for all comparisons and release acceptance: Unsloth Qwen4-35B-A3B Q8_0 GGUF. Pin actual local model revision and file hashes before comparing. Record whether the integrated MTP head or a compatible sidecar is used and its identity. Do not mix weight quantization with KV quantization; record both separately. No EXL3 requirement.

First compare this exact Q8_0 model at 8K and 200K actual occupied tokens, MTP off and fixed 1/2 drafts, at 262144 window and one slot. Then 17K, 32K, 64K, 128K, 170K and 226K; at least three repeats of key cases, warmup and median/spread. Preserve known direct-read loader flags (--load-mode none --lazy-mode on-direct) if verified in concrete build help. Record prompt tokens after template, generated tokens and effective sampling. Measure prefill, TTFT, decode and total task time separately.

Instrument QSA/indexer projection, scoring, top-k, gather, attention, draft, verify, rollback, MoE, PLE, GDN and launch/sync. Log dispatch and fallback reasons, cache types, shapes, batch, streams. Measure with and without profiling. Keep instrumentation optional.

Correctness: compare selected indices, causal masking, padding, quantized KV, rollback, cache restore, greedy output and sampling verification; test retrieval and actual coding/tool tasks, not just repeated tokens. No silent context reduction or quantization changes. Test prefix reuse with exact unchanged prefix and correct invalidation after edits, direct server before Unsloth. Record CPU/GPU memory and file I/O.

Gates: build + packaging; measured bottleneck; QSA correctness and speed; updated MTP correctness and net speed; actual Unsloth integration and multi-hour stability. Target >=50 t/s at ~200K on Q8_0; 60–80 desired, feasibility not yet measured. Never substitute lower precision weights to pass this gate. Flash-Next regression and rollback must remain supported.

Dedicated local matrix runner and opt-in existing-flag experiments: see [benchmark guide](../benchmarks/README.md). Schema-2 baseline restores the pinned Rulith launcher HIP/QSA gates, no decode Q6K twins. Then no-gather, no-mtp-qsa, no-indexshare, and threshold-1 vs threshold-128 with IndexShare disabled. Earlier schema-1 launch config is not equivalent. No performance inference from flags alone.

Cache smoke: benchmarks/cache_smoke.py exercises same prompt, append and interior edit on dedicated slot 0, checking cache bounds and cold-vs-warm greedy output hashes. Start at 8K then 200K, MTP off/fixed1/fixed2. Correctness mismatch requires review; legitimate checkpoint reprocessing is distinguished from stale reuse. Not a substitute for real Unsloth integration or sampled rollback tests.

Official Dec 7 MTP update: additional fixed3/fixed4 sweep after first measurements; explicit head-only A/B with same target bytes and engine/phase/cap, see benchmarks/README.md. Never use external B200 short-context results as gfx1151 acceptance.

## Cumulative Test10/11 qualification

Use one occupied context per fast-path qualification process; require actual native dispatch marker for each claimed optimization, not only an enabled environment flag or header profile. Q4R_PERF_AUTO and Q4R_MOE_DEFAULTS report configuration only. Compare exact native check phases separately from speed; graphs disabled where required, no check/profiling timings included. Q8 reuse/narrow/fused and QSA checks require native comparison evidence; compact MMQ additionally needs greedy end-to-end output parity (no per-kernel bitwise check). Descriptor scan check compares all descriptors including padding. Flash-Next standard GGUF/mixed/EXL3 separately with actual expert tensor types, same projector/model for A/B, short text/vision and long-prefix image >=72K and 200K to cover rocBLAS regression. No automatic dual or NPU; dualadaptive is one proposer per cycle, greedy only. Actual GPU parity and performance remain NOT_RUN for cumulative candidates.

Test11 uses explicit `auto-profile-moe` and `auto-profile-moe-check` phases, not the historical Test10 profile phases. These require the new exact MoE default marker and one occupied context in runner and comparator. Actual scan/compact activation remains a separate workload-specific gate; no profile-only claim that all fast paths executed.
