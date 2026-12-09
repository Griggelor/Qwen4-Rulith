# Qwen4-Rulith

> **Archived delivery checkpoint (2026-12-09):** Test12 corrected native [48356615465](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48356615465) and portable [48369503962](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962) PASS, all 28 actual synthetic header/CLI probes, exact PathFix and ZIP closure. [Complete Test12 fallback ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973), outer SHA256 6af30a1773cc1b1ae58b82cc42b8f8d2c9ca0ceb248782ae806afa9b13da2298, 149491517 bytes, expires 2026-12-16 18:07:41 UTC. Inner ZIP SHA256 a613b9ce1f2210bf5bad626e38d81dc8ee51fd88e1bf071c67e9f89f4a743e52. Exact pin 11a0a3b0f246fc1aafa17ef88d084c5e2cfd30c5 unchanged. Test13 is the current preferred cumulative [candidate](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735); see [current status](https://github.com/Griggelor/Qwen4-Rulith/blob/test13-qsa-pair-decode/docs/STATUS.md) and [operator test guide](https://github.com/Griggelor/Qwen4-Rulith/blob/test13-qsa-pair-decode/docs/ECHTSYSTEM_TEST.md). Actual GPU test NOT_RUN. Historical observations below superseded.

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo gfx1151 and existing Unsloth Studio.

## Current development — 2026-12-09

Active cumulative branch [test12-decode-observability](https://github.com/Griggelor/Qwen4-Rulith/tree/test12-decode-observability). [START_HERE](docs/START_HERE.md) and [STATUS](docs/STATUS.md) are authoritative. Test10/11 native builds PASS but their native MTP profile probes failed, preventing portable delivery. Test12 corrects the local explicit CLI admission, optimizes sampler cloning and large-prefill MoE descriptor writes, and adds default bounded runtime logs. Latest corrected native build [48356615465](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48356615465) running; host/portable fixtures PASS. Test09 is the latest complete CI portable candidate, Test02-PathFix operator-confirmed fallback. No new measured GPU speed or ready Test12 ZIP.

## Scope

- Qwen4-35B-A3B Q8_0 GGUF primary: >=50 output t/s at ~200K occupied in 262144 window, 60–80 desired, not measured.
- Flash-Next standard GGUF, mixed and existing EXL3 regression; no Qwen4 EXL3 release requirement. Native guards on actual shape/type, no requantization/sampling/context change.
- Complete ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required, mandatory PathFix. No install/scripts/SDK/old runtime/GUI replacement.
- Stable multi-hour coding, QSA/PLE/MoE, compatible MTP/DFlash2 and separately guarded dual/NPU research.
- Immutable Rulith v0.9.0 source lock, exact patched source and CI proof. Host/CI results are not GPU tests. Independent rollback packages; no stable release or private data published.

[Runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) · [Portable delivery](docs/PORTABLE.md) · [Development contract](AGENTS.md) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
