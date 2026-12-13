# Test19 — physical qualification order (2026-12-13)

**Script-free Test19 profile work (2026-12-13).** [Separate native profile wrapper](../research/test19_profiles/) implements 21 allowlisted isolated profiles, explicit conflict checks, process-only settings, unchanged PathFix child/argv/stdout and atomic Windows job assignment with kill-on-close. Actual Windows fake-child CI and Linux policy tests pending; no engine/profile ZIP yet, no claim of Studio compatibility or real activation. Requires actual Test19 portable export and a separate pinned derivative audit. Frozen Test19 and Test18 unchanged. Ranked-shadow successor [49109250121](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109250121) complete host/actual memory and graph compile SUCCESS; actual device key reuse remains unimplemented.

Test19 is a frozen diagnostic build, not a promoted optimization profile. Source run 49106884807, final source manifest SHA256 7eb245b4421a912d641b55617b5ba9ad1e3e865f5acfd70094d22e6ea35d5749. Portable run 49108698707; 44 fixtures PASS, actual export and ZIP still pending at inspection. No operator-side installation or scripts. Keep Test18 and the existing backend. No speculative performance claim.

## Controlled comparison

A. Test18 and Test19 all new switches OFF: first require equivalent startup, prompt/append/restore and greedy outputs on same model/KV/head. Compare AR and embedded MTP fixed2 at equal occupied context; target 128K then 200K with actual prompt occupancy, not allocated window. At least 3 repeats and >=512 generated tokens per timed workload; record prefill and decode separately. Compare the natural sampled coding task (temperature .6 and presence 1.5 as observed) separately from deterministic parity. Same task/seed/sampling configuration for each matched comparison. Existing Test18 evidence is not a matched baseline.

B. Developer-controlled single candidate / required dependency group first. All flags below set to 1 only in isolated process; other experimental flags remain OFF. Do not prescribe global environment changes, user scripts or unqualified automatic defaults. A complete portable preselected experiment profile or supported Studio-local environment control is required for script-free operator A/B, not yet established. Do not ask the operator to build an engine.

| Priority | Candidate | Opt-in(s) | Evidence to require |
|---|---|---|---|
| 1 | Target expert planning | Q4R_EXPERIMENTAL_Q8_DIRECT_SCAN | Q4R_Q8_DIRECT_SCAN launch, existing planner/output checks, actual same workload |
| 2 | Shared expert late tail | Q4R_EXPERIMENTAL_HC_LATE_TAIL, Q4R_EXPERIMENTAL_HC_LATE_TAIL_DEPS | native tail and dependency markers, paired and baseline comparisons |
| 3 | GDN | Q4R_EXPERIMENTAL_GDN_ALPHA, Q4R_EXPERIMENTAL_GDN_ALPHA_DT_DEP | native alpha and DT dependency evidence |
| 4 | QSA | Q4R_EXPERIMENTAL_QSA_RANK; separately Q4R_EXPERIMENTAL_QSA_RANK_ORDER; separately Q4R_EXPERIMENTAL_QSA_POOL_VIEWS | native rank checks; bypass/graph markers are not GPU parity |
| 5 | Vision host overhead | Q4R_EXPERIMENTAL_MTP_VISION_HISTORY; separately Q4R_EXPERIMENTAL_MTP2_DEFER_HROW | actual skip marker, not only constructor admission |
| 6 | Plain selected mask | Q4R_EXPERIMENTAL_MTP_MASK_TILE | Q4R_MTP_MASK_TILE; _CHECK with graphs disabled before timing |
| 7 | Gather | Q4R_EXPERIMENTAL_MTP_SHARE_GATHER | Q4R_MTP_SHARE_GATHER active=1; _CHECK returns reference output and is not timed |
| 8 | Draft cap | Q4R_EXPERIMENTAL_MTP2_MARGIN_CAP; separately Q4R_EXPERIMENTAL_MTP_VISION_ADAPT | actual margin stop/cap choice; greedy-only vision adaptation, never combine initially |
| 9 | Width | Q4R_EXPERIMENTAL_QSA_PAIR_WIDE | actual dispatch at >4 query rows and native reference comparison |
| 10 | Cache rearm | Q4R_EXPERIMENTAL_QSA_CACHE_REARM | actual major tail edit removing all problematic cells, rebuild and parity; not ranked cache |

Read each research README for exact check flags, guards and limitations. Disable diagnostic checks for throughput. For Gather both variants must use GGML_CUDA_DISABLE_GRAPHS=1 (required by the candidate); do not attribute graph-disable penalty to the kernel. Current gather retains dense-mask generation and host synchronization. Check mode produces original output; actual candidate output parity and quality require a separate run. A missing marker does not establish no activation or fallback, and a bounded marker count is not dispatch frequency. If the necessary marker or comparable task/shape is absent, mark result NOT_ESTABLISHED rather than PASS. No automatic combined profile until individual evidence and composition parity pass.

C. MTP fixed1/2/3/4 at matched occupied context and task; compare accepted prefix, wall per cycle and output quality. Do not choose depth from acceptance alone. At Test18 observed 2.19 tokens/cycle, 50/60/80 t/s requires approximately 43.8/36.5/27.4 ms per cycle, versus 64.155 ms sampled wall. Target verification dominated (~76%). Those are planning budgets, not projected speedups.

D. End-to-end: real vision append with image retained, tail removal, rejection/rollback, EOS/cancel, original restore reproduction, repeat long context at actual 200K, long stability, Flash-Next text/vision regression. All current new experimental physical gates NOT_RUN. Ranked cache shadow is a separate post-Test19 source observation only; do not time shadow mode or infer physical cache hits.

Record actual activated options, model/head hashes locally, occupied context, seed, prompt/generation counts, per-run elapsed time, acceptance by position, candidate admission/launch/check evidence, task outcome and failures. No raw private logs in public Git. Stop if model output or stability deviates, return to known Test18 backend.
