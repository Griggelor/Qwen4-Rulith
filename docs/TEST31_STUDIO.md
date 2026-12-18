# Test31 · DeepSeek 4.1 Flash 1214 prefill

[Qwen4-Rulith_Portable_gfx1151_Test31-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50258181579/artifacts/17208663998) · experimental Windows x64 gfx1151 · [Test30 fallback](TEST30_STUDIO.md)

> **Frozen on 18 December 2026.** The following procedure is preserved for reproducibility. No further DeepSeek run is requested. See [current priorities](START_HERE.md) and [Mistral Nano](MISTRAL_NANO.md).

## Historical hardware procedure

Extract both ZIP layers into a clean directory, with ds41, hip and .kpack together. Choose **ds41** in Studio. Keep hip for Qwen4 and Flash-Next. The hip folder still has Test30's automatic selector and batch planner, so use the dedicated ds41 selector to get the new automatic widths.

Use the same UD-Q2_K_XL 1214 model, one slot and a fresh long prompt. Prefer at least 16,384 uncached text tokens to exercise multiple physical batches. Keep the existing context, sampling and drafter settings. No new DSpark setup is needed. Leave both batch limits automatic if possible. With manual controls on a sufficiently large device use logical 16,384 and physical 8,192. An explicit smaller cap is always honored. If allocation fails, revert to the prior working limits. The test target is 500 prompt tokens/s and 30 generated tokens/s. Neither is an observed Test31 rate.

The normal log should show the following markers.

| Evidence | Interpretation |
| --- | --- |
| Q4R_ROUTER27 revision=27.2 and Q4R_PREFILL27 schema=1 build=31 | Dedicated Test31 selector, keeping the prior routing protocol. The planned logical and physical limits are batch and ubatch. |
| Server n_batch, n_ubatch, slot context and cache size | Effective settings. Prompt checkpoints and sequence boundaries can still produce smaller passes. |
| Q4R_DS31 enabled=1 | Direct reader with a single eligible backend. This is eligibility only. |
| Q4R_DS31_CHECK | Once per projection, compare up to 4 MiB from the staged tensor with its device cache copy. A mismatch disables admission before publication. This is a spot check. |
| Q4R_DS31_IO | One graph summary. rows is the largest routed width seen, tensors counts candidate transfers, seeded counts newly published experts, tail_seeded the subset from 64–255 rows. direct_mib counts successful direct-read payload, reused_mib counts cache-to-staging bytes. submit_ms is host submission time including blocking work. |
| prompt eval time and eval time | Compare the cold prompt and the following generation separately. Confirm how many tokens were actually evaluated. |

The read counter excludes filesystem alignment, mapping fallback, Engram reads and OS activity. Submission time excludes outstanding asynchronous work. Do not divide submit time into token count as a replacement for server rates. Reuse can start only after cache publication. A short prompt can show zero reuse. A failed direct read retains the upstream mapped fallback. Set Q4R_DS31=0 before process start to disable the new scheduling, seeding and read geometry.

## Why these changes

