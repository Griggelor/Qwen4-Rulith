# Qwen4-Rulith

Independent Rulith-based llama.cpp HIP backend for native Unsloth Studio compatibility.

## Scope

Build an independently distributable native Windows x64 HIP engine for AMD Strix Halo (gfx1151), initially focused on Qwen4-35B-A3B. Keep Unsloth Studio as the existing harness and preserve the original engine as an independently selectable fallback. No new GUI, model manager, training pipeline or agent platform.

## Targets (not achieved benchmarks)

- At least 50 output tokens/s, ideally 60–80, at approximately 200,000 actually occupied context tokens in a 262144-token window.
- Correct sparse QSA/indexer execution, updated compatible MTP head and adaptive draft scheduling.
- EXL3 5.05 bpw support without silent requantization, following a reproducible GGUF baseline.
- Native Windows ZIP with required redistributable runtime components and no compiler/SDK required on the target machine.
- Stable multi-hour coding workloads and no functional regression of the existing Flash-Next path.

## Development status

P0 — source, licensing, build and integration baseline. No binaries, GPU test results or performance claims from this project yet.

Candidate engine source: [Rulith llama.cpp](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937), pinned by the [Rulith v0.9.0 patch manifest](https://github.com/rulith-dev/rulith-inference/blob/v0.9.0/bootstrap/UPSTREAM.json). This is a candidate reproducible baseline, not a verified match to an existing installation.

See [development status](docs/STATUS.md) and [contributor instructions](AGENTS.md) as they are established.

## Independence and licensing

This is an independent project, not an official Rulith or Unsloth product. Upstream code and third-party components retain their respective licenses and notices. No model weights or private production logs are distributed. Runtime redistribution and dependency licensing must be verified before binary releases.
