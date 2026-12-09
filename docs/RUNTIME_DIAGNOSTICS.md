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
