# Qwen4-Rulith

Independent Rulith-based llama.cpp HIP backend for native Unsloth Studio compatibility.

## Scope

Build an independently distributable native Windows x64 HIP engine for AMD Strix Halo (gfx1151), initially focused on Qwen4-35B-A3B. Keep Unsloth Studio as the existing harness and preserve the original engine as an independently selectable fallback. No new GUI, model manager, training pipeline or agent platform.

## Targets (not achieved benchmarks)

- At least 50 output tokens/s, ideally 60–80, at approximately 200,000 actually occupied context tokens in a 262144-token window.
- Correct sparse QSA/indexer execution, updated compatible MTP head and adaptive draft scheduling.
- Primary model and acceptance target: Unsloth Qwen4-35B-A3B Q8_0 GGUF, without requantization. EXL3 is deferred and not a release requirement.
- Native Windows ZIP with required redistributable runtime components and no compiler/SDK required on the target machine.
- Stable multi-hour coding workloads and no functional regression of the existing Flash-Next path.

## Development status

P1 — graph and HIP backend instrumentation implemented and compiled; baseline packaging and fixture tests pass. Instrumented packaging audit passed; gated engine-only diagnostic artifact build is being validated. Full runtime redistribution, real GPU measurements, Unsloth integration and performance acceptance remain open. No performance claims.

Candidate engine source: [Rulith llama.cpp](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937), pinned by the [Rulith v0.9.0 patch manifest](https://github.com/rulith-dev/rulith-inference/blob/v0.9.0/bootstrap/UPSTREAM.json). This is a candidate reproducible baseline, not a verified match to an existing installation.

**Start with [the handover guide](docs/START_HERE.md)**, then [current development status](docs/STATUS.md) and [contributor instructions](AGENTS.md).

## Independence and licensing

This is an independent project, not an official Rulith or Unsloth product. Upstream code and third-party components retain their respective licenses and notices. No model weights or private production logs are distributed. Runtime redistribution and dependency licensing must be verified before binary releases.

First engine-only diagnostic artifact verified: [CI 48080044176](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176), [artifact 16178029759](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176/artifacts/16178029759). See [hardware preflight](hardware/README.md). Local matching runtime and GPU tests still required.
