# Qwen4-Rulith

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo gfx1151 and existing Unsloth Studio.

## Current development — 2026-12-09

**Test14 complete portable candidate (native/portable CI PASS; real GPU NOT_RUN).**

- [Download complete Test14 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553) (expires 2026-12-16 20:24:05 UTC)
- [Test13 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735)
- [Consolidated real-system test guide](docs/ECHTSYSTEM_TEST.md)
- [Test12 independent portable fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973)
- [Current status, exact hashes and provenance](docs/STATUS.md)
- [Current handover](docs/START_HERE.md)

Active branch [test14-integer-reuse](https://github.com/Griggelor/Qwen4-Rulith/tree/test14-integer-reuse). Flash-Next Q8 routed reuse, RDNA3.5 QSA DPP reductions, exact INT4 research, compact tile-width sweep. [Hardware research and decisions](docs/HARDWARE_RESEARCH_2026-12-09.md). Native and portable CI PASS. Test12/13 remain independently pinned. Subsequent development: [Test15](https://github.com/Griggelor/Qwen4-Rulith/tree/test15-lowbit-reuse).

## Scope

- Qwen4-35B-A3B Q8_0 GGUF primary: >=50 output t/s at ~200K occupied in 262144 window, 60–80 desired, not measured.
- Flash-Next standard GGUF, mixed and existing EXL3 regression; no Qwen4 EXL3 release requirement. Native guards on actual shape/type, no requantization/sampling/context change.
- Complete ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required, mandatory PathFix. No install/scripts/SDK/old runtime/GUI replacement.
- Stable multi-hour coding, QSA/PLE/MoE, compatible MTP/DFlash2 and separately guarded dual/NPU research.
- Immutable Rulith v0.9.0 source lock, exact patched source and CI proof. Host/CI results are not GPU tests. Independent rollback packages; no stable release or private data published.

[Runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) · [Portable delivery](docs/PORTABLE.md) · [Development contract](AGENTS.md) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
