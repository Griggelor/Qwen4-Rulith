# Start here · 20 December 2026

Work on [test42-muse-dictionary-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test42-muse-dictionary-hip). `main` preserves the original engine baseline. Follow [AGENTS.md](../AGENTS.md) and read the [current evidence](STATUS.md), [baseline](BASELINE.md) and [benchmark protocol](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) before changing the engine.

[Test42](TEST42.md) is in Windows validation. Start with Muse verification, prefill and adaptive DFlash-2. Check extended dictionary handoffs separately on all three supported families. Keep the optional dual-product and panel kernels off until device parity is established.

[Test41](TEST41.md) adds Flash Next chat prediction with image boundaries. Use the [complete Test41 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230/artifacts/17370666349) and [check setup and hashes](TEST41.md). Windows build, synthetic CPU checks and archive audit passed. Real Test41 device qualification remains open. For rollback use the [complete Test40 portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676/artifacts/17365173963), [Studio guide](TEST40_STUDIO.md) and [checksums](TEST40.md). The [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50622332676), synthetic CPU checks and the independent archive audit passed. Test40 has initial device data from six sessions. Matched comparisons remain open. Keep [Test39](TEST39_STUDIO.md) and stock available. [Test38](TEST38_RESULTS.md) contains prior device results.

## Decisions and next steps

See [the Test42 decision on model formats](TEST42_QUANT.md), [draft behavior](TEST42_DRAFT.md) and [host checks](../verification/analysis42/README.md). Read the [Test40 results](TEST40_RESULTS.md), [Muse analysis](TEST41_ARCHITEKTUR.md) and [Nano, speculation and implementation plan](TEST41_VERFAHREN.md). The CPU planning experiments live under [analysis41](../verification/analysis41/).

1. Check Muse with DFlash-2 and the same workload without a draft. Measure fresh prefill separately from follow-ups and decode. Compare Gate/Up reuse and tile selection independently.
2. Check Nano with identical follow-ups, N3 and N4. Qualify explicit expert and GDP variants separately. Never infer speed or real-model parity from CPU smoke tests.
3. Check the Flash Next dictionary separately with text and image history. Leave other models alone. The new portable contains one HIP engine. Old packages keep their original ds41 payload and router.

## Environment and delivery

The [source lock](../source-lock.json) pins Rulith v0.9.0 (`d878c079`) and its llama.cpp fork (`a789d306`). This repository applies checked changes to those sources. Reproduce the pinned recipe in CI. Keep source attestations and package provenance tied to the build commit.

Target native Windows x64 HIP on AMD Strix Halo (gfx1151), using the existing Unsloth Studio custom-engine selector. Deliver a [complete portable ZIP](PORTABLE.md) with its sibling directories, dependencies and notices. No user build, scripts or changes to the existing installation. Keep private prompts, logs, local paths and model weights out of Git.

## Evidence to compare

