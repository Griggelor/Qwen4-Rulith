# Decode timing correction — pinned Rulith

Pinned upstream [server-common.h lines 491–508](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/server/server-common.h#L491-L508) explicitly excludes the first generated token (obtained from final prompt logits) from n_gen_steps(). [server-common.cpp lines 149–151](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/server/server-common.cpp#L149-L151) exposes predicted_n = n_gen, predicted_ms = t_gen_ms() and predicted_per_second = n_gen_tps(). Therefore decode_tps = (output_tokens - 1) * 1000 / predicted_ms, not output_tokens * 1000 / predicted_ms. At least two output tokens required for a throughput measurement. Client commit 5286a403 corrects direct and Flash-Next reports, aggregates and comparisons; raw legacy durations are recomputed, not trusted as stored rates. For old 512-token measurement the old absolute rate overstatement was about 0.196% relative to corrected rate; for short outputs much larger. Output token count still n; separate end-to-end output/sec includes prefill/request time. Where available validate server reported rate against pinned contract. Compare mode also validates actual raw speculative counters against stored summary. Existing numeric Q4R_REQUEST log metrics already excluded first token. No real speedup or native engine change.

---

# Test16 evidence and profiling

Run isolated topk-tie-scan and topk-tie-scan-check phases (single context per invocation, no dual proposer; check greedy and graph disable). Check requires at least one actual parallel tie branch, same per-width ordered index parity, and no mismatches. Timing candidate dispatch alone does not establish that the tie branch executed. Compare to the same-engine baseline, separately validate actual activation and speed. Dense early ties may regress. Experimental default remains off. Sanitized GPU_TIMELINE analysis reports weighted operation-class intervals; not production throughput, not per-kernel exclusive times, no actual context attribution. Use measured bottleneck data rather than assuming a source-level optimization is faster.

---

# Test15 short cached-suffix diagnostic

In addition to full cold-prefill and long decode, developer-only `benchmarks/flashnext_short_reuse.py` tests isolated Flash-Next cached 2–8-token suffix: one local AR server, no spec/mmproj, exact same engine/model/corpus/settings and prefix/tail token hashes, exact cache_n/prompt_n/total prompt, no short reuse during prefix warmup, expected kind/K/width dispatch. Reject cache misses/hybrid checkpoint extra processing, missing/mixed dispatch or changed greedy outputs. Check mode separate from timing. 110 benchmark unit tests PASS, actual device NOT_RUN. No operator script required. INT4 calibration/microbench is independent research, not Q8 acceptance.

---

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

## Test12 runtime and optimization qualification

Use distinct auto-profile-runtime and auto-profile-runtime-check, one occupied context, actual profile/MoE/runtime defaults, real final request and expected normalized explicit pure drafter marker. Earlier auto-profile variants reject Test12 default markers to avoid mislabelling. Isolated sampler-clone-skip requires actual skipped clone count, excludes off and dualadaptive; compare baseline with same binary, mode, seed, cache and context. Q8/Flash compact-tail phases require actual >=8192 batch marker matching grouped scan; compare same binary against respective compact-scan, use >=8192 batch AND ubatch. Check phases require matching actual tail + original descriptor parity markers, disabled graphs, greedy, no profiling or throughput promotion. Auto runtime check requires parity for observed check-capable paths, not all features activate in all workloads. Existing greedy-output hashes, cache/rollback tests and sampled verification separate. Runtime logs default on, no new GPU synchronization; compare with same logging setting, quantify overhead independently with Q4R_RUNTIME_LOG=0, avoid treating CPU categories as GPU kernel latency. See RUNTIME_DIAGNOSTICS.md.

## Test13 paired-key QSA qualification

Use distinct auto-profile-pair and auto-profile-pair-check phases for cumulative Test13; previous automatic phases reject new pair marker. Isolated qsa-pair-decode and qsa-pair-decode-check require actual pair dispatch and matching parent Wave32 evidence; compare against qsa-wave32-decode using the same Test13 binary and model, same context, sampler and fixed verifier width. One occupied context per experiment, include 200K; actual block-key count >=8192 and width <=4 needed, not inferred from requested tokens. Paired check mode requires exact matching observed query-width sets, original-v3 whole output byte comparison and graph disable, excluded from throughput. If pair is not activated, phase fails; inspect guard rather than change model or weaken validation. Pair default may activate for both model families only when actual geometry permits. Reduced theoretical query-staging/group counts are not GPU speed. Register pressure and occupancy could offset gains. Retain all prior parity/vision/cache/multi-hour gates. Weighted log summaries are observational context-end bands, not controlled benchmark cells.

## Consolidated hardware candidate now available

Test13 portable artifact 16317600735 passed native and package gates. Follow ECHTSYSTEM_TEST.md. The first operator test is normal Studio use with default telemetry, not a synthetic isolated benchmark, not a GPU-parity claim. Preserve exact original backend as rollback, same model/head/precision/settings. Controlled 8K/200K benchmark and vision replay remain separate acceptance gates. The offline log triage and weighted context summaries help decide which isolated performance experiments to run next. No extra user-side scripts or configuration. Full artifact identity and hashes in STATUS.md.
