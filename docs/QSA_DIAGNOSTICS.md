# Role-aware QSA follow-up — 2026-12-11

Native follow-up records bounded role/geometry/route samples with independent target and MTP keys. `Q4R_QSA_SELECT` records pre-attention selection, `Q4R_QSA_SCORE_GRAPH` records score-graph layout, and `Q4R_QSA_MATCH` records reached outer matcher decisions including declines, tagged by fixed QSA tensor names. Graph/score schema 2 records role; untagged fused score remains unknown. Legacy schema 1 logs remain accepted. No QSA kernel logic or selection change from these diagnostics. Host fixtures PASS, native build in progress at inspection. These markers are not a launch census: graph capture/replay and untagged nodes can limit observation; absence does not prove a fallback. No private names or raw logs retained in intake. See [ledger](REVIEW_REMEDIATION_2026-12-11.md).

---

# Bounded QSA route logging

[Test17 Windows diagnostic ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16524975585) adds the following lines to the normal server log. The frozen Test16 ZIP predates these records.

- `Q4R_QSA_GRAPH` records the graph route for a small selected-attention batch, such as `gather`, `direct_indices`, or `masked`. Reports layer, KV-cell geometry, query and stream widths, selected cells, and gather prerequisites. Graph construction is distinct from a native launch.
- `Q4R_QSA_SCORE_DISPATCH` records the native fused decode score launch, including `legacy`, `wave32`, or `wave32_pair`. Reports allocated block and query geometry, variant, wave width, layout, membership, DPP, and the feature/benchmark inputs used by the guard. If the enclosing fusion matcher does not select the score launcher, this marker is absent. It does not identify a default route when it is absent.
- Each marker is emitted at most once per process for a route, band and width class (one query versus multiple), up to 30 of each. The actual row/block geometry is logged; it is not the occupied prompt length or an execution census. Replayed graphs need not emit a new host marker.
- Ordinary logs already contain end-to-end prefill/decode, cache and draft counts and server-side phase timings. GPU kernel durations require the separate sampled timeline diagnostics; timing with extra GPU readbacks/synchronization is not used as ordinary throughput.

> **Verified actual existing matcher replay:** [R3 checkpoint](DEVELOPMENT_R1_R7.md) — 48/48 normal shapes match, 48/48 plain CPU allocator aliases, 0/48 with seven exact lifetime dependencies, 48/48 exposed intermediate rejects. Exact extracted native A/B compiled; device NOT_RUN. Earlier generic fixture is not the actual matcher.

## 2026-12-10 correction — existing native expansion baseline

The locked engine already contains a dedicated QSA expansion kernel and matcher (expand.cu, match.inc and RDNA3.5 dispatch in ggml-cuda.cu); LLAMA_QSA_FUSE_EXPAND is requested by the automatic profile, subject to overrides. Actual dispatch remains unverified. The isolated generic post-sort host fixture and its 0/288 broad feasibility findings do not establish failure of this specialized matcher, whose boundary begins at unsorted Top-K and explicitly retains intermediate outputs and allocator dependencies. Do not compare staged synthetic savings to the already-fused production path. Replay the exact existing matcher/allocator and compare actual device routes before integration. See [renewed performance research](PERFORMANCE_RESEARCH_2026-12-10.md).

---

# Qwen4 QSA dispatch investigation (P1 preparation)

Source: immutable [qwen4exp.cpp](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/qwen4exp.cpp). Findings are graph construction facts, not GPU timing or proof of a runtime fallback.

- Trunk lines 2225–2244: requires index cache and positive layer compression ratio. Dense shortcut defaults on when index-cache length <= indexer_top_k + ratio - 1; otherwise computes top-k. Lines 2295 onward select sparse graph if top_k exists.
- MTP lines 855–899: IndexShare reuse can supply selection; store-only catch-up may capture or only store index keys; otherwise sparse top-k requires positive ratio, index-cache length > width and batch token count >= LLAMA_MTP_QSA_MIN_T (default 128). Small draft batches without IndexShare reuse take build_attn (dense). Do not confuse batch token count with occupied context length.
- Sparse graph lines 2139–2200: decode gather requires explicit LLAMA_QSA_DECODE_GATHER, eligible legacy or shared tail-index path, small batch, single stream, flash/offload KQV, compatible F16 or Q8_0 K/V, nontransposed V, head dimension 256, and padded selection at most half the KV cells. Otherwise direct indices or masked attention. LLAMA_QSA_SPARSE affects n_kv_max, not proof of sparse kernel selection. Direct indices has separate prerequisites.
- Packed prefill (2036–2087) supports direct Q8_0/F16 packing via QSA_PACK; distinct from decode.

