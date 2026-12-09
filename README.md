# Qwen4-Rulith

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo (gfx1151), compatible with existing Unsloth Studio.

## Current development

Active cumulative branch: [test11-moe-compact](https://github.com/Griggelor/Qwen4-Rulith/tree/test11-moe-compact). Read [START_HERE](docs/START_HERE.md) and [STATUS](docs/STATUS.md) first. Test09 is the latest complete CI-verified portable candidate; Test10/11 native builds are in progress at the 2026-12-09 checkpoint. Test11 portable gate and native MoE profile probe are prepared; Linux/Windows portable fixtures and benchmark client tests PASS. No new package until exact native export and immutable pin. Test11 qualification uses explicit auto-profile-moe and auto-profile-moe-check phases. No optimized GPU performance claim.

## Scope and targets

- Qwen4-35B-A3B Q8_0 GGUF: >=50 output tokens/s at ~200,000 actually occupied tokens in a 262144 window; 60–80 desired, not measured.
- Keep existing Flash-Next standard GGUF, mixed and EXL3 paths intact; share applicable QSA, PLE and MoE optimizations using real model/tensor/geometry guards. Qwen4 EXL3 deferred.
- Correct sparse QSA/indexer execution, updated compatible MTP head, net-throughput adaptive scheduling, DFlash2 and separately guarded dual experiments.
- Portable ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required. No installation, scripts, SDK, old runtime files or new GUI/agent platform.
- Stable multi-hour coding, exact cache/rollback correctness and Flash-Next long-context vision regression.

## Evidence and independence

Rulith v0.9.0, immutable [source lock](source-lock.json), reviewed patch specs and build/export evidence. This identifies the reproducible baseline, not a byte-identical installed engine. Prior versions and their exact pins are independent rollback references. Build and host fixtures are not GPU tests. Test02 is the operator-confirmed baseline; no controlled 200K result. No stable release tag, model weights or private production logs. Upstream and third-party licenses/notices retained; limited diagnostic redistribution is documented, not blanket license clearance.

[Latest complete Test09 artifact](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48346359727/artifacts/16306304760) (expires 2026-12-16). Do not request intermediate operator tests. See [portable delivery](docs/PORTABLE.md), [development contract](AGENTS.md), [benchmark protocol](docs/BENCHMARK_PROTOCOL.md) and [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
