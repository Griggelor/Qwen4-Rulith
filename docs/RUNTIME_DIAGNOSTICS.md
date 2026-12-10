# Test16 ordinary real-system intake (2026-12-10)

Developer-only `test16_intake.py`: separate normal model process logs, bounded ingestion and conservative profile/launch/fault/check review flags. Exact descriptive 190K–210K context-end observations, all window/token/time counts >=50/60/80 t/s, weighted rate and extrema. Separate final events, no controlled 200K or stability/vision/parity PASS. Client [48632336741](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48632336741) PASS 177. No production change. See BENCHMARK_PROTOCOL.md.

# QSA metadata and post-sort expansion research evidence (2026-12-10)

Developer-only `qsa_metadata_report.py --kind metadata|expansion --log PRIVATE.log --out NEW.json`: separate complete 128/384-cell grids, paired reference/candidate, exact widths, query/key shapes, timing intervals and no partial/duplicate/wrong-kind markers. Graph replay vs direct execution separately. Source-level logical read/write estimates count staged arithmetic and repeated input expressions, not DRAM or actual GGML dispatches. For one query, metadata reference 156,220 vs candidate 22,028 logical bytes; expansion reference 145,432 vs candidate 32,792 logical bytes. No performance inference from these counts. No operator steps or native inference change.

# Test16 research evidence follow-up

`expert_plan_report.py --log PRIVATE.log --out NEW.json` validates the complete four-arm probe grid: two families x seven widths x four routing patterns x two batch sizes x four arms = 448 cells, reference and geometry exact, no partial/duplicate/invalid markers. Reports ratios and observed min/max interval relations against corresponding global/LDS reference only; no significance, inference performance or actual device authenticity claim. `support_report.py` adds all-visible logical QSA work estimates for last valid paired dispatch shapes only; no extrapolation from context, no frequency/visibility inference, no throughput. Developer-only. No operator steps, no production engine change.

# Test16 performance work accounting (2026-12-10)

Developer-only `qsa_work_model.py --keys 50000 --queries 4 --out NEW.json`: source-level logical stage/score/key payload and arithmetic counts for actual paired geometry (not occupied context). Counts full-visibility hypothesis by default; pure function can count exact supplied starts/tails, including odd final key and masked pairs. Pair reduces query staging and shared query read expressions; scores and valid per-key arithmetic unchanged. Top-K interface counts a single logical score input and selected indices only. No DRAM, cache, launch, timing or throughput inference.

`speculation_budget.budget` calculates full nonterminal fixed-width expected accepted prefix from conditional per-position probabilities, one target token, break-even cycle duration against supplied AR duration and 50/60/80 t/s budgets. All inputs hypothetical, never infer from aggregate acceptance. `support_report.py` now aggregates observed bounded committed dual-cycle samples by cycle-start context band, owner and requested width, sums emitted/proposed/accepted/wall time, exposes weighted sampled throughput and empty/short proposals. First three per arm/request sampling is not a representative session benchmark; no automatic mode ranking. No native changes or operator requirements. New host fixtures pending CI.

# Test16 follow-up: local runtime identity and warm cache evidence

The developer tools now bind measured cells to actual hip and sibling .kpack content when a supported manifest is present; report numeric identities and counts, not private file paths. This detects accidental runtime/library substitutions, not external driver or actual loaded-module identity. New long-context cache trajectory reports safe reuse upper bound, measured processed tokens and cold/warm exact greedy output hashes for each step. No additional GPU logging overhead or synchronization, no change to default server settings. Real GPU tests NOT_RUN. See STATUS and BENCHMARK_PROTOCOL.

---

# Windows private log ingestion

Developer-only support_report CLI uses log_input.py: detect UTF8 BOM and UTF16 LE/BE BOM, assume UTF8 otherwise, reject UTF32 and binary/BOM-less UTF16 when detected in initial bytes. Drain overlong records (8192-char limit) in bounded chunks; never parse suffix as a new record. Exclude replacement-character/NUL records and count them, flag final unterminated record. Summary includes numeric ingestion metadata, not source path/raw lines. Clean ingestion is not proof of complete or authentic capture or healthy process. Existing native/benchmark logs and no-user-script policy unchanged. One process/model per log.

---

# Test16 GPU timeline and exact Top-K evidence