## Controlled initial comparison

Use the existing Q8_0 model with identical effective request settings, real occupied context and same server revision, 1 slot. Record actual environment from launcher (not inferred from source defaults). At 8K and 200K compare MTP off, then fixed draft 1 and 2, using the existing direct benchmark client. Repeat each case at least three times; collect actual prompt/decode counts, elapsed, acceptance and output correctness. Establish baseline before changing any flags. Keep original Rulith as fallback. No change to MTP_MIN_T or sparse/direct/gather flags until graph and actual backend dispatch are observed.

Instrumentation plan: opt-in graph-build logs on trunk/MTP selection, store-only/capture/share, gather/direct/masked route, relevant booleans and tensor shapes; clearly distinguish graph creation from graph reuse and actual kernel launches. Then add backend kernel route and timing at appropriate dispatch boundaries, no per-token unconditional synchronization. Observe indexer scoring, top-k, gather, attention and verify cost; log no prompt or weight contents. Separate correctness reference from performance run. No source patch or GPU measurement yet.

Next engineering gate: land pinned source patch application with checked source hashes, trace opt-in and compile test, then compare actual routes on user hardware. Engine-only delivery still pending.

## First instrumentation patch

instrumentation/graph_trace.json and apply_trace.py implement opt-in Q4R_GRAPH logging in the pinned Qwen4 graph, with exact upstream SHA-256 and unique anchors. The trace logs trunk dense-shortcut vs selected vs no-index, MTP selected/dense/store-only and IndexShare/capture, and QSA gather/direct/masked route with shape, KV types, batch sizes and relevant dispatch gates. Set Q4R_TRACE_GRAPH=1 in the launched server environment; unset for benchmarks. No tensors, prompt text or token content logged. This is graph construction evidence only: graph reuse does not re-emit logs; a graph route is not proof of actual HIP kernel choice or launch frequency. Use a separate diagnostic run (logging overhead) and benchmark run. Actual backend timing and kernel instrumentation still needed. No behavior changes other than opt-in logging; no thresholds or defaults changed. Dedicated Windows workflow builds the patched engine separately; no binaries published. Patch application and compilation not yet confirmed by CI at time of writing.

## Backend dispatch (second trace layer)

Pinned [fattn.cu](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/fattn.cu), dispatch at lines 878–907: fused gather takes precedence, then QSA support check, then ordinary tile/vector/MMA-F16. A maskless op with selected indices must never reach an implementation ignoring the indices; the existing abort is preserved. The new backend patch records the branch directly before its host dispatch call, not from heuristic prediction. QSA internal launch variant and lower-level indexer/top-k paths are not yet instrumented. Enable Q4R_TRACE_BACKEND=1 independently of Q4R_TRACE_GRAPH. Logs Q4R_BACKEND, max 128 per route, with device, sample ordinal, q dimensions, k1/k2, KV enum types, and mask/index/gather presence. K layout differs for fused gather; k1/k2 are raw dimensions, not necessarily context tokens. Fresh process per test to avoid exhausting sample budget in prefill; for decode-only trace consider a separate prefix-restored diagnostic session. GPU graph capture/replay can bypass host logging; do not infer GPU timings or launch frequencies. No synchronization or threshold changes; uninstrumented benchmark run remains required.

## GPU cost measurements

Use pinned existing STRIX_GPU_TIMELINE rather than new instrumentation, see [profiling protocol](../benchmarks/PROFILING.md). Reported dispatch times include inter-dispatch intervals and subtract estimated marker overhead; fused-chain attribution and graph grouping limit semantic precision. No hardware evidence yet.

## Existing adaptive draft scheduler

