# Test33 · Agreed scope and follow-up experiments

18 December 2026 · **Planning only.** [Test32 observations](TEST32_RESULTS.md) · [Nano work estimate](MISTRAL_NANO.md) · [Benchmark protocol](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol)

## One Test33 package, three independently measurable changes

1. **Quantization-independent admission.** Identify Qwen4 from architecture, dimensions, expert layout, compatible head and vocabulary. Audit the separate server, sampler snapshot and graph checks. Qualify UD-Q4_K_XL first alongside Q8_0 and Flash-Next. Exercise Q5/Q6 only with matching files. Retain per-operation shape, stride, backend and tensor-type checks, including Q8-only kernels. Preserve seed, grammar, sampler, rollback and explicit override behavior.
2. **Prefill planning.** Log requested and effective batch, physical batch, memory headroom, cache types and fallback reasons. Compare increasing physical batches with allocation fallback, keeping the model and KV format fixed. Match Q4 and Q8 KV explicitly in a separate comparison. Never silently change KV precision.
3. **GPU diagnostics.** Identify actual dispatch and fallbacks by type and verification width. Separate output projection, routed and shared experts, recurrent layers, attention/indexer, draft, sampling and restore. Log full round time by proposal source, probe versus steady state, and precise exclusion reasons. Compare profiler-on and profiler-off overhead. Keep private content out of logs.

Keep an unmodified Test32 control and separate switches for attribution. Start with one slot, matched 8K and roughly 130K workloads, then 200K occupied in a 262,144 window. Alternate A–B–B–A in one session with at least three observations per key case. Separate new code, small edits with full-file output, chat and image history. Report prefill, time to first token, sustained decode, total task time, median and spread. Include fixed MTP, adaptive MTP, lookup off/on, partial rejection, cancel, resume and output checks. Retain Q8 and Flash fallback packages.

## Following work, subject to measurements

- **Test34** — decouple lookup width from MTP depth. Try four after confirmed copies, then eight and sixteen only if verifier capacity, state recovery and net throughput permit. Reuse session timing evidence separately from per-request acceptance. Compare weak speculation against ordinary decoding. Investigate inactive grammar overhead without bypassing active constraints.
- **Test35** — use Test33 profiles to rank mixed-quant MoE, Flash EXL3 verification, output projection, indexer and memory traffic. Require actual dispatch, parity and end-to-end benefit.
- **Mistral 5 Nano** — separate backend experiment sharing the measurement conventions and portable packaging. Preserve Qwen4 as the primary acceptance target. DeepSeek is frozen at Test31. No Nano or Test33 binary has been built.
