# P1 GPU profiling using existing Rulith instrumentation

The pinned engine already implements STRIX_GPU_TIMELINE in ggml-cuda.cu lines 2874–3029: GPU wall-clock timestamp kernels are included in HIP graph capture; every Nth eligible evaluation is read back with a stream synchronization. Its 100 MHz clock assumption and estimated timestamp overhead are upstream implementation details. It is an intrusive diagnostic, not production throughput. Prefer this to adding synchronization around every op. Run on a dedicated single-GPU, single-slot server, never the active Unsloth instance. Inspect the installed engine identity: historical revisions may not support these flags.

Run six separate diagnostic sessions (8,192 and 200,000 occupied prompt tokens, MTP off / fixed1 / fixed2). Keep exact same Q8_0 shards, effective cache types, loader flags and sampler settings. Launch using the already verified server command, setting environment before launch:

    $env:STRIX_GPU_TIMELINE = "16"
    $env:STRIX_GPU_TIMELINE_PRINT = "8"
    $env:STRIX_GPU_TIMELINE_ROWS = "64"
    $env:STRIX_GPU_TIMELINE_CHAINS = "1"
    $env:STRIX_GPU_TIMELINE_NAMES = "1"

Capture server stderr as a UTF-8 log. On Windows PowerShell 5.1 use a separate launch process with native stderr redirection or convert the resulting log to UTF-8 before parsing. Do not mix prompt and decode phases blindly: the first-node row count is an upstream filter, not an actual phase guarantee. For diagnostic runs on our patched engine optionally enable Q4R_TRACE_GRAPH and Q4R_TRACE_BACKEND separately. Do not activate STRIX_SKIP_OPS, STRIX_SKIP_NODES or STRIX_AB in reference runs. Do not use STRIX_REPEAT or STRIX_REPEAT_FILE until baseline evidence exists. No extra profiling SDK needed if the installed revision has this implementation.

Run direct_bench.py with --contexts 8192 (or 200000), the actual identities, --mtp off/fixed1/fixed2 as appropriate, same corpus and verified server settings. Use a separate diagnostic capture for each configuration; warmup may also appear in logs. The existing direct benchmark warmup is the smallest requested context and not distinguishable in timeline summaries; preserve this limitation and use per-run boundaries. Do not interpret aggregate timeline blocks as per-token timing. Parse the saved log:

    python benchmarks/parse_gpu_timeline.py --log profile.log --out profile.json --context 200000 --mtp off --engine ENGINE_HASH

Parser keeps each report block separate, full op/shape/name/fusion classes, first-op sums and negatives; rejects malformed/orphan/missing/inconsistent reports within the printed rounding tolerances. It does not infer a semantic Indexer cost from MUL_MAT or classify fused-chain cost as a single kernel. Review named classes and chains alongside graph traces. No raw log lines or local paths emitted; tensor names are retained, so inspect before sharing. Missing timeline output is NOT_RUN/unsupported until proven otherwise, not zero GPU cost.

STRIX_NODE_TIMING (presence even if set to 0) requires GGML_CUDA_DISABLE_GRAPHS=1 and records events around dispatches, then synchronizes per graph. Use only a separate diagnostic if necessary; top-24 summary omits classes. STRIX_REPEAT_FILE can estimate in-graph marginal costs by repeating safe chains, but changes workload, and is not an output-correctness or production benchmark. Keep off in initial comparisons.

Before measuring real throughput in a fresh server process, remove all profiling env variables rather than setting presence-triggered flags to 0. Keep raw logs private. Actual GPU profiling, route timing and performance evidence remain NOT_RUN until hardware execution.