Pinned server-context.cpp lines 1686–1765: spec_adapt_t stores running step milliseconds and generated tokens by active slot count and draft cap, explores and uses hysteresis; spec_adapt_done returns when t_ng < 2. Thus existing adaptive multi-conversation policy is not proof of single-slot adaptation. The current Qwen4 acceptance target is one slot. Future P3 should reuse the concept where applicable, explicitly handle single-slot context changes and verify actual net t/s against fixed1/fixed2/off. No scheduler change yet. server-common.cpp lines 138–158 provide actual per-request draft counters, now checked in direct benchmark schema 2.

## 2026-12-10: QSA metadata preparation research

Pinned upstream `a789d30647934854d4c35743a88fe3278cea4937`, `src/models/qwen4exp.cpp` lines 1916–1946: selected I32 cells become cast F32 -> scale(+1) -> pad -> step; parallel scale(-1) -> ReLU -> cast I32, log(step) -> cast F16. The fused gather already reads K/V in-place. This study only replaces metadata preparation, not attention, selection or K/V reads. Exact domain: single-stream complete-block Qwen4 selection, ratio 4, 512 blocks + 3 tail cells, width 2051 padded to 2304, 1..8 queries, valid index -1 or [0,n_kv), n_kv <= 2^24 and at least 4608. This upper bound makes idx+1 exactly representable. Zero row for invalid/padded, FP16 +0 or -inf mask bits; preserve order and duplicate selections. Do not silently clamp out-of-domain indices or enable for legacy/mixed/multimodal paths. Actual production admission must prove producer and shape/type/stride/backend invariants; no runtime integration.

Host checks exhaustive 16,777,217 admitted scalar values, random padded query rows and separate post-sort cell expansion feasibility against source semantics in `src/models/block-graph.inc` (step(score+1), including masked and NaN). Native synthetic probe compares staged nine-kernel arithmetic and one fused kernel against independent expected rows/mask bits, before timing and after direct or HIP graph replay. Four input styles, 1..8 queries, eight counterbalanced rounds of 64 launches, 128 timing cells. Research baseline recreates source arithmetic, not production graph optimizer/allocator/launch configuration. Graph execution and ordinary dispatch measured separately. No physical GPU execution in CI, no measured speedup. Candidate deliberately retains selection order, original metadata interface, original attention kernel. No operator steps, no portable payload.

Next production research: post-sort complete-block expansion could avoid intermediate score/valid/cell buffers but must preserve sorted block IDs, source visibility and tail ordering, plus independent IndexShare consumers. Do not fuse away shared selection or change attention accumulation order.

## Current research qualification

[48488566714](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48488566714) both jobs PASS: pinned source anchors, host reference including complete ordered cell lists, and separate native gfx1151 metadata/block-expansion executables. Device parity/timing NOT_RUN. New parser fixtures [48488777023](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48488777023) PASS (161 total client tests). No production source changes. The two candidate kernels preserve sorted selection and separate metadata interfaces; production integration still requires exact guards, fallback and evidence. See [research README](../research/qsa_metadata/README.md).

# Combined QSA pipeline research evidence (2026-12-10)

Developer-only `qsa_pipeline_report.py --log PRIVATE.log --out NEW.json`: validates complete 576-cell three-arm grid including four declared input mutation epochs, exact geometry, paired timing ranges, direct versus graph replay. Reference is the prior two *direct* prototypes, not original staged GGML. Source-level logical data expressions per query with all blocks visible: 54,820 (per-cell+metadata), 42,532 (grouped+metadata), 34,328 bytes (grouped combined). All masked: 54,820 / 34,340 / 26,136 bytes. No physical memory traffic or model throughput inference. No device evidence yet.


Combined grouped pipeline host/source/native build [48550914521](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48550914521) PASS; actual device NOT_RUN. Current developer CI [48551151310](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48551151310) PASS 165 tests. See [integration gates](../research/qsa_metadata/INTEGRATION.md) for conditional backend-only fusion approach and exact unresolved safety conditions.

## Actual upstream host graph feasibility, 2026-12-10

[48581498238](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48581498238) PASS actual pinned GGML host graph/allocator and detailed parser. Broad contiguous expansion/metadata/combined 0/288 host candidates; do not bypass closure and aliases. Narrow row and mask three-op chains 192/192 host candidates, no actual device inference or admission. See [study](../research/qsa_graph/README.md) and [revised integration decision](../research/qsa_metadata/INTEGRATION.md). Client [48581363721](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48581363721) PASS 172 tests. Frozen Test16 unchanged; device evidence needed.