The existing upstream STRIX_GPU_TIMELINE instrumentation is sampled and synchronizes GPU readback; use only in separate profiling, not production throughput. `benchmarks/gpu_timeline.py` now parses exact pinned GPU_TIMELINE headers/rows, rejects malformed or incomplete windows by rounded count/time reconciliation, preserves negative overhead-corrected intervals, weights means by sampled graph count, and groups by first-node row band and A/B side. Fixed categories (TOP_K, MUL_MAT_ID, MUL_MAT, FLASH_ATTN_EXT, LIGHTNING_INDEXER, QSA_PACK, DSV4_HC_*, etc.); unknown grouped as other. No raw tensor names, paths, prompts, addresses or output are retained. The first op of a fused chain may be MUL_MAT even for an indexer operation; do not infer exact GPU kernel attribution. No graph identity/context mapping, may mix target/draft and prompt graphs, no individual kernel timing or production performance claims. Uninstrumented performance separately measured. No added GPU synchronization by the offline parser.

Test16 top-k markers: `Q4R_TOPK_TIE_SCAN active=1` candidate dispatch; `Q4R_TOPK_TIE_SCAN_CHECK pass=1` actual exact ordered indices and count of active rows/ties. Default off; opt-in developer check, not normal operator requirement. See [TOPK_TIE_SCAN](TOPK_TIE_SCAN.md).

---

# Test15 low-bit evidence

Q4R_FLASH_LOWBIT_DEFAULT is configuration only. Q4R_FLASH_LOWBIT_REUSE active=1 and Q4R_FLASH_LOWBIT_REUSE_CHECK pass=1 are per-kind K/M width/capacity host dispatch or actual bytewise check evidence, respectively. Kinds 1 Q4_0, 2 IQ4_NL, 3 Q5_1, 4 Q4_K. Only compatible unfused Flash geometry, widths 2–8. Exact parity mode inherits Q4R_Q8_EXPERT_REUSE_CHECK=1 with graph disabled; not used for timing. No native W4A4 quantization. Actual GPU NOT_RUN. See STATUS.

---

# Test12 runtime diagnostics

## Normal Unsloth operation

No user-side setup required. Standard backend stdout/stderr contains new numeric Q4R markers automatically; Unsloth normally captures llama-server logs (check actual Studio log path; previous source indicated Studio home logs/llama-server). Retain full private log locally, send the relevant log for analysis/redact ordinary upstream paths and text; never commit production log to the public repository. Existing native Q4R_PROFILE, Q4R_PERF_AUTO, Q4R_MOE_DEFAULTS, PathFix and actual QSA/MoE/PLE/draft activation markers remain available. No prompts, text or token IDs are added by the new markers. Existing logger prefixes may include slot/task IDs; sanitizer discards them.

| Marker | Evidence |
|---|---|
| Q4R_SPEC_NORMALIZED | Local explicit leading NONE+MTP/DFlash canonicalized; kind 1=MTP, 2=DFlash; not proof of actual model load |
| Q4R_RUNTIME_DEFAULTS | Family, skip_clone, tail_init, log switches; configuration only |
| Q4R_REQUEST | Final occupied context, cached/processed prompt tokens, generated/drafted/accepted/verifies, prefill/gen ms, kept/skipped sampler clones, restore count |
| Q4R_DECODE_PROGRESS | Existing 3-second progress cadence after >=100 generated; context/cache/draft counters and window tokens/us, skips/restores |
| Q4R_SERVER_WINDOW | Every 64 passes or >=3 s accumulated CPU wall time; target batch rows, draft, target decode, catch-up, sample and scheduler gap us; process-wide |
| Q4R_MOE_TAIL_INIT | Actual large-prefill descriptor kernel selected on host, experts/J/rows/slots; not GPU replay/launch counts or speedup |
| Q4R_MOE_TAIL_INIT_CHECK | Actual whole descriptor byte comparison success for tail kernel in separate check mode |

Runtime log on by default if absent or exact 1; Q4R_RUNTIME_LOG=0 disables new progress/final/windows. STRIX_SPEC_TIMING=1 still explicitly enables old per-pass ST lines. No additional GPU synchronization, host logging overhead not yet measured. New default optimization flags Q4R_SKIP_SAMPLER_CLONE and Q4R_MOE_TAIL_INIT can independently be set 0, explicit 1 is preserved even if Q4R_PERF_AUTO=0. Only exact runtime eligibility allows actual execution. Do not confuse header profile with actual model or GPU admission.

## Interpretation

