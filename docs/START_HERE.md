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

Test02 portable CI 48092940493 PASS; operator reported working Qwen4 generation ~52 t/s at low context. The main branch and Test02 remain frozen. This experimental branch implements the first opt-in single-slot measured scheduler; see [optimization roadmap](OPTIMIZATION.md), [status](STATUS.md) and consolidated automatic-profile build [48100199256](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48100199256) and [portable pipeline 48100799335](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48100799335). Do not ask the operator to test intermediate engine-only artifacts. Build, audit and assemble a complete separate portable candidate before handoff; ensure no-install activation of the chosen profile. Model/head/KV and actual context not yet verified. GPU, long context, cache and Flash-Next regression gates remain NOT_RUN. New adaptive matrix and structured support summary are optional developer tools, not operator dependencies. Compare fixed1–4, adaptive and off with same target bytes and compatible head at 8K/200K; separate profiling, greedy smoke and sampled correctness. Do not equate compile PASS with GPU PASS.

Current fixture evidence: 44 Windows benchmark/client tests, independent C++ profile policy scenarios and Linux/Windows portable fixtures PASS. Native HIP build and portable packaging in progress; no Echtsystem test or new portable ZIP confirmed. The two experimental fast paths auto-activate only for the guarded loaded Q8 target/head and MTP-only single slot; QSA flags observed, not forced. See STATUS.md for exact run IDs and limitations.

- Corrected engine source build [48102399511](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102399511) pinned to ef4df01 (no C++ difference from b4acccb; CRLF evidence correction and fail-fast gates only). Independent policy CI [48102399521](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102399521) started. Portable Test03 pin now targets corrected engine run, not earlier 48100199256. Fixed5–7 added to benchmark tooling only, existing production automatic cap remains 4. Client CI pending. No new GPU claims.
Prior portable workflow links above are historical; use current pinned run in portable/test03-build.json.

## Test04 consolidated checkpoint — 2026-12-08
- Test03 independently completed: native [48102399511](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102399511) PASS; complete portable [48102592547](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102592547) PASS, artifact [16190466541](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48102592547/artifacts/16190466541), SHA-256 of outer Actions ZIP 675711a9c2ec1354759ae9ba66899d4857527ae19f7e049661150c5468b18150; expires 2026-12-15 16:50 UTC. Test03 hardware NOT_RUN; Test02 remains only operator-reported working reference. Test03 branch documentation commit 6d4be55. Do not mix artifacts.
- Test04 independent branch: hc_mixed capture and compatibility guard 9a95e87; exact GGUF/tokenizer identity gates, standalone DFlash2 width1–7 and support marker 39549b5; opt-in compact anchor projection 817b8bc (OFF by default); explicit greedy/sampled workload comparison and suffix identity 66af69d (matrix schema5, direct schema3). Main unchanged. No model bytes downloaded or redistributed.
- [Client CI 48112724780](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48112724780) PASS, 54 tests in 0.090s, job 147641876212. [Independent policy CI 48112386825](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48112386825) PASS: 24 C++ profile cases, 14 C++ width/layout cases (row mapping only), 6 patch fixtures, 10 portable-policy fixtures, 10 Windows portable fixtures. These are not inference tests.
- Feature-only native [48110228427](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48110228427) and anchor-capable native [48112386666](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48112386666) IN_PROGRESS at inspection. All exact source replay, patch and post-patch hash gates passed in both. Anchor-capable job 147640660617 reached SDK installation/build. Compile, binary export and runtime smoke not yet verified for Test04. No Test04 portable ZIP yet.
- Next acceptance sequence: verify native build/export; verify actual approved drafter GGUF load, feature capture and nonzero draft counters; greedy same-target short/deep parity; controlled MTP vs standalone DFlash2 width sweep and anchor off/on A/B; sampled replay/quality; QSA/IndexShare actual dispatch and 200K context; long-running agentic coding/cache and Flash-Next regression. Dual MTP+DFlash2 topology (DMTP) remains NOT_IMPLEMENTED. Do not infer speed from compact row count or Gufo cross-engine numbers. Do not request intermediate operator tests; deliver separate complete portable candidate only after build and reviewed packaging. No silent sampling/weight/context changes.

## Test04 complete portable candidate preparation
New distinct workflow .github/workflows/windows-test04-portable.yml and portable/test04-build.json pin native run 48115446250 at exact engine source 1ab23456e27c46a96148edd5d340686577d4548c. Packaging uses the exact reviewed candidate export policy from that source (unchanged by client/fixture commits), rechecks run/repo/branch/workflow/commit, artifact digest and complete dependency/patch/notice fingerprints, then repeats the complete Windows runtime packaging and isolated version smoke. Version-aware candidate gate now rejects mismatched Test03/Test04 branch or arbitrary artifact/workflow; separate Test04 ZIP and audit name. Test03 branch/package untouched. No weights or external drafter files bundled, no install required. Standard MTP profile retained; DFlash2 optional, actual installed Unsloth DFlash2 selection not yet proven. Native/portable success and real GPU remain distinct; do not hand off until full candidate gates pass. Previous first fixture run 48115446236 failed because two edits matched profile extraction, corrected in 790cf0d; repeated policy CI 48115747273 PASS and benchmark CI 48115747528 PASS. This was fixture-only, not a bypass of native source/patch evidence.
