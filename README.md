# Qwen4-Rulith

> **Current development (2026-12-09):** The active cumulative work is on [test13-qsa-pair-decode](https://github.com/Griggelor/Qwen4-Rulith/tree/test13-qsa-pair-decode). Read its [current handover](https://github.com/Griggelor/Qwen4-Rulith/blob/test13-qsa-pair-decode/docs/START_HERE.md) and [current status](https://github.com/Griggelor/Qwen4-Rulith/blob/test13-qsa-pair-decode/docs/STATUS.md) before resuming. Main preserves the original Test02 source/build baseline; the information below is historical, not the current development checkpoint. No engine source or artifact pin changed by this documentation pointer.

**Latest complete portable diagnostic:** [Test13 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735) (CI PASS, expires 2026-12-16 18:07:37 UTC). [Real-system test guide](https://github.com/Griggelor/Qwen4-Rulith/blob/test13-qsa-pair-decode/docs/ECHTSYSTEM_TEST.md). Actual GPU performance, parity and stability NOT_RUN. [Test12 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973).

Independent Rulith-based llama.cpp HIP backend for native Unsloth Studio compatibility.

## Scope

Build an independently distributable native Windows x64 HIP engine for AMD Strix Halo (gfx1151), initially focused on Qwen4-35B-A3B. Keep Unsloth Studio as the existing harness and preserve the original engine as an independently selectable fallback. No new GUI, model manager, training pipeline or agent platform.

## Targets (not achieved benchmarks)

- At least 50 output tokens/s, ideally 60–80, at approximately 200,000 actually occupied context tokens in a 262144-token window.
- Correct sparse QSA/indexer execution, updated compatible MTP head and adaptive draft scheduling.
- Primary model and acceptance target: Unsloth Qwen4-35B-A3B Q8_0 GGUF, without requantization. EXL3 is deferred and not a release requirement.
- Portable Windows ZIP containing complete hip/ and sibling .kpack/ runtime. Extract and select hip in Unsloth; no installation, scripts, compiler, SDK or reuse of old backend files.
- Stable multi-hour coding workloads and no functional regression of the existing Flash-Next path.

## Development status

P1 — graph and HIP backend instrumentation implemented and compiled; baseline packaging and fixture tests pass. Engine-only Test01 is not a suitable operator delivery (missing hipblas.dll when selected directly). Portable Test02 packaging is running independently of engine compilation. Real GPU measurements, Unsloth integration and performance acceptance remain open. No performance claims.

Candidate engine source: [Rulith llama.cpp](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937), pinned by the [Rulith v0.9.0 patch manifest](https://github.com/rulith-dev/rulith-inference/blob/v0.9.0/bootstrap/UPSTREAM.json). This is a candidate reproducible baseline, not a verified match to an existing installation.

**Start with [the handover guide](docs/START_HERE.md)**, then [current development status](docs/STATUS.md) and [contributor instructions](AGENTS.md).

## Independence and licensing

This is an independent project, not an official Rulith or Unsloth product. Upstream code and third-party components retain their respective licenses and notices. No model weights or private production logs are distributed. Runtime redistribution and dependency licensing must be verified before binary releases.

First engine-only diagnostic artifact verified: [CI 48080044176](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176), [artifact 16178029759](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176/artifacts/16178029759). Historical artifact only; do not select it in Unsloth. See [portable delivery](docs/PORTABLE.md) and [CI 48092081636](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48092081636).