- For each completed request, use actual context and cache counters, prefill separate from decode, (gen-1)*1000/gen_ms (first token from prefill), weighted draft acceptance accepted/drafted, actual verification counts and clone/restore counts. The first-token exclusion matches upstream server_slot_stats. Zero time yields no rate.
- CPU server windows aggregate asynchronous host-observed wall time, potentially spanning requests/slots/prefill/idle. Draft/decode/catch-up/sample/gap are not necessarily mutually exclusive, and do not establish device execution latency; rows are target batch rows, not generated tokens. Do not compute GPU percentage from them. Final events may not be distinct identified requests. Context final occupied positions is not configured window or initial context.
- Support report parser (benchmarks/support_report.py + runtime_evidence.py) extracts only exact numeric allowlisted markers, bounded 32 recent final/progress/window samples plus aggregate counts/context bands. It records malformed evidence and refuses new qualification if malformed or required marker absent. It does not emit raw lines, path, request ID or text. No script is required for the user to run the backend.
- If Q4R_MOE_TAIL_INIT absent, inspect actual ubatch/compact geometry; if clone_skipped=0, inspect native rollback capability/replay; never label a non-dispatched fast path as measured. Q4R_ROCBLAS_PATH verifies local catalog, not real vision regression.

## Deeper profiling, separately

Normal logs establish live net performance and high-level stage attribution. For targeted diagnosis use existing opt-in Q4R_TRACE_GRAPH=1 (graph construction, can be verbose), Q4R_TRACE_BACKEND=1 (bounded host dispatch samples, not graph replay counts), STRIX_GPU_TIMELINE=16 (device timeline), STRIX_SPEC_TIMING=1 (verbose CPU pass) and separate bitwise checks. Never compare profiled/check-mode rates with normal rates. Graph-disabled checks deliberately synchronize and must not run by default. See benchmarks/PROFILING.md and BENCHMARK_PROTOCOL.md.

## Validation state

Native source gates and host fixtures PASS at latest inspection. Test12 corrected HIP build and actual native header probe, real device parity and timing still open. No measurements in this document. Test10/11 failed native MTP profile gate rather than exporting a misleading candidate; Test12 normalization must prove success in real native header probe before operator delivery.

## Test13 paired QSA and long-run context summaries

New default marker Q4R_QSA_PAIR_DEFAULT schema=1 family=0/1/2 enabled=0/1 is configuration. Q4R_QSA_PAIR_DECODE active=1 blocks=... queries=... keys_per_wave=2 is actual host dispatch, bounded once per width per process; not proof of graph replay counts or kernel time. Q4R_QSA_PAIR_DECODE_CHECK pass=1 queries=... is actual original-v3 whole-score byte comparison in separate graph-disabled diagnostic. Prior Wave32 marker emitted as parent path evidence. Pair only inside existing single-sequence/layout/RDNA3.5 guard, 8192..65536 block keys and 1..4 queries. Q4R_QSA_PAIR_DECODE=0 restores previous Wave32. Existing STRIX_IDXD_BENCH disables the fast paths; do not combine with throughput. Use actual block counts, not occupied context as proxy.

The numeric support report keeps bounded 32 recent final/progress/server-window samples plus weighted final-event aggregates and weighted progress by ending occupied context. Buckets use exclusive upper bounds 16384,32768,65536,131072,170000,200000,226000,262144 and >=262144. Final rates use sum(timed gen-1)/sum(gen duration), sum(timed processed prompt)/sum(prompt duration); zero duration excluded, weighted acceptance accepted/drafted, cache fraction cached/(cached+processed), mean accepted per verify. Progress uses sum(interval tokens)/sum(interval wall time), plus min/max interval rates; do not add these to final-event rates. Context is ending occupied count; event may cross a bucket; this is observational, not controlled start-context benchmark. No request identities, duplicate raw log lines cannot be deduplicated. Existing CPU window timing is not exclusive GPU timing. No new sync or logs for aggregation, performed offline. No real data or measured overhead yet.

## Test13 offline fault triage (2026-12-09)

Client commit 3f5800b adds log_triage.py to support_report.py; 97 client tests PASS, no change to packaged binary. Exact PathFix success/local/replaced (schema 1 or 2), preflight error and numeric engine-load Win32 error; observational model-loaded/listening, model-load failure, HIP/CUDA error, OOM, Windows C0000005 and nearby rocblas.dll + LoadLibraryFilePreload within 32 lines. Store last preceding numeric context/gen, last observed stage, launch count, latest 16 fault observations, counts. No arbitrary error/path/stack text copied. Nearby strings are not proof of causal stack, numeric context is not a failure snapshot; external signatures may occur in generated text. No detected signatures is not proof of crash-free execution. Multiple launcher markers may indicate different processes or copied logs; totals then mix sessions. Use a single private log from model load through final request or crash. Preserve exact model/settings privately and original log. [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md).

Test12 and Test13 native/portable CI now PASS, actual synthetic header probes executed. Test13 normal hardware logging, GPU parity and performance still NOT_RUN.
