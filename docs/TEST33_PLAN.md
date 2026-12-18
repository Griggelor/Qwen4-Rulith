# Test33 · Single Windows HIP engine

18 December 2026 · [Build workflow](../.github/workflows/test33.yml) · [Implementation](../research/test33) · [Studio notes](../research/test33/START_HIER.txt)

## Scope

1. Nano first. Adapt the [integrated graph](https://github.com/ggml-org/llama.cpp/commit/3ea58b123c87a5a9f414fd9cd7476092655e6b8f) to Rulith, including Tekken number grouping and the hybrid attention cache. Use an embedded head. Support text first.
2. Flash-Next next, including the separate MTP head. Preserve EXL3 and the existing vision path. Keep Qwen4 Q8_0 as a regression control. DeepSeek stays frozen.
3. Share adaptive depth, lookup and sampler admission by model geometry, expert layout, vocabulary and matching heads. Retain kernel-specific dtype requirements and isolated research guards. No Q4-specific work.
4. Sample scheduled operation placement with Q4R_TRACE33=1. These counters do not prove kernel fusion. Log a prefill memory estimate and use Q4R_PREFILL33=1 to cap physical batches only. No silent KV changes.

## Test order

Compare stock to HIP without speculation, then fixed MTP1, adaptive up to 3, lookup off/on, and checkpoint vs token rollback. Use a single slot. Test all accepted prefixes, greedy continuation, explicit seeds, cancellation and session restore. Compare at 8K, 22K, 130K and 200K occupied with matched prompts, sampling, cache, head, precision and offload. Report medians and spread over at least three repeats. Separate prefill, first token, timed generation, full rounds and total task time. Retain the [Test32 observations](TEST32_RESULTS.md) and [protocol](BENCHMARK_PROTOCOL.md).
