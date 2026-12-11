# Consolidated development protocol — 2026-12-11

See [STATUS](STATUS.md) and [review ledger](REVIEW_REMEDIATION_2026-12-11.md). The Test16 sidecar screening below is historical; internal MTP is not interchangeable with that head. Developer-only matrix/cache trajectory supports explicit embedded MTP in baseline or complete Test18 auto-profile-lowbit with off/fixed width and no sidecar, exact one-nextn admission. Automatic profile requires a verified declared Test18 local runtime and explicit no projector; unchanged native normalization/default/dispatch evidence gates. Separate matrix check mode, never mixed with timing. Client CI pending; no actual model execution. Hold actual runtime and effective settings fixed, and compare off versus fixed width at matched occupied context. Use explicit isolated-factor screen intent; profile-bundle-only and host-admitted Top-K candidate gain are not individual kernel attribution. For cache trajectory compare, explicit mode changes are permitted only on identical runtime/engine/phase with matched proposer source; review full, partial and absent reuse and stop ratios at output divergence. Restore replay is a distinct correctness gate.

Separate developer-only `stream_latency.py` on a dedicated loopback server observes first delivered generation-token event and first nonempty content. Begin/progress records are excluded; UTF-8 buffering can omit token events. This is not internal sampled-token TTFT, stream parity, or an authenticated runtime comparison. Never run on productive Studio. Existing operator workflow requires only the eventual complete qualified portable ZIP; no additional scripts. Physical results NOT_RUN.

---

# Test16 200K decode screening

First candidate for the consolidated Windows test: exact complete Test16 portable runtime, existing Qwen4-35B-A3B Q8_0 and compatible local MTP sidecar, MTP capped at two draft tokens. With the same engine and automatic profile, compare `off` -> `fixed2`. This measures net speculation benefit for this model/head/task, including draft and verify. To measure a later engine improvement, hold the MTP mode fixed and explicitly permit the engine change. Keep Top-K tie gather off and the research suffix proposer out of this comparison.

Developer-only controls: do an 8192-token smoke separately, then run one exact 200000-token context per matrix so native profile markers belong to that context. Use the same public coding corpus, optional fixed task suffix, batch/KV/loader configuration and same local model/head in both arms. Use three measured greedy continuations of 512 tokens per arm. Pass `--phase auto-profile-lowbit --modes off fixed2 --contexts 200000 --repeats 3 --output-tokens 512` with the existing `run_matrix.py` server/model/head/corpus/output arguments. Keep profiling and kernel check modes separate. Compare the two cells in the resulting directory from the benchmark tooling checkout:

