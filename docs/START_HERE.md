# START HERE — Qwen4-Rulith handover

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

Test02 portable CI 48092940493 PASS; operator reported working Qwen4 generation ~52 t/s at low context. The main branch and Test02 remain frozen. This experimental branch implements the first opt-in single-slot measured scheduler; see [optimization roadmap](OPTIMIZATION.md), [status](STATUS.md) and combined build [48097037847](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48097037847) (scheduler plus MTP history fast path). Do not ask the operator to test intermediate engine-only artifacts. Build, audit and assemble a complete separate portable candidate before handoff; ensure no-install activation of the chosen profile. Model/head/KV and actual context not yet verified. GPU, long context, cache and Flash-Next regression gates remain NOT_RUN. New adaptive matrix and structured support summary are optional developer tools, not operator dependencies. Compare fixed1–4, adaptive and off with same target bytes and compatible head at 8K/200K; separate profiling, greedy smoke and sampled correctness. Do not equate compile PASS with GPU PASS.
