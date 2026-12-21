# Test59 verification

[Current evidence](../../docs/STATUS.md) · [Studio notes](../../docs/BUILD59.md) · [Memory calculation](../../docs/VRAM59.md) · [Private comparisons](EXPERIMENTS.md) · [Field protocol](../../docs/BENCHMARK_PROTOCOL.md)

## Reproducing the build

The native binary identifies [87ce97c](https://github.com/Griggelor/Qwen4-Rulith/commit/87ce97c88191b11e1ff9f9b36cdf7aab7af29d23). Use the matching versioned workflows on `test59-vram`. The [source lock](../../research/test44/source-lock.json) pins Rulith v0.10.0, engine `e71cd5c6`, ROCm `10.2.0a20260925` and gfx1151. The Test59 stage verifies its Test58 parent before applying the four-file delta. The [inventory](../../research/test59/expected.json) covers 132 files. Later evidence commits retain the same engine and build recipe.

| Workflow | What it establishes |
| --- | --- |
| [Windows VRAM controls](../../.github/workflows/test59-vram.yml) | Old and new C++ budget tests, Windows CPU server, real approved DFlash2 file selection with synthetic target and MTP headers, short PNG sequence. A DXGI probe on the runner only reports local adapter availability. |
| [Source and Linux tests](../../.github/workflows/test59-host.yml) | Hashed Windows delta on the pinned base, UBSan, principal scheduler and cache regressions, parser self-test, and extracted production placement methods with mock devices. |
| [DFlash2 tables](../../.github/workflows/test59-tables.yml) | Metadata and tensor shapes of both approved files. This is a separate input check. |
| [CPU suite](../../.github/workflows/test59-cpu.yml) | Generated model fixtures, cache and restart, Muse, Nano, Q8 and Flash controls, CPU loading of the pinned draft files. |
| [Nano vision and prefill](../../.github/workflows/test59-vision.yml) | Unmodified CPU server, synthetic Nano and projector, generated images, cold text and retained media at long context. |
| [Nano repetition](../../.github/workflows/test59-guard.yml) | Disposable CPU build with adjusted tiny family admission. Forced 157-token period, guarded reasoning, ordinary text, streaming and follow-up. |
| [Flash handoff](../../.github/workflows/test59-tiny.yml) | Disposable CPU model dimensions, target versus dual HTTP, image history, additional image, return to text, veto and cold parity tests. |
| [Native HIP](../../.github/workflows/test59.yml) | Compile all eight DLLs, preserve the original runtime, recheck source hashes, archive, extract and run CPU smoke tests on the Windows package. The HIP kernels are compiled for gfx1151. |
| [Independent archive audit](../../.github/workflows/test59-audit.yml) | Download the two original artifacts and check their run, build ID, lengths, digests, DLLs, engine inventory, carried files, license notices and local x64 PE imports. |
| [Eleven distributions](../../.github/workflows/test59-packages.yml) | Verify both ZIP layers of the pinned packages. Compare generated Muse and Nano outputs and repeat server controls including Test59 overrides from a fresh download. |

## Selected commands

Run from the repository root with assertions enabled. Use the staged unmodified tree from the workflows for the Linux commands. The first two commands use generated fixtures and require no real model.

```text
python verification/analysis59/report.py --test
python verification/analysis59/experiments.py --self-test
python3 verification/analysis59/placement.py work/rulith/src/llama.cpp
python3 verification/analysis59/replay.py work/rulith/src/llama.cpp
```

`device.py` is an optional fixed-seed Windows loopback check. With `--require-vram` it requires automatic routing, successful pre- and post-load checks, both placement decisions and positive MTP and DFlash2 proposals. Its synthetic CPU mode checks the two opt-out banners, interruption recovery and token parity. Use the separate [open-seed protocol](../../docs/BENCHMARK_PROTOCOL.md) to reproduce Studio routing. The CPU fixture cannot establish GPU residency.

## Evidence boundaries

Archive checks require GitHub access while the original artifacts are retained. The [pins](artifacts.json), [native DLL record](native.json) and [audit result](package.json) belong to this particular export. A rebuild has a different identity. The package manifest describes the assembly step. Subsequent smoke and comparison results are recorded in the status log.

The DXGI library is opened dynamically from the Windows system directory. The PE import check cannot prove the driver query succeeds. Mock device records exercise decisions without allocating GPU memory. The [first Studio measurements](../../docs/FIELD59.md) confirm a live LOCAL query, GPU placement, both owners proposing on pure text and MTP handling image history on the 8060S. Pressure transitions, fast peaks, output quality and controlled speed comparisons remain open. Preserve private logs locally.
