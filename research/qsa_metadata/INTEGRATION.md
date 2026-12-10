# QSA fusion — integration decision and qualification gates

## Decision, 2026-12-10

Keep Test16 native and portable immutable. Do not infer native integration or performance from the three research executables. The best **candidate route** is a narrow existing GGML backend fusion, retaining the graph's original operators and allocator-visible dependencies so unsupported shapes execute the original path. No new public GGML op or ABI change is currently justified. Whether the exact scheduled graph is contiguous and safely fuseable must be established on actual Test16 source/graph; do not assume the graph-builder statement order equals dispatch order.

Source: pinned engine commit `a789d30647934854d4c35743a88fe3278cea4937`, [ggml-cuda.cu](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/ggml-cuda.cu) Git blob `86a03d6d5cad9df802d00ce836f7959b2c38fbd9`. Existing `ggml_cuda_can_fuse` uses subgraph/edge and memory-range checks; shared-expert fusion near lines 6569–6585 preserves two output nodes; get-rows mean4 near 6555–6567 checks memory ranges and source/destination overlap. These are precedent, not a proof of QSA fusion support. The existing graph code and memory producers are separately pinned by verify_source.py.

## Required admission before implementation

| Area | Required condition or fallback |
|---|---|
| Target | Actual RDNA3.5 gfx1151, wave32; exact Qwen4 primary family and graph path. Fail closed if model/producer provenance unavailable. |
| Selection | Complete-block producer with ratio 4, 512 sorted unique block IDs, 2051 I32 selected cells, 2304 padded rows, queries 1..8; one stream **and** one sequence, scalar token positions, no multimodal/mixed/image history. Actual key count 8192..65536 for researched shapes only. |
| Index domain | Actual cache-relative views, `n_kv <= 2^24`; gather reduction gate `n_kv >= 4608`. Source metadata supplies valid indices within its view, with -1 invalid and zero-initialized unused cells. Must prove correspondence of the index and attention KV views, not infer from equal widths. |
| Graph | Preserve sorted IDs, original step(score+1) including NaN/-infinity, tail order, exact cell list, mask bits and row indices. Validate exact operation parameters and edges, all tensor types/shapes/strides, views and source relationships. No name-only match. |
| Lifetime | Check subgraph external uses, output flags, alias and byte ranges of **all** outputs and live inputs, including view parents, allocator reuse and stream dependencies. Preserve independent I32 selection for capture/IndexShare. If safe fusion cannot be established, use grouped expansion alone or original. |
| IndexShare | Capture-only consumes original I32 list; reuse can append extra cells. Do not apply a gather-only fusion on capture-only or extended reuse. Do not infer producer from selection width or conflate target and draft contexts. |
| Replay | Revalidate conditions under real graph reuse: score strip/key limits, cache view offset/shape, sequence and image-state transitions, graph cache identity, capture mode. No host readback/sync or persistent hidden side buffer in timing mode. |
| Controls | Separate explicit opt-in default off, preserve existing fallback and configuration. Separate parity check mode, graph disabled as required by check implementation; no timing claim from check mode. |

## Ordered qualification

1. Use real Test16 logs/profile evidence to determine whether metadata/expansion is material, actual QSA routes, occupied context and shape. No elapsed time inferred from host dispatch counts.
2. On developer-controlled gfx1151, run independent probes; require byte parity for all three outputs, four changing-input replay epochs and complete timing grids. Compare direct/replay separately; the combined reference is prior direct prototypes, not original staged GGML. No operator-side research scripts.
3. If justified, isolate a source-hash gated backend matcher against exact patched engine. First match the two smaller subgraphs separately; only try combined multi-output fusion if graph edges and all live allocations prove safe. Add negative fixtures for unsupported model, extra consumers, aliases, view offsets, changed reuse state, image/mixed paths. Graph and CPU fallbacks retain original semantics.
4. Native compile is not device execution. Require actual dispatch and byte-level selection/row/mask comparison, then greedy output parity, controlled sampled correctness, cache edit/reuse and MTP rollback/replay checks; Flash-Next regression, original fallback and graph-on timing separately.
5. Controlled occupied 8K/200K comparisons, same model/head/runtime/corpus/settings and at least three repeats; include 50 t/s objective and multi-hour stability. Promote only after evidence, with complete portable package and documented exact CI/artifact provenance. No new Test17 or auto-enable decision now.

Research blockers: no device evidence, no actual scheduled production graph or allocator-lifetime qualification, no measured benefit, no engine patch in this turn. Logical expression counts are useful only to choose the next experiment.

