# Qwen4-Rulith

**Latest complete Windows diagnostic:** [Test18 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272) — QSA restore fix, explicit embedded MTP, role-aware QSA logging; native and portable CI PASS, physical GPU NOT_RUN. See [Portable](docs/PORTABLE.md) for fingerprints. Test16 and Test17 remain independent references.

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo gfx1151 and existing Unsloth Studio.

## Current development — 2026-12-11

[Renewed Strix Halo performance research and ranked offline development](docs/PERFORMANCE_RESEARCH_2026-12-10.md) — HC/GDN, exact QSA baseline correction, dense verification, suffix proposals and hardware cache experiments. Test16 remains unchanged. [Current R1–R7 implementation checkpoint](docs/DEVELOPMENT_R1_R7.md): Actual HC/GDN, full dense Q8/quantizer, lossless i8 Q8 and native QSA A/B compile PASS; HC/GDN actual graph host PASS; linked Linux suffix actual API 2400 cases and full boundary 81 measurements PASS; GDN/HC allocation-copy dependency host PASS (432/144); Windows HIP linked job running at inspection; device NOT_RUN.

**Test18 qualified diagnostic:** restore fix, embedded MTP, role-aware QSA and stricter qualification tooling. Native and portable CI PASS; corrected 205 client tests PASS, physical GPU NOT_RUN. See [review remediation ledger](docs/REVIEW_REMEDIATION_2026-12-11.md). Test16 remains the experimental Top-K reference (CI PASS, physical GPU NOT_RUN).

- [Download complete Test16 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) (byte-identical inner ZIP, expires 2027-01-09 20:03:04 UTC)
- [Test15 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470)
- [Test14 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)
- [Test13 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735)
- [Consolidated real-system test guide](docs/ECHTSYSTEM_TEST.md)
- [Test12 independent portable fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973)
- [Current status, exact hashes and provenance](docs/STATUS.md)
- [Current handover](docs/START_HERE.md)

Active branch [test16-topk-ties](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties). [Experimental ordered tie scan](docs/TOPK_TIE_SCAN.md), sanitized GPU timeline analysis, independent [INT4 calibration research](docs/INT4_QUANTIZATION_RESEARCH.md). Test16 native/portable CI PASS; 189 benchmark client tests PASS, including cache trajectory A/B comparison, portable runtime identity and Q8 payload analysis; multi-domain research 17 tests PASS (all8 selected under strict synthetic gate). Selective calibration CI PASS and dynamic pack native compile PASS; fixture job PASS: 14 tests and 8 synthetic files (2 raw sidecars and 6 packed fixtures). Preserve previous pins.

Additional isolated [four-arm expert planner research](research/expert_plan/README.md) and [QSA metadata/ordered expansion/combined pipeline research](research/qsa_metadata/README.md): host and pinned Windows compile PASS, physical GPU NOT_RUN; see current STATUS. [Actual host GGML graph study](research/qsa_graph/README.md): broad fusion blocked, narrow chains host-feasible only; actual HIP schedule/parity/timing NOT_RUN. Production Test16 unchanged.

## Scope

- Qwen4-35B-A3B Q8_0 GGUF primary: >=50 output t/s at ~200K occupied in 262144 window, 60–80 desired, not measured.
- Flash-Next standard GGUF, mixed and existing EXL3 regression; no Qwen4 EXL3 release requirement. Native guards on actual shape/type, no requantization/sampling/context change.
- Complete ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required, mandatory PathFix. No install/scripts/SDK/old runtime/GUI replacement.
- Stable multi-hour coding, QSA/PLE/MoE, compatible MTP/DFlash2 and separately guarded dual/NPU research.
- Immutable Rulith v0.9.0 source lock, exact patched source and CI proof. Host/CI results are not GPU tests. Independent rollback packages; no stable release or private data published.

[Runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) · [Portable delivery](docs/PORTABLE.md) · [Development contract](AGENTS.md) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
