# Test58 verification

[Current evidence](../../docs/STATUS.md) · [Changes and switches](../../docs/BUILD58.md) · [Device protocol](../../docs/BENCHMARK_PROTOCOL.md) · [Private comparisons](EXPERIMENTS.md) · [Windows recipe](../../.github/workflows/test58.yml)

## Reproduction

Use this branch for the checks. The binary identifies the [original engine commit](https://github.com/Griggelor/Qwen4-Rulith/commit/c36e211082dcaf8df2368d62f2ec30fbced13fe8). Later verification and documentation commits use the same staged source hashes. The native recipe stages the pinned Rulith engine and the earlier overlays through Test57 in order, applies [the Test58 patch](../../research/test58/engine.patch), rechecks all [131 input records](../../research/test58/expected.json) and uses the pinned SDK. Never apply the synthetic admission change to the portable tree.

| Workflow | Scope |
| --- | --- |
| [Host](../../.github/workflows/test58-host.yml) | Exact staged sources, sanitizer and regression controls. The new standalone tests cover exact token periods, timing per emitted token, Muse warm-up and pause behavior, separate pool budgets and boundary cases. |
| [Windows CPU](../../.github/workflows/test58-cpu.yml) | Synthetic Muse sampling, Nano MTP, cache and previous replay controls. |
| [Runtime](../../.github/workflows/test58-runtime.yml) | CPU oracle and unavailable-provider behavior. Real NPU execution requires supported hardware and a separate test. |
| [Field regressions](../../.github/workflows/test58-field.yml) | Generated model fixtures, end tokens, streaming, disconnect, real approved DFlash2 file digests and header geometry. The startup probes use synthetic target and MTP headers. |
| [Text prefill](../../.github/workflows/test58-prefill.yml) | Synthetic Nano on Windows CPU. Two shorter uncached lengths with and without MTP. A separate 130,000-token input and a follow-up with MTP. |
| [Nano vision](../../.github/workflows/test58-vision.yml) | Unmodified staged source, synthetic target and small generated LLaVA projector. Two generated PNGs exercise the actual media pipeline. Short greedy equality uses a cold target reference. The long test checks retention, image work and lack of truncation without a separate cold target comparison. |
| [Nano guard](../../.github/workflows/test58-guard.yml) | Disposable CPU build with only the exact family admission changed for the tiny synthetic dimensions. The grammar repeats a 157-token block. Test reasoning and ordinary text, direct and streamed MTP, recovery, shadow and rollback. `Q4R_PROFILE=0` means this cannot establish the cause of the private lookup loop. |
| [Flash image route](../../.github/workflows/test58-tiny.yml) | Small disposable models and modified admission for the two-head exercise. Five greedy outputs against cold references, image reuse, routing at temperature 0.6, opt-out and return to text. |
| [Windows HIP](../../.github/workflows/test58.yml) | Compile and export a complete Studio package. Run CPU smoke tests on the extracted Windows distribution. GPU kernels are compiled for gfx1151. |
| [Independent audit](../../.github/workflows/test58-audit.yml) | Fetch the original archive and separate build record again. Verify digests, source composition, carried files, notices, build markers, eight libraries and local PE imports. Dynamic loading still needs a device test. |
| [Ten versions](../../.github/workflows/test58-packages.yml) | Verify both ZIP layers and internal manifests for Test45, 48, 49, 52 through 58. Compare greedy synthetic Muse and Nano outputs, F16 and Q8 caches and direct versus MTP. Compare asymmetric F32 across versions with attention mode fixed. Run additional CPU checks on the actual Test58 launcher. |

Run these controls from the repository root with Python assertions enabled. Use a staged source directory as in the workflows. The short image command accepts the extracted Windows launcher. The guard command requires the isolated test server. No local setup is required to use the Studio package.

```text
python verification/analysis58/report.py --test
python verification/analysis58/experiments.py --self-test
python verification/analysis58/replay.py work/rulith/src/llama.cpp
python verification/test38/fixture.py verification/analysis58/nano_vision.py version58/hip/llama-server.exe
```

Archive checks require GitHub Actions access to the pinned artifacts while retained. A fresh rebuild has its own build identity and needs separate pins. The package manifest describes the export step. The status log records subsequent tests.

## Measurement boundaries

A warning only records a repeated token sequence. A guard limit bounds cost but may leave a partial answer. Test a new request on the same slot and inspect the actual completion quality. The private control set includes observation only, target only and lookup disabled. An explicit seed may change the route.

Treat the memory calculation as a decision model. Host and device observations can refer to shared memory. Keep independent reserves and validate actual head activity. Pool minima are sparse observations. Record peak demand independently. Muse row buckets are cumulative. A synchronized timing run adds overhead. No private prompts, images, raw logs, weights or local paths belong in Git.