| Historical Studio workload | Timed decode | Mean round | What ran |
| --- | ---: | ---: | --- |
| Muse INT4 Test40 DFlash-2 | 23.28 tok/s | 98.01 ms | Six responses, [device results](TEST40_RESULTS.md) |
| Nano MXFP4 Test40 MTP | 32.99 tok/s | 54.84 ms | Six responses, [device results](TEST40_RESULTS.md) |
| Flash Next Test40 short / long | 52.63 / 35.92 tok/s | 51.61 / 65.44 ms | Three text responses and fifteen responses with image history, [device results](TEST40_RESULTS.md) |
| Muse INT4 Test38 DFlash-2 | 20.98 tok/s raw | 115.83 ms | 38 responses with mixed load. [Measurements and estimates](TEST38_RESULTS.md) |
| Nano MXFP4 MoE Test38 Auto | 31.48 tok/s | 58.26 ms | Eight responses across N3 and N4, [device results](TEST38_RESULTS.md) |
| Muse INT4 Test37 DFlash-2 | 21.23 tok/s | 102.44 ms | Six responses, [device results](TEST37_RESULTS.md) |
| Nano MXFP4 MoE Test37 Auto max 3 | 30.90 tok/s | See source breakdown | Eight responses, two processes, [device results](TEST37_RESULTS.md) |
| Nano MXFP4 MoE, Test35 plain | 28.95 tok/s | 34.54 ms | Two responses, F16 KV, [observations](TEST35_RESULTS.md) |
| Nano Test35 Auto max 3 | 35.37 tok/s | 52.86 ms | One response, lookup on, physical batch 2,048 |
| Nano Test35 Auto max 4 | 31.45 tok/s | 53.05 ms | One response, effective cap 3, lookup off, physical batch 512 |
| Nano MXFP4_MOE, Test34 2,048 / 2,048 | 27.64 tok/s | 36.18 ms | Plain, 292.51 tok/s cold prefill, [analysis](TEST34_AUTO_ANALYSIS.md) |
| Flash-Next EXL3, Test34 at 145–157K | 39.45 tok/s | 48.01 ms | Auto 1–3, no projector, four-row window limit |
| Flash-Next EXL3, Test34 at 128–142K | 36.53 tok/s | 60.78 ms | Auto 1–3 with image history, four-row window limit |
| Flash-Next EXL3, Test34 at 145–152K | 38.87 tok/s | 66.75 ms | 9 replies without projector, fixed depth 3, [comparison](TEST34_RESULTS.md) |
| Nano MXFP4_MOE, Test34 at 25–27K | 27.72 tok/s | 36.08 ms | Plain generation, [first Studio results](TEST34_RESULTS.md) |
| Nano MXFP4_MOE, Test34 at 26K | 26.51 tok/s | 56.47 ms | Adaptive up to 2, one reply |
| Qwen4 Q8_0, Test33 at 25–26K | 47.26 tok/s | 52.78 ms | 3 requests at effective depth 3, [Test33](TEST33_RESULTS.md) |
| Flash-Next EXL3, Test33 at 27K | 42.78 tok/s | 53.80 ms | 2 requests, Auto up to 3 |
| Flash-Next EXL3, Test33 at 128–149K | 28.69 tok/s | 77.85 ms | 12 requests, Auto up to 3 |
| Flash-Next EXL3, Test33 at 128–133K | 31.83 tok/s | 65.83 ms | 7 requests, Auto up to 2 |
| Nano MXFP4_MOE, stock Vulkan, 21–23K | 29.30 tok/s | N/A | 5 requests, no generated drafts, [stock evidence](MISTRAL_NANO.md) |
| Qwen4 Q8_0, Test32 | 41.23 tok/s | 51.56 ms | 22 requests, adaptive and lookup |
| Flash-Next EXL3, Test32 | 35.77 tok/s | 61.91 ms | 13 requests, adaptive and lookup |
| Qwen4 UD-Q4_K_XL, Test32 | 36.25 tok/s | 59.45 ms | 7 requests, fixed MTP2, F16 KV and smaller batches |
| Qwen4 Q8_0, Test31 | 39.60 tok/s | 49.75 ms | 9 requests, Auto28 up to two |
| Flash-Next EXL3, Test31 | 35.08 tok/s | 58.25 ms | 10 requests, Auto28 up to three |
| Qwen4 Q8_0, Test26 | 42.19 tok/s | 55.72 ms | 24 requests, two drafts, Auto26 ineligible |
| Flash-Next EXL3, Test25 | 32.49 tok/s | 73.48 ms | 11 requests, three drafts |

[Timing analysis](TEST30_ANALYSIS.md) excludes the first token of each request because prefill produced it. [Earlier server totals](TEST28_STUDIO.md) include it. These workloads differ and do not establish Test32 performance at 200K. The 45 ms Qwen4 target refers to a full MTP2 round. In Test26 sampled windows, target decode took 40.27 ms per round. Profile that interval on device alongside the proposer work.

## Measurement method

- For Muse and Nano Studio smoke checks use [Test42](TEST42.md) with the [existing Studio settings](TEST40_STUDIO.md) and the ordinary server log. Validate actual admission, dispatch and fallback. Keep the original engine selectable.
- For qualification match model and head hashes, template, sampling, KV types, offload, slots, cache state, occupied context and output budget. Start at 8K and 200K, warm up, repeat key cases at least three times and report median and spread. Compare AR, fixed depths and adaptive modes separately.
- Separate uncached prefill, time to first token, timed decode and total task time. Check quality, restore, cancel, resumed chats and edited prompt prefixes. Record source, host tests, Windows export, archive audit, GPU dispatch and Studio evidence separately.

[Earlier handover and research map](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/docs/START_HERE.md) · [Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [200K budget](PERFORMANCE_BUDGET_200K.md)
