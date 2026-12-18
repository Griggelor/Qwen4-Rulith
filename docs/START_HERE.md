# Start here · 18 December 2026

Work on [test32-adaptive-lookup](https://github.com/Griggelor/Qwen4-Rulith/tree/test32-adaptive-lookup). `main` preserves the original engine baseline. Follow [AGENTS.md](../AGENTS.md) and read the [current evidence](STATUS.md), [baseline](BASELINE.md) and [benchmark protocol](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) before changing the engine.

## Decisions and next steps

1. **Qwen4 stays primary.** Optimize long coding sessions at roughly 200K occupied tokens in a 262,144-token window. Minimum target 50 generated tokens/s, stretch 60–80. Preserve sampling, precision, context, direct reads and Flash-Next GGUF, mixed and EXL3 behavior.
2. **Plan [Test33](TEST33_PLAN.md)** from the [Test32 device observations](TEST32_RESULTS.md). Bundle quantization-independent admission, memory-aware prefill planning and GPU diagnostics. Preserve separate controls. No implementation yet.
3. **Add [Mistral 5 Nano Preview](MISTRAL_NANO.md)** as the next model to qualify. First establish a text baseline and memory fit on gfx1151. Keep this work separate from the Test32 comparison.
4. **Freeze DeepSeek 4.1 Flash at [Test31](TEST31_STUDIO.md).** Preserve source, pins, router, package layout and rollback. Pause ds41 tuning, new builds dedicated to DeepSeek and device requests. Its 500 prefill and 30 decode tokens/s goals remain unverified and apply only to that experiment.

## Environment and delivery

The [source lock](../source-lock.json) pins Rulith v0.9.0 (`d878c079`) and its llama.cpp fork (`a789d306`). This repository applies checked changes to those sources. Reproduce the pinned recipe in CI. Keep source attestations and package provenance tied to the build commit.

Target native Windows x64 HIP on AMD Strix Halo (gfx1151), using the existing Unsloth Studio custom-engine selector. Deliver a [complete portable ZIP](PORTABLE.md) with its sibling directories, dependencies and notices. No user build, scripts or changes to the existing installation. Keep private prompts, logs, local paths and model weights out of Git.

## Evidence to compare

| Historical Studio workload | Timed decode | Mean round | What ran |
| --- | ---: | ---: | --- |
| Qwen4 Q8_0, Test32 | 41.23 tok/s | 51.56 ms | 22 requests, adaptive and lookup |
| Flash-Next EXL3, Test32 | 35.77 tok/s | 61.91 ms | 13 requests, adaptive and lookup |
| Qwen4 UD-Q4_K_XL, Test32 | 36.25 tok/s | 59.45 ms | 7 requests, fixed MTP2, F16 KV and smaller batches |
| Qwen4 Q8_0, Test31 | 39.60 tok/s | 49.75 ms | 9 requests, Auto28 up to two |
| Flash-Next EXL3, Test31 | 35.08 tok/s | 58.25 ms | 10 requests, Auto28 up to three |
| Qwen4 Q8_0, Test26 | 42.19 tok/s | 55.72 ms | 24 requests, two drafts, Auto26 ineligible |
| Flash-Next EXL3, Test25 | 32.49 tok/s | 73.48 ms | 11 requests, three drafts |

[Timing analysis](TEST30_ANALYSIS.md) excludes the first token of each request because prefill produced it. [Earlier server totals](TEST28_STUDIO.md) include it. These workloads differ and do not establish Test32 performance at 200K. The 45 ms Qwen4 target refers to a full MTP2 round. In Test26 sampled windows, target decode took 40.27 ms per round. Profile that interval on device alongside the proposer work.

## Measurement method

- For a Studio smoke check use [Test32](TEST32_STUDIO.md) and the ordinary server log. Validate actual admission, dispatch and fallback. Keep the original engine selectable.
- For qualification match model and head hashes, template, sampling, KV types, offload, slots, cache state, occupied context and output budget. Start at 8K and 200K, warm up, repeat key cases at least three times and report median and spread. Compare AR, fixed depths and adaptive modes separately.
- Separate uncached prefill, time to first token, timed decode and total task time. Check quality, restore, cancel, resumed chats and Flash-Next image history. Record source, host tests, Windows export, archive audit, GPU dispatch and Studio evidence separately.

[Earlier handover and research map](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/docs/START_HERE.md) · [Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [200K budget](PERFORMANCE_BUDGET_200K.md)
