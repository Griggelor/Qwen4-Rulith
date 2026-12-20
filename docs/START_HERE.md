# START HERE — Qwen4-Rulith handover

> **[Active development](https://github.com/Griggelor/Qwen4-Rulith/tree/test53-profiles-npu-split)** · [Test53 · Flash Next, Muse and Nano](https://github.com/Griggelor/Qwen4-Rulith/blob/test53-profiles-npu-split/docs/TEST53.md) · [Start here](https://github.com/Griggelor/Qwen4-Rulith/blob/test53-profiles-npu-split/docs/START_HERE.md) · [Roadmap](https://github.com/Griggelor/Qwen4-Rulith/blob/test53-profiles-npu-split/docs/ROADMAP.md) · [Status](https://github.com/Griggelor/Qwen4-Rulith/blob/test53-profiles-npu-split/docs/STATUS.md) · [Portable packages](https://github.com/Griggelor/Qwen4-Rulith/blob/test53-profiles-npu-split/docs/PORTABLE.md). Test53 adds guarded model defaults, bounded branch trials and conditional GPU/NPU partitioning. [Test52](https://github.com/Griggelor/Qwen4-Rulith/tree/test52-branches-checkpoints-dual-prefill) remains the previous baseline. Real-model Radeon, NPU and Studio qualification remains pending. The historical baseline follows below.

This repository is the source of truth. Independent native Windows x64 HIP engine for AMD Strix Halo gfx1151, integrated into the existing Unsloth Studio custom llama.cpp backend. Original Rulith engine/Flash-Next and models must remain untouched. No new GUI, manager, training pipeline or agent framework.

## Goal and constraints

- Unsloth Qwen4-35B-A3B Q8_0 GGUF is the primary target (weight quantization); EXL3 deferred, not a gate. Preserve Flash-Next support including existing EXL3.
- At least 50 output tokens/s at ~200,000 actually occupied context tokens, ideally 60–80, 262144 window. No silent sampling, context or weight-precision changes. Correct QSA/Indexer, compatible official MTP head, adaptive draft scheduling by net output/time, stable multi-hour coding.
- Preserve verified direct-read loader behavior (--load-mode none --lazy-mode on-direct). Required portable ZIP: complete hip/ and sibling .kpack/. Extract and select hip in Unsloth, no install/script/SDK/Python or files from existing backend. Engine-only Test01 retired as delivery route. Keep parallel directories/rollback.
- Hardware acceptance: real gfx1151 with Q8 model. CI is Windows build/static/client evidence only. No private data, model weights, paths or prompts in public Git.

## Read in this order

1. [Current gate status and chronological evidence](STATUS.md)
2. [Development contract](../AGENTS.md)
3. [Source provenance and baseline](BASELINE.md) / [immutable source lock](../source-lock.json)
4. [Portable delivery](PORTABLE.md) / [Packaging and license gates](PACKAGING.md)
5. [QSA/MTP findings and trace patches](QSA_DIAGNOSTICS.md)
6. [Benchmark protocol](BENCHMARK_PROTOCOL.md) / [benchmark client](../benchmarks/README.md) / [GPU timeline profiling](../benchmarks/PROFILING.md)

## Code and workflow layout

- scripts/: dependency closure, staging, OpenMP source resolution, engine-only candidate and license evidence; tests alongside.
- portable/: exact audited engine and runtime packaging, independently published OpenMP, PE import/ZIP validation; current delivery path.
- hardware/: historical read-only PowerShell runtime checker/assembler; not required for portable delivery.
- instrumentation/: exact source-hash gated graph and backend trace specifications plus patch applicator/test. Apply only after immutable upstream source replay verification.
- benchmarks/: direct benchmark using exact token IDs and cold cache contract; dedicated local matrix runner; controlled A/B comparison; cache reuse/invalidation smoke; timeline parser preserving graph boundaries; no GPU claims.
- .github/workflows/: baseline, packaging, instrumented HIP build, native preflight, client tests. Earlier binary builds were local only; new gated engine-only diagnostic artifact workflow may publish only after reviewed fingerprint and smoke checks. No full runtime release.

## Resume here

Inspect latest Actions run(s) and job logs before changes; do not infer a GPU PASS from a build PASS. Update STATUS snapshot and append evidence. Current next gate: [portable Test02 CI 48092081636](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48092081636), download and verify complete ZIP after PASS, then operator extracts/selects hip and starts model in Unsloth. No user-side assembly/preflight scripts. See PORTABLE.md and STATUS.md. No further engine changes before measurements. Existing installed engine can be benchmarked now with benchmarks/run_matrix.py, without waiting for a candidate; profile if it has STRIX_GPU_TIMELINE. Benchmark schema 2 requires active MTP counters for MTP-on runs. Matrix schema 2 restores the pinned Rulith launch gates and rejects older schema-1 comparisons; use baseline then explicit ablations (see benchmark guide). Existing multi-slot adaptive scheduler does not establish one-slot adaptation. Test off/fixed1/fixed2 at 8192/200000 (then fixed3/fixed4 with the official Dec 7 updated Q8 sidecar; compare old/new head with unchanged target bytes) with identical effective settings, at least three repeats for throughput; expand to 17K, 32K, 64K, 128K, 170K and 226K. Profile separately from throughput. Measure actual occupied context and MTP acceptance/net output. Only then change QSA or MTP behavior, one isolated patch at a time; correctness/rollback before promotion.

Original baseline source is pinned release candidate, not identical to the user's earlier b11955-fa391c740 installation. Do not conflate. Current repo has no stable released ZIP, no hardware test results, no new MTP head or adaptive scheduler and no speedup claim. All acceptance targets remain open. First user startup failed in Windows loader before GPU due to engine-only delivery. See portable route; no stable release or GPU result yet.
