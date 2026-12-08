# Test03 — optimization and diagnostics roadmap (2026-12-08)

## Evidence and scope
Test02 portable CI [48092940493](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48092940493) PASS; operator reports ~52 output t/s at short unspecified context, Qwen4 loads and plausible text. No controlled GPU benchmark. Keep main and Test02 unchanged. Branch test03-optimization. Q8_0, 262144 window, native HIP/gfx1151, Unsloth and no-install ZIP remain mandatory.

## Other engines reviewed
- [Rulith pinned server](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/server/server-context.cpp): multi-slot measured cap adaptation, PLUS single-slot sampled table-cap versus cap+1 using acceptance and a context-dependent estimated cost. Earlier handover understated the latter. Reuse measured scheduler mechanics; no external code copied.
- [llama.cpp speculation](https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md): measure accepted positions and end-to-end throughput, not draft speed alone.
- [SGLang adaptive speculation](https://github.com/sgl-project/sglang/blob/main/docs/docs/advanced_features/adaptive_speculative_decoding.mdx): runtime change of draft lengths as acceptance changes; design inspiration only.
- [vLLM adaptive verification](https://docs.vllm.ai/en/latest/features/speculative_decoding/adaptive_verification/): verification cost versus acceptance; GPU-specific implementations not directly portable.
- [Rulith results](https://github.com/rulith-dev/rulith-inference/blob/main/docs/results.md): investigate block-key cache invalidation, small-query gather, GPU memory residency and expert bandwidth; validate pinned source before backporting anything.

## Implemented candidate (not a speed claim)
Q4R_SINGLE_ADAPT=1 opt-in, STRIX_SPEC_ADAPT must remain enabled, one configured and generating slot only, actual speculation support and positive table cap, no replay/pending draft at selection. Cap 1–4 bounded by engine, user cap and remaining slot capacity. Existing sampled heuristic bypassed only on a selected adaptive step; legacy fallback otherwise. Uses existing pure generation step timing, probes, 3% hysteresis and graph-switch warmup. Reset single-slot stats by request, sampling mode and occupied context band (16K, 64K, 128K, 200K). No cap zero probing; no acceptance/rollback/math/weights change. Multi-slot max remains 3. Default off to protect existing Flash-Next and fixed tests. Explicitly enabling can override slot table cap up to user/engine limit; cap zero still disables. Potential probes cost time and measurements can be noisy; test against fixed caps, greedy and sampled, replay and cache correctness. No claim this is superior to existing adaptive sampled policy.

## Logging
Existing Q4R_TRACE_GRAPH=1 (graph routes), Q4R_TRACE_BACKEND=1 (bounded HIP host dispatch), STRIX_GPU_TIMELINE=16 (GPU profiling, separate run), STRIX_SPEC_TIMING=1 (draft/verify), normal server timings and MTP counters. New Q4R_ADAPT reset and cap switch logs when candidate is enabled; STRIX_SPEC_ADAPT_DEBUG=1 logs all decision blocks with tok/ms and sample counts. No prompts or tokens in new lines. Raw server logs may contain paths or text; inspect and redact locally, never commit. Unsloth environment propagation/log capture not yet verified. Add support bundle and launch-profile audit before hardware handoff.

## Sequencing and gates
1. CI patch/compile/engine dependency gate; do not export portable Test03 until new artifact digests and manifest reviewed. Test02 portable policy remains unchanged.
2. QSA: evaluate existing flags and actual backend route; extend fallback diagnostics; verify cache invalidation short-to-long and edits before enabling aggressive sparse routes. Compare MTP threshold 1/128 with IndexShare disabled, then with reuse. Do not force sparse at small batches: pinned comments say qsa3 declines <128 queries and split-D may be slower. No blind threshold edits.
3. MTP: official compatible updated Q8 head, fixed1–4 and adaptive; benchmark actual net output and acceptance per position, no hidden sampling changes. Add automated adaptive matrix and compare.
4. GPU: Q8 expert bandwidth and memory residency, timeline attribution; only then patch hot kernels. Preserve Flash-Next and direct-read loader. Avoid importing CUDA/Triton kernels or switching quantization.
5. Consolidated portable candidate with diagnostics, controlled tests at 8K/200K then intermediate lengths and multi-hour stability. GPU PASS only from real hardware. Each source change requires updated evidence and rollback. 
