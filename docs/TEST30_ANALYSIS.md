# Test30 · Decode cost and proposal quality

## Device observations from earlier builds

These are prior Studio logs, not Test30 results. Qwen4-35B-A3B Q8_0 Test26 used two proposals with its embedded MTP head. Flash-Next 4.05 EXL3 Test25 used three with a separate head. Both used temperature 0.6, top-k 20, top-p 0.95 and a presence penalty of 1.5 over 64 tokens at long context. Quantization, model, number of experts and proposal depth all differ. The two rows cannot establish a relative speedup between engines.

| Historical run | Requests | Timed tokens | Passes | Accepted/drafted | P(first), P(first two), P(all three) | ms/pass | tok/s |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| Qwen4 | 24 | 6,267 | 2,666 | 3,601/5,332 | 77.64%, 57.43% | 55.72 | 42.19 |
| Flash-Next | 11 | 3,180 | 1,332 | 1,848/3,996 | 67.79%, 42.19%, 28.75% | 73.48 | 32.49 |

Sum generation milliseconds over requests. Count gen minus one per request because prompt processing produced the first token. Position rates are cumulative. A third token earned on 28.75% of Flash passes means about 68.15% success when both earlier proposals survived. Counting all unvisited positions as failures would give the wrong conditional probability.

The [Test29 timing windows](TEST29_STUDIO.md) cover 1,193 and 745 clean passes. The host target-decode interval accounts for 40.27 of 55.84 ms on Qwen4 and 60.80 of 73.13 ms on Flash. Synchronization and overlap preclude attribution to a single GPU kernel. The windows are a subset, hence the small difference from complete request averages.

## What would move throughput?

Divide expected emitted tokens by round time. The table changes one input at a time and then combines two changes. It assumes no extra overhead. The 5% and 10% cuts apply only to the target-decode interval. Test30 changes speculation, with no new GPU kernel. These are sensitivity calculations, not predictions.

| Scenario | Qwen4 tok/s | Flash EXL3 tok/s |
| --- | ---: | ---: |
| Prior measured rate | 42.19 | 32.49 |
| 0.10 more accepted tokens per round | 43.99 | 33.85 |
| Target-decode time down 5% | 43.77 | 33.89 |
| 0.10 more accepted and target-decode time down 10% | 47.41 | 36.90 |

- With the same prefix acceptance, Flash MTP2 beats fixed MTP3 below **64.63 ms** on average. Per-request crossover spans 58.07–66.87 ms. Dropping the last position has to save about 8.85 ms per pass. The entire measured draft stage is only 6.63 ms, so the shorter verification must also save time.
- Qwen4 MTP1 must fall below **42.10 ms** to beat MTP2 on the same basis. A faster individual round can still yield fewer tokens per second.
- Achieving **45 ms** at Qwen4 MTP2 needs 10.72 ms less time per full pass. Holding all other costs constant would require a 26.6% cut to the 40.27 ms target interval. Even removing the whole 1.89 ms sampling interval could not close this gap.

## Comparison and implementation choices