```text
python benchmarks/compare_matrix.py --a matrix-200k --b matrix-200k --mode-a off --mode-b fixed2 --screen-200k --out decode-200k.json
````

The screen uses the existing runtime/manifests, prompt/output identities, native marker checks and timing validation. It reports a meaningful gain only when both runtime records are present, there are at least three repeats per arm, greedy output hashes all agree, the median decode ratio is at least 1.10, and the slowest candidate repeat exceeds the fastest baseline repeat. Compare median decode against 50 t/s independently. Rates use server decode steps excluding the first generated token. Review Prefill and request throughput separately. For a promising or noisy result, repeat in a fresh directory with `--modes fixed2 off` and compare in the same logical A/B order to check for run-order drift. Continue into normal Studio coding, cache reuse, Flash-Next vision and stability using [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md). Keep reports and ordinary process logs private.

# Dense Q8 and fabric research reports (2026-12-10)

Developer-only `dense_fabric_report.py --kind dense|fabric --log PRIVATE.log --out NEW.json`: strict 96 dense timing cells and 12 resource records, or 96 device fabric cells and complete optional mapped sizes, explicit BLOCKED/NOT_RUN status, derived logical bytes/time, rejects missing/duplicate/invalid cells and late markers. Targets refined dense probe, not initial artifact. Resource attributes are not observed occupancy, displacement not cache flush, synthetic comparisons not model throughput. Five client fixtures PASS; [48658979262](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48658979262) 189 tests in 0.597 s. No actual device log. No operator steps.

# Existing matcher and new epilogue research reports (2026-12-10)

Developer-only `research_epilogue_report.py --kind match|qsa|hc_gdn --log PRIVATE.log --out NEW.json`: strict grid plus completion markers for 144 existing matcher host observations, 384 actual-native-reference QSA synthetic timing cells and 128 HC/GDN recreated staged timing cells. Distinguishes exact matcher/alias observation, observed timing ranges, and actual production device evidence. Host workflow validates actual existing matcher report; five new client tests PASS in [48649397607](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48649397607) (184 total); actual host report parser PASS [48649397599](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48649397599). No device performance or production qualification from fixture logs. No operator steps.

# Test16 ordinary real-system intake (2026-12-10)

Developer-only `test16_intake.py --qwen-log PRIVATE_QWEN.log --flash-log PRIVATE_FLASH.log --out NEW.json` (either log optional, separate processes). Uses bounded original support parser; no raw lines/path/IDs. Flags missing/repeated launch/startup markers, differing model profile, malformed known markers, fault signatures, parity or timeline diagnostics, no generation evidence and observed ingestion loss. Keeps actual numeric observations even when review required. New exact target-end window 190000–210000 inclusive, separate final/progress totals; all progress windows, not just last 32, weighted tokens/time, min/max ending context/rate and window/token/time counts at >=50/60/80 t/s. Target interval is a developer-selected descriptive band, not a controlled starting context or uninterrupted session. No PASS for real parity, controlled performance, long vision or stability. Malformed additional automatic-profile markers now block controlled feature validation; disabled/overridden profile and malformed PathFix markers trigger intake review. No operator steps. Client [48635295959](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635295959) PASS 179 tests.

# Host GGML closure reasons and narrow chains (2026-12-10)

Developer-only `qsa_graph_detail_report.py --log PRIVATE.log --out NEW.json`: validates original 288-region grid plus 288 closure-reason records and 192 narrow-chain records, both final completion markers. Cross-checks exact upstream closure result against observed self-reference/other use/view/flag reasons and counts; single-output narrow chains cannot have output pair aliases. Separately retains input alias and contiguous gaps; no automatic production admission. CI applies parser to actual synthetic host output.

# Host GGML graph feasibility report (2026-12-10)

Developer-only `qsa_graph_report.py --log PRIVATE.log --out NEW.json`: validates complete 288-region grid and final host completion marker. Keeps contiguous span gaps, original upstream closure, conservative external-input and output-pair alias independently; marks a host candidate only if all pass, including the contiguous helper node limit. Mandatory negative interposed and external-intermediate scenarios. No production admission, no GPU scheduling, no execution or timing. Uses exact isolated upstream graph/CPU allocator fixture under research/qsa_graph.

# Combined QSA pipeline research evidence (2026-12-10)

Developer-only `qsa_pipeline_report.py --log PRIVATE.log --out NEW.json`: validates complete 576-cell three-arm grid including four declared input mutation epochs, exact geometry, paired timing ranges, direct versus graph replay. Reference is the prior two *direct* prototypes, not original staged GGML. Source-level logical data expressions per query with all blocks visible: 54,820 (per-cell+metadata), 42,532 (grouped+metadata), 34,328 bytes (grouped combined). All masked: 54,820 / 34,340 / 26,136 bytes. No physical memory traffic or model throughput inference. No device evidence yet.

# QSA metadata and post-sort expansion research evidence (2026-12-10)

Developer-only `qsa_metadata_report.py --kind metadata|expansion --log PRIVATE.log --out NEW.json`: separate complete 128/384-cell grids, paired reference/candidate, exact widths, query/key shapes, timing intervals and no partial/duplicate/wrong-kind markers. Graph replay vs direct execution separately. Source-level logical read/write estimates count staged arithmetic and repeated input expressions, not DRAM or actual GGML dispatches. For one query, metadata reference 156,220 vs candidate 22,028 logical bytes; expansion reference 145,432 vs candidate 32,792 logical bytes. No performance inference from these counts. No operator steps or native inference change.

# Test16 research evidence follow-up

`expert_plan_report.py --log PRIVATE.log --out NEW.json` validates the complete four-arm probe grid: two families x seven widths x four routing patterns x two batch sizes x four arms = 448 cells, reference and geometry exact, no partial/duplicate/invalid markers. Reports ratios and observed min/max interval relations against corresponding global/LDS reference only; no significance, inference performance or actual device authenticity claim. `support_report.py` adds all-visible logical QSA work estimates for last valid paired dispatch shapes only; no extrapolation from context, no frequency/visibility inference, no throughput. Developer-only. No operator steps, no production engine change.

# Test16 performance work accounting (2026-12-10)

Developer-only `qsa_work_model.py --keys 50000 --queries 4 --out NEW.json`: source-level logical stage/score/key payload and arithmetic counts for actual paired geometry (not occupied context). Counts full-visibility hypothesis by default; pure function can count exact supplied starts/tails, including odd final key and masked pairs. Pair reduces query staging and shared query read expressions; scores and valid per-key arithmetic unchanged. Top-K interface counts a single logical score input and selected indices only. No DRAM, cache, launch, timing or throughput inference.

`speculation_budget.budget` calculates full nonterminal fixed-width expected accepted prefix from conditional per-position probabilities, one target token, break-even cycle duration against supplied AR duration and 50/60/80 t/s budgets. All inputs hypothetical, never infer from aggregate acceptance. `support_report.py` now aggregates observed bounded committed dual-cycle samples by cycle-start context band, owner and requested width, sums emitted/proposed/accepted/wall time, exposes weighted sampled throughput and empty/short proposals. First three per arm/request sampling is not a representative session benchmark; no automatic mode ranking. No native changes or operator requirements. New host fixtures pending CI.

# Test16 unified final log evidence

All dedicated runners use the same bounded UTF BOM-aware final log ingestion and require nonempty, internally consistent no-observed-loss metadata before successful completion. The matrix comparator checks any declared support digest even for baseline; legacy comparator paths allow missing historical ingestion fields but never an explicitly corrupt record. Selected executable/folder link checks run before resolution. This is not a proof of log completeness, actual DLL loading or GPU execution; per-request Flash-Next media/PathFix parsing remains separate.

[Windows CI 48418399278](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48418399278) PASS: 147 tests. Earlier evidence checkpoints below are historical.

# Test16 evidence hardening

Windows client CI 141 tests PASS ([48417575309](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48417575309)); cache A/B comparator host fixtures qualified. New follow-up rejects malformed manifest roots/schema, Windows reparse attributes, linked manifest or runtime leaf prior to resolution; independently checks known trajectory prefix geometry. No authentication or race/ancestor-alias guarantees; no GPU or operator requirement. Follow-up CI pending.

# Test16 cache trajectory A/B follow-up

Developer-only `compare_cache_trajectory.py --a A/cache-trajectory.json --b B/cache-trajectory.json --out NEW.json`: both complete schema-1 reports, fixed model/head/corpus/content IDs, exact settings and controls, runtime inventory identity, log evidence, actual prompt/output counts and recomputed timing. Explicit `--allow-engine-change` or `--allow-phase-change` for one changed dimension; same MTP mode. Compare warm and cold within each step and across arms. No ratios for divergent prompt/output hashes or later history. Report weighted retained-prefix fraction and missing prefix tokens, not just nonzero reuse; a deficit may be legitimate. One trajectory per arm is observational, not repeated/thermally balanced performance proof. No new operator requirement or native change. New client fixtures pending CI.

# Test16 follow-up: long-context cache trajectory and runtime identity

Developer-only `benchmarks/cache_trajectory.py`: dedicated local single-slot Qwen4 Q8 server, explicit compatible local MTP sidecar if mode enabled, baseline or cumulative auto profile, fixed context window 262144. Default initial occupied context 200000, four real corpus segments (128 tokens), 128 output tokens, no repetition/padding. Initial cold request, uninterrupted append including prior generated tokens, interior edit at 90% of initial prefix, synthetic replacement of interior [1/8,1/2) prefix, then reappend; exact same five in-memory token sequences replayed cold after warm sequence. No cold request interrupts warm sequence. Bound actual cache_n by longest known unchanged prefix (including prior output), require cached+processed=actual prompt, exact output count and greedy token hash comparison. Report per-step cache fractions, prefill and request time saved, corrected decode steps/sec, separate incomplete reuse vs divergent output. Partial rows preserved on interruption. No actual Unsloth compactor, no semantic coding test or balanced thermal order. No prompts or output token contents in report; raw server logs remain private. Developer execution only, not an operator requirement.

`benchmarks/runtime_identity.py` checks supported extracted PathFix manifest schema/state, exact hip/.kpack inventory and SHA256/size of every listed runtime file, rejects duplicates, traversal, extra/missing files and linked members; hashes inventory and manifest separately. New cache trajectory requires manifest; run_matrix and Flash-Next regression/short-reuse optionally check supported manifest if present. Verify before and after run. Comparison rejects malformed records and recorded/unrecorded mixtures; intentional engine change allows differing recorded runtime identities where already supported. Short-reuse comparator requires same runtime. This is local manifest consistency, not a signature, archive provenance, proof of actual DLL loading or system driver identity. Reports without a supported manifest are not certified; an existing unsupported manifest is rejected. All new code outside the portable engine.

`benchmarks/expert_payload.py` reads local Qwen4 GGUF directories (no weight values), requires 40 trunk layers with exact Q8_0 routed expert geometry K/M 2048/512 or 512/2048, 256 experts, split gate/up/down or fused gate-up plus down, excludes appended MTP layers; rejects incomplete or incompatible inventory. Pinned-geometry synthetic mode: 3,342,336 Q8 bytes per expert/layer, 1,069,547,520 bytes for eight picks ×40 layers; at 50 target rows/s, 53.477376 logical GB/s from routed weights only. Excludes all other work and cannot be treated as measured memory bandwidth. Independent uniform routing expected distinct experts = 256*(1-(31/32)^B); perfect within-batch reuse relative to per-row logical payload at B=2/4/8 is 1.5625%/4.5906%/10.2800%. Actual routing correlation, tile repetition, caches and effective accepted output tokens matter. No model-specific payload measured yet; no new model conversion. See [CI 48414079031](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48414079031), 135 host tests PASS.

---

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