1. **Avoid repeated storage passes.** The pinned [cache admission](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1834-L1848) uses normal slot lookups up to 32 rows. The [large-batch scheduler](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-context.cpp#L3444-L3504) groups selected experts and uses prior cache hits. [Large-batch misses](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1916-L1953) do not populate the ordinary decode cache. Test31 copies frequently selected expert blocks from the already uploaded weights to unused slots on the same backend. There is no second file read for the fill.
2. **Group repeated expert selections.** On eligible single-slot, automatic, mapped and lazy DeepSeek launches without an external drafter, use up to 8,192 physical rows from 108 GiB reported free, or 4,096 from 100 GiB, keeping at least 64 GiB of planned cache. Reserve 20 GiB or 10 GiB of scratch respectively, in addition to the base, fit, context and projector allowances. The [previous 2,048 policy](TEST27_STUDIO.md) remains the fallback within its original conditions. The estimate cannot guarantee allocation. Large explicit physical caps also reserve additional scratch under automatic cache sizing.
3. **Avoid repeated decoder work.** For the new wider paths, allow up to 16,384 logical rows if no logical limit was given. [Output position](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-kv-cache-dsv4.cpp#L2265-L2288) is calculated over the physical passes of a logical batch. This lets the [existing DeepSeek graph](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/models/deepseek41.cpp#L969-L996) skip eligible intermediate decoder work. The native conditions, attention masks, requested outputs, model weights, context size and sampling algorithms are unchanged. Different batch shapes may still change numerical results.
4. **Read in parallel.** Use 16 workers with 64 pinned 1 MiB pieces for the single-backend DeepSeek direct reader, previously eight with 32 pieces of 2 MiB. Both use a nominal 64 MiB staging ring. Keep the existing aligned Windows I/O, event reuse and fallback. More workers may be neutral or slower on a different drive.

## Cache integrity

[Admission](../research/test31_ds/seed.inc) groups experts by contiguous blocks of eight ranked by total selections. It copies only selected, absent experts. A group distributes its available target across layers, leaving roughly 1/16 of capacity unclaimed for decode. It never evicts existing entries. Only fully assembled gate, up and down projections become visible. The host LRU and the device invalidation flag are updated together, using the existing host-to-device synchronization. Partial sets are abandoned on graph boundaries, host lookup, synchronization, changed selection or invalid slots. The path excludes borrowed banks, CPU miss sharing, trace mode, device-newer state, non-contiguous projections and per-expert scale banks. A normal small-batch lookup is still free to evict a seeded entry.

## Comparison

[Gufo's streaming implementation](https://github.com/gufo-org/gufo/blob/c543aa5245a3a2a04f725e34dc98f5685c793cc0/docs/internal/models/deepseek-v4.1-flash/ROCM.md#L12-L62) describes 178 GiB of routed weights for UD-Q2_K_XL, 146.1 GiB for UD-IQ2_XXS and a ranked cache at startup. [Its experiments](https://github.com/gufo-org/gufo/blob/c543aa5245a3a2a04f725e34dc98f5685c793cc0/docs/internal/models/deepseek-v4.1-flash/EXPERIMENTS.md#L70-L91) show the tradeoff between wider passes and lost cache capacity. [PR 2033](https://github.com/gufo-org/gufo/pull/2033) motivated testing smaller parallel reads. No Gufo code, third-party ranking data or custom weight format is included. Test31 starts from observed routes in the actual prompt and an existing cache.

[Gufo's December 17 results](https://gufo.blog/docs/development/models/deepseek-v4.1-flash) use 2,048-token prompts. The 561.48 warming prefill result on 128 GiB is for IQ2_XXS with a 92 GiB expert cache. The warm 29.20 DSpark result on Q2_K_XL used 192 GiB. Separate machines, prompt lengths, cache state, runtime and sampling make the numbers unsuitable as predictions for Windows. DSpark is available as before. No speculative sampler or model has been silently enabled.

## Potential from the memory path

[Traffic study](../research/ds31_checks/traffic.cpp). Synthetic 32,768-token prompt, 40 representative equally weighted layers, 384 experts, six choices per row, a 140-row decoder suffix per logical batch. Equal expert sizes normalize to 178 GiB total. The narrow cache holds 181 slots per layer, the wide cache 157. The first routing law draws uniformly. The second draws 80% of initial proposals from one quarter of experts, with duplicates rejected. Each representative encoder and decoder layer repeats the same stream. The control starts empty with no decode history. This is a sensitivity test, with no request log or model data.

| Logical / physical limit | Admission | Uniform MiB/token | Concentrated MiB/token |
| --- | --- | ---: | ---: |
| 2,048 / 2,048 | Previous | 84.18 | 67.45 |
| 2,048 / 2,048 | Test31 | 49.09 | 35.87 |
| 8,192 / 8,192 | Test31 | 15.00 | 11.26 |
| 16,384 / 8,192 | Test31 | 11.92 | 9.98 |

The widest case needs about 4.87–5.82 GiB/s of expert payload alone at 500 tokens/s. This excludes computation, alignment and all other traffic. Reducing modeled reads by 85–86% cannot establish a throughput gain of the same size. Existing explicit Studio limits, different locality or a short prompt could materially reduce the benefit.

## Verification

- [Cache tests](../research/test31_ds/test.cpp) use the actual pinned LRU, four cache capacities, partial sets, duplicates, failed copies, preservation of live keys and 2,000 subsequent decode plans. Local GCC AddressSanitizer and UndefinedBehaviorSanitizer PASS with leak detection disabled. Launcher policy checks PASS, including 197 truncated-header cases.
- [Host round trip](../research/ds31_checks/roundtrip.cpp) uses the staged admission and hit routines with mock storage, strided IDs and injected corruption. At 128, 2,048 and 8,192 rows it recovered all 450 cached projections byte for byte. Unsupported and corrupted cases never published entries. Device ordering and performance require the actual GPU.
- [Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50258181579) PASS at `78c91ba5ffd0ee78919b92fac713e5a6127697c6`. The actual packaged DS41 server ran synthetic CPU HTTP prompts with 2,057 tokens at 512 and 2,048 physical rows and 8,201 tokens at 2,048 and 8,192 physical rows. Each pair accounted for the whole prompt and produced matching four-token greedy outputs. Both launcher transports, PE dependency checks, 50 profile probe cases and the hostile path test passed. The DS41 folder had 4,321 local import symbol checks. Dynamic loading coverage is partial.
- Download verification PASS. Rehashed all 581 payload files. The staged source record matches all three local changes in the pinned engine tree. Relative to the verified Test30 archive only ds41/llama.dll and ds41/llama-server.exe changed at runtime. The guide and provenance records also changed. All hip, .kpack, and device backends are byte-identical.
- [GitHub ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50258181579/artifacts/17208663998) · 259737621 bytes · `sha256:0f9c398833491011c68a545397a003b58a78b3d0905390c723e5e47a2c0b48d0`. Listed retention through 2027-01-17.
- Inner portable ZIP · 259737413 bytes · SHA-256 `5966faef96fcb2e2525f5aa8592df9fb496bd634c93a2bf79de0b367f27968fc`.
- NOT_RUN on the target GPU and Studio. No measured improvement on the 1214 weights, SSD or user prompts is claimed.

### Reproducing the host checks

Use the [workflow](../.github/workflows/test31-prefill.yml) staging commands on the pinned clean engine. From the project root after staging, run the following for the extra host tests. No scripts are needed to run Studio.

```sh
python research/ds31_checks/extract.py work/rulith/src/llama.cpp
g++ -std=c++17 -Iwork/rulith/src research/ds31_checks/roundtrip.cpp -o work/roundtrip
work/roundtrip
g++ -std=c++17 -O2 -Iwork/rulith/src research/ds31_checks/traffic.cpp -o work/traffic
work/traffic
```

[inspect_log.py](../research/ds31_checks/inspect_log.py) aggregates the counters in a local log. It does not retrieve any files or upload data. Read the actual server timings separately from estimates based on routed rows.