- [Gufo on Qwen4](https://github.com/gufo-org/gufo/blob/4b866ba6c57a04895e23dd10a449fb7618edc2fb/docs/internal/models/qwen4-35b-a3b/README.md#L114-L125) optimizes long-run yield per session. Its DFlash2 width work reported a 1.6% sampled gain in a different setup. [Flash-Next](https://github.com/gufo-org/gufo/blob/4b866ba6c57a04895e23dd10a449fb7618edc2fb/docs/models/qwen3.8-flash-next.md#L45-L65) adapts depth, pauses MTP after persistent failures and can exploit repeated text. Test30 keeps the existing 1–3 cap and single native proposer. No DFlash2 or lookup acceptance evidence is mixed into MTP.
- [libosmos](https://github.com/mrsirg97-rgb/libosmos/blob/9cb9b6cb300fe7bb886adb6cdfd9e047ccf8fc26/include/osmos/run/draft.h#L22-L104) weighs incremental output against row and head cost. Test30 learns the full elapsed cost separately per width and estimates conditional survival from actual verifications. No external confidence or cost constants are assumed.
- [llama-cpp-rdna-boosts](https://github.com/stew675/llama-cpp-rdna-boosts/blob/107926e9cef87f438bc722afc3b3a0d11735ddd3/wiki/MTP-and-Adaptive-MTP.md#L276-L310) accumulates evidence before changing depth. We retain the existing discard on shape change, eight timed probes per width, 3% incumbent margin and block hold. A lucky proposal does not by itself trigger a switch.
- [Rulith sampling](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/common/sampling.cpp) already computes proposal overlap for diagnostics. Test30 continuously evaluates five scales over the existing filtered support using the same normalized target row. The sampled proposal is always recorded before verification. Only later drafts are eligible to use the update.

## Controller sensitivity on reconstructed requests

The old logs contain per-request prefix totals but no ordered probability traces. [simulate.py](../research/rate_analysis/simulate.py) draws 1,000 independent sequences per request from those totals. Each sequence keeps the original number of rounds. Test29 and Test30 use the same draws and the actual extracted timer and chooser. Cost at maximum depth equals the request's measured mean. Each omitted position saves the same assumed absolute time. No additional switch penalty, workload drift, context band transition or temperature adaptation is simulated. The ratio is adjacent shallower time divided by maximum-depth time. Fixed depths are controls. All rates are synthetic tok/s.

| Model | Ratio | Test29 auto | Test30 auto | Fixed 1 | Fixed 2 | Fixed 3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen4 | .70 | 44.54 | 45.01 | 45.55 | 42.20 | — |
| Qwen4 | .75 | 42.66 | 42.85 | 42.52 | 42.20 | — |
| Qwen4 | .80 | 41.71 | 41.97 | 39.86 | 42.20 | — |
| Qwen4 | .85 | 41.33 | 41.68 | 37.52 | 42.20 | — |
| Qwen4 | .90 | 41.14 | 41.55 | 35.43 | 42.20 | — |
| Flash | .80 | 36.65 | 37.27 | 38.05 | 35.71 | 32.49 |
| Flash | .85 | 33.21 | 33.41 | 32.62 | 33.61 | 32.49 |
| Flash | .88 | 32.13 | 32.32 | 30.04 | 32.47 | 32.49 |
| Flash | .90 | 31.65 | 31.87 | 28.54 | 31.74 | 32.49 |
| Flash | .95 | 30.90 | 31.27 | 25.37 | 30.07 | 32.49 |

The new controller adds about 0.45–1.69% over the old adaptive policy in this grid. Probing can lose to a fixed depth, especially with short requests. The effect of fitted proposal temperatures remains unknown. The [aggregate calculator](../research/rate_analysis/summary.py) reads fixed-width logs locally. No logs are included.

## GPU work ranked by evidence

1. **Profile the 3/4-row target pass.** Split the output projection, routed gate/up/down, recurrent blocks and sparse attention on-device. Qwen4 already reports three-row Q8 expert reuse and paired wave32 QSA in Test26. A graph marker alone does not establish dispatch on Flash. [Gufo's batched series](https://github.com/gufo-org/gufo/blob/4b866ba6c57a04895e23dd10a449fb7618edc2fb/docs/internal/models/qwen4-35b-a3b/BENCHMARKS.md#L33-L51) reported 7.6% for a single Qwen4 user on greedy Q4 at 3K prompts. That is a series result including the WMMA head, with neither Q8 long-context sampling nor EXL3 coverage.
2. **Check the output projection separately.** The pinned [Q8 unroll gate](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmvq.cu#L1730-L1736) is limited to 1,024 output rows in the base path. The full vocabulary has 248,320 entries. This makes the dense head a separate candidate from the already optimized narrow expert path. Confirm actual tensor type and kernel dispatch before specializing. A 20% time cut saves 2 ms only if the stage currently takes 10 ms.
3. **Keep the EXL3 path separate.** Flash's 4-bit routed experts and 6-bit shared path use a [specialized decode pipeline](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmh-moe.cu#L1278-L1317) with [up to four rows](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmh-moe.cuh#L63). The historical log confirms pipeline admission at T=2. It does not time the T=4 ring independently. Measure the T=4 plan, queue balance and shared job before tuning. Q8 reuse cannot simply be turned on for trellis weights.

No device timings are assigned to individual kernels. Require direct dispatch evidence, output parity and end-to-end benefit before changing the automatic GPU path.
