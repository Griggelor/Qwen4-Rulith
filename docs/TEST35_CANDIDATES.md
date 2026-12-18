# Test35 candidates · prioritize by Test34 evidence

19 December 2026 · [Current design](TEST34.md) · [Device procedure](TEST34_STUDIO.md)

These are open experiments. Rank them by wall time on the actual 8060S workload. Preserve explicit settings and a same-package fallback. Compare both quality and time to complete the task.

| Priority | Measurement or trigger | Next change | Acceptance check |
| --- | --- | --- | --- |
| 0 | Missing Nano recognition, draft activity, rollback or CPU placement of large operations | Diagnose actual GGUF metadata, possible Studio retry, offload, tensor placement and HIP dispatch. | Real Nano text, deterministic reference, clean stop, cancellation, resumed conversation and long-context completion. |
| 1 | Score generation, top-k or mask writes dominate prefill | Evaluate a tiled HIP indexer with stable selection and exact causal filtering. Consider prefix bounds only when cache layout proves them. Compare direct selected-cell reads to materialized gather. | Same selection and visibility at ties, padding, offsets, cache holes, rejection and restore. Verify CPU fallback stays reachable. |
| 1 | Native Q8_0 KV dominates decode | Test direct reads with the native quantized dot product and original per-position masks. The [first compact path](TEST34.md) changed greedy continuations. Compare selected rows, logits and the first divergent token before revisiting it. | Paired CPU and HIP agreement at depths 0, 3 and 5, plus reused prefixes and long contexts. Preserve the native fallback. |
| 1 | GDP dominates the prefill or verification trace | Check WY admission at three updates per token and sixteen planes. Profile strides, registers and temporary traffic. Prototype rectangular GDP state to avoid padding the 64-wide values to 128 and retaining non-boundary snapshots. | Compare layer outputs, convolution history and restored states for every prefix, including full rejection. Reject silent precision changes. |
| 1 | MXFP4 experts or shared FFNs dominate | Benchmark grouped matrix operations, weight reuse across verification rows, normalization and activation fusion, and lossless exponent packing with an outlier escape. | Exact exponent round trip, mapping integrity, quality, startup and peak memory, unchanged non-MXFP4 paths. |
| 2 | Measured MTP4/5 wins on prose but loses on edits | Generalize reach and lookup bookkeeping beyond three positions. Separate width and lookup effects with a same-cap comparison. Explore a cheap confidence stop only if the verifier retains the exact proposal law. | No overrun at short tails, correct seed and override behavior, recovery after poor predictions, unchanged target distribution. |
| 2 | High uncertainty at early draft positions with cheap verification | Prototype a two-child tree in shadow mode using the [Crucible reference](https://github.com/jaedync/crucible-strix-halo/blob/main/docs/NEMOCHONK_DESIGN.md). Price additional rows and memory against emitted tokens. | Sibling isolation, exact parent state and convolution ring, position-correct KV/index commit, cancellation, restore and ordinary sampled verification. |
| 2 | Long accepted runs still pay high catch-up time | Study full-accept overlap and next-head scheduling from [Maya](https://github.com/mw00/project-maya/releases/tag/v1.2.24). Keep a clean fallback when the head, sampler or state differs. | Same hidden-state anchor, no skipped cache writes, forced-rejection parity and a net reduction in complete round time. |
| Later | Evidence transfers to Flash-Next | Check its existing gather, cache-only head, EXL3 and vision path first. Evaluate residual bandwidth only with an explicit precision comparison. | Existing EXL3 loader, image history, sampled and seeded outputs. Keep Qwen4 Q8_0 as a regression control. |

## Comparison discipline

Separate cold prompts, reused prompts, prose, code and exact copies. Distinguish greedy and normal sampling, one stream and aggregate throughput, and 16K versus 130K occupied context. Crucible's [reported figures](https://github.com/jaedync/crucible-strix-halo/blob/main/docs/BENCHMARKS.md) use other model layouts and serving conditions. Maya's Gorgon Halo and discrete-GPU numbers are separate hardware. Keep power mode and temperatures with the local measurements.

Review exact file notices and distribution conditions before importing third-party code. Preserve project licenses. Parallel runtimes, a separate Q4 target, DeepSeek development and vision expansion are outside Test34.
