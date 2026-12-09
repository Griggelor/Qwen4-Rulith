# Qwen4-Rulith

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo gfx1151 and existing Unsloth Studio.

## Current development — 2026-12-09

Active branch [test13-qsa-pair-decode](https://github.com/Griggelor/Qwen4-Rulith/tree/test13-qsa-pair-decode). [START_HERE](docs/START_HERE.md) and [STATUS](docs/STATUS.md) are authoritative. Test13 adds paired-key QSA Wave32 decode, width-specialized LDS, strict per-width checks, and weighted long-run telemetry, cumulative over Test12. Both Test12 and Test13 corrected native builds are running at last inspection. Source gates PASS; Test13 host/client/portable probes pending. Test10/11 native builds PASS but their native MTP profile probes failed, preventing portable delivery. Test09 latest complete CI portable; Test02-PathFix operator-confirmed fallback. No new measured GPU speed or ready Test12/Test13 ZIP.

## Scope

- Qwen4-35B-A3B Q8_0 GGUF primary: >=50 output t/s at ~200K occupied in 262144 window, 60–80 desired, not measured.
- Flash-Next standard GGUF, mixed and existing EXL3 regression; no Qwen4 EXL3 release requirement. Native guards on actual shape/type, no requantization/sampling/context change.
- Complete ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required, mandatory PathFix. No install/scripts/SDK/old runtime/GUI replacement.
- Stable multi-hour coding, QSA/PLE/MoE, compatible MTP/DFlash2 and separately guarded dual/NPU research.
- Immutable Rulith v0.9.0 source lock, exact patched source and CI proof. Host/CI results are not GPU tests. Independent rollback packages; no stable release or private data published.

[Runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) · [Portable delivery](docs/PORTABLE.md) · [Development contract](AGENTS.md) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
