# Test45 · Flash Next, Muse, Nano

Aktiver Zweig [test45-realtime-flash-muse-nano](https://github.com/Griggelor/Qwen4-Rulith/tree/test45-realtime-flash-muse-nano). [Test45, Prüfstand und Bedienung](TEST45.md). Der [native Test44-Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50675455757) ist erfolgreich. Die folgenden älteren Einträge dokumentieren den Verlauf.

---

# Start here · 20 December 2026

Work on [test43-muse-nano-ram-prefill](https://github.com/Griggelor/Qwen4-Rulith/tree/test43-muse-nano-ram-prefill). `main` preserves the original engine baseline. Follow [AGENTS.md](../AGENTS.md) and read the [current evidence](STATUS.md), [baseline](BASELINE.md) and [benchmark protocol](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol) before changing the engine.

[**Test43 Windows package**](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941/artifacts/17378391117) · [Setup, controls and hashes](TEST43.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50655402941) · [Checks and log analysis](../verification/analysis43/README.md). Native export, synthetic CPU tests and independent archive verification passed. Studio and Radeon tests remain open.

[Test42 control](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983/artifacts/17373624723) · [Setup, controls and hashes](TEST42.md) · [Native job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50641818983) · [Independent audit](../verification/analysis42/portable.py). Windows packaging and offline checks passed. Read the [first Test42 device results](TEST42_RESULTS.md). Studio logs show dictionary use with cap 3 on all three families. Check numerical parity and compare throughput under matched conditions. The optional dual-product and panel kernels require device qualification.

Keep [Test41](TEST41.md) for rollback and [Test40](TEST40_RESULTS.md) for the previous six-session measurements. Earlier build pins and main engine sources remain unchanged.

## Development priorities

Follow the [Test44 roadmap](ROADMAP.md). First reproduce Rulith 0.10.0 separately from the verified Test43 package. Port the drafter and dictionary with isolated controls. Keep Muse first and Nano in parallel. Compare short verification and long prefill separately using [the Nano analysis](TEST44_SPARSE.md). The [129-response Flash session](TEST44_FLASH.md) establishes coupled copy behavior only. See [Rulith contributions](../contrib/rulith/README.md) for existing drafts and planned proposals. No Test44 package has been built.

See [the Test42 decision on model formats](TEST42_QUANT.md), [draft behavior](TEST42_DRAFT.md) and [host checks](../verification/analysis42/README.md). Read the [Test40 results](TEST40_RESULTS.md), [Muse analysis](TEST41_ARCHITEKTUR.md) and [Nano, speculation and implementation plan](TEST41_VERFAHREN.md). The CPU planning experiments live under [analysis41](../verification/analysis41/).

## Pending Test43 checks

1. Compare Muse INT4 and DFlash-2 with Test42 at 2,048 / 2,048 and Auto up to 3. Repeat with a 4,096 request and verify the applied limit, cold prefill, process snapshots and continuation. Separate free text from exact repetition. Use the synchronized prefill mode only for diagnosis.
2. Start Nano at 2,048 / 2,048. Repeat the 7,359-token input under the new cap. Check token accounting, pauses, rollback, output parity and peak memory. A successful capped run would establish a workaround for that input. The underlying GPU launch remains unqualified.
3. Keep Flash Next on Q8_0 and its previous batch settings. At model cap 3 compare exact copy enabled with the coupled control. Check long spans, image boundaries and rollback memory. Keep the existing model formats and avoid unrelated changes.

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
| Flash Next, coupled copy cap 3 | 41.91 tok/s | 60.73 ms | [129 answers up to 152,666 occupied tokens](TEST44_FLASH.md), package version unconfirmed |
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

- For Muse and Nano Studio smoke checks use the verified [Test43 package](TEST43.md) with the [existing Studio settings](TEST40_STUDIO.md) and the ordinary server log. Validate actual admission, dispatch and fallback. Keep the original engine selectable.
- For qualification match model and head hashes, template, sampling, KV types, offload, slots, cache state, occupied context and output budget. Start at 8K and 200K, warm up, repeat key cases at least three times and report median and spread. Compare AR, fixed depths and adaptive modes separately.
- Separate uncached prefill, time to first token, timed decode and total task time. Check quality, restore, cancel, resumed chats and edited prompt prefixes. Record source, host tests, Windows export, archive audit, GPU dispatch and Studio evidence separately.

[Earlier handover and research map](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/docs/START_HERE.md) · [Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [200K budget](PERFORMANCE_BUDGET_200K.md)
