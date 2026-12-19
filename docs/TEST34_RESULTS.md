# Test34 · Nano and Flash-Next Studio measurements

19 December 2026 · [Setup](TEST34_STUDIO.md) · [Design](TEST34.md) · [Test35 candidates](TEST35_CANDIDATES.md)

[Latest device analysis](TEST34_AUTO_ANALYSIS.md) adds physical batch 2,048 and both adaptive Flash-Next runs. See the [Test35 implementation plan](TEST35_PLAN.md).

## Nano device evidence, first five processes

Five supplied processes on the Radeon 8060S. One ended during weight loading before a request, without a logged ROCm exception. Four reached idle after five completed, untruncated replies. No repeat of the [Test33 Sgemm failure](TEST33_RESULTS.md) at the settings below. The failing 8,192 physical batch configuration is still unverified on Test34. Prompt, projector, batch and build all changed. No evidence yet of a general fix.

Mistral 5 Nano Preview MXFP4_MOE, 42/42 layers offloaded, one slot, text only, 262,144 configured context, Q8_0 target KV, F16 draft KV when enabled, Flash Attention, 2,048 logical and **512 physical** batch. Logged sampling includes temperature 0.6, top-k 20, top-p 0.95 and presence penalty 1.5. Runtime markers identify Test34. Package and model hashes were not independently captured.

| Requested | Actual | Prompt / reused | Prefill s | Cold tok/s | Generated | Decode tok/s | Accepted / drafted | Verifications |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | Plain | 25,274 / 0 | 95.44 | 264.81 | 1,547 | 27.72 | — | — |
| 2 | Adaptive 1–2 | 25,912 / 0 | 91.52 | 283.14 | 556 | 26.51 | 181 / 487 (37.2%) | 374 |
| 4 | 3 | 25,109 / 0 | 87.45 | 287.12 | 143 | 27.71 | 74 / 204 (36.3%) | 68 |
| 4, follow-up | 3 | 25,274 / 25,251 | 0.21 | — | 633 | 20.71 | 219 / 1,239 (17.7%) | 413 |
| 5 | 3 | 25,274 / 0 | 94.57 | 267.26 | 611 | 20.52 | 207 / 1,209 (17.1%) | 403 |

Decode uses (generated minus one) divided by generation seconds. The follow-up evaluates 23 fresh tokens. Equal prompt lengths do not establish equal content. Output lengths differ, with one cold observation per setting. The [stock Vulkan](MISTRAL_NANO.md) reference of 603.12 prefill and 29.30 decode tok/s used 21–23K context and 8,192 physical batch. A matched comparison is pending.

## Why maximum 5 did not deliver five proposals

- The embedded head matched in all three MTP sessions. Direct rollback was configured with 7, 13 and 16 planes at maxima 2, 4 and 5. All request restore counters were zero. Reservation alone does not demonstrate rollback correctness at every depth.
- At maximum 2, Auto28 probed 2 and 1, chose 2 and then 1. The lookup offered five proposals, four accepted. All 374 sampler clones were skipped. Runtime flags show an active controller even though the older Qwen-specific profile reports ineligible.
- At 4 and 5, `pure=1` describes the single active MTP implementation. The stricter configuration check returned `mtp_only=0`. That is sufficient to block [the wide controller](../research/test34/nano.patch). Both runs reported `Q4R_WIDE34 eligible=0`, no CHOICE34, capacity 3, exactly three proposals per verification on average and all sampler clones retained. The short controller also rejected both requested maxima as outside its bounds.
- Check for a leading NONE entry alongside MTP in the requested types. The parser can append to a list initialized with NONE. The raw list was not logged. Independently capture the one-slot sampled table, user and remaining-token caps. Their individual values are unknown. Fixing controller admission alone may leave a three-token ceiling. Avoid overriding explicit settings.

## Where the time went

| Requested | Sampled passes | Wall ms/pass | Target ms | Draft ms | Catch-up ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 1,536 | 36.08 | 35.00 | 0 | 0 |
| 2 | 321 | 56.47 | 46.27 | 7.40 | 0.73 |
| 4, both replies | 448 | 74.32 | 54.22 | 15.99 | 0.81 |
| 5 | 372 | 73.65 | 53.79 | 15.90 | 0.82 |

Retain server windows with at least 10 passes, one to six rows per pass on average and under 10 ms aggregate gap. Include one-row windows for plain generation. Divide summed intervals by retained passes. These are host observations. Sampling and other overhead are included in wall time.

At maximum 5, the complete generation took 29.734 s for 403 verifications, or 73.78 ms per round. It emitted 610 timed tokens, or 1.51 per round. Matching the plain rate at this cost would require about 2.04 tokens per round, or 34.8% acceptance at three proposals. This is a workload-specific estimate. The current short controller can reduce depth to one, but cannot select plain generation.

Across 426 graph samples no monitored operation was assigned to CPU or other backends. All 160 zero-output draft samples skipped scoring, MoE and attention reads. Compact attention appeared in 29 F16 draft samples and no Q8_0 target samples. Fused gather was absent. The largest sampled score tensor was 50 MiB, below the 256 MiB strip threshold. These runs cannot establish a benefit from splitting the score matrix.

For each MTP process, 12 full prefill batches of 2,048 tokens show mean `MTP_PROC get_h` times of 1.78–1.91 s and draft decode submissions of 7.4–7.6 ms. Both NextN embedding accessors synchronize the target context in the pinned source. The wait can include prior target work. Do not assign the whole interval to draft computation or memory copies.

## Next comparison

1. Hold logical batch at 2,048 and MTP off. Repeat the same uncached prompt at physical batch 512, 1,024 and 2,048. Check actual target settings and repeat at least three times. If stable, test larger batches separately. Keep stock available.
2. At the best stable batch compare plain, fixed 1, adaptive 2 and adaptive 3 on the same text and output budget. Separate prose and edits. Measure full response time, acceptance and quality. Keep seed and timing eligibility visible.
3. Before testing 4 or 5 again, verify both controller admission and effective capacity in Studio. Validate an opt-out to plain decoding when measured speculation loses, with re-probing and correct cache continuity. No such change has shipped in Test34.

## Flash-Next without the projector

A subsequent Flash-Next EXL3 4.05 bpw session used the matching MTP sidecar, one slot, Q8_0 target KV, F16 draft KV, batch and physical batch 8,192. The cold 145,452-token prompt took 111.174 s (1,308.33 tok/s). Nine completed replies, 145,545–152,020 occupied tokens, 2,922 timed tokens in 75.164 s, **38.87 tok/s**. Individual replies ranged from 33.13 to 47.56 tok/s. No restores. Runtime settings identify the paths in this log. Exact binary hashes were not logged.

**Fixed MTP.** With `mmproj=0`, maximum 4 was outside the Flash-Next adaptive range. Auto28 logged `eligible=0 reason=bounds`, capacity was 3 and there were no adaptive choices. All nine replies had exactly three proposals per verification. 1,797 of 3,375 proposals were accepted (53.24%) across 1,125 verifications. The wider Test34 controller is specific to Nano.

### Comparison at overlapping context

Restrict both sessions to replies ending at 145,000 through 149,999 tokens. Compute throughput from total timed tokens and generation time. The mean round here is the complete generation interval divided by verifications, distinct from sampled window timings.

| Session | Replies | Timed tokens | Decode tok/s | Acceptance | Proposals per round | Emitted per round | ms per round |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Test33](TEST33_RESULTS.md), projector and image history, adaptive up to 3 | 5 | 1,892 | 27.59 | 57.14% | 1.90 | 2.08 | 75.52 |
| Test34, no projector, fixed 3 | 5 | 1,165 | 40.78 | 56.98% | 3.00 | 2.71 | 66.43 |

The observed difference is +47.8%. Acceptance percentages were similar. The new session emitted more tokens per verification and had lower time per round. Controller, image history, build, prompt content, prefix reuse and response lengths differ. The measurements do not isolate projector cost or establish a preferred MTP policy.

### Loaded projector versus actual input

The two Test33 Flash-Next sessions with `mmproj=1` admitted Auto28 for all 21 requests at maxima 2 and 3. They logged 22 image decode batches across six requests, excluding warm-up. Four of those six requests logged a non-probe adaptive choice during text generation. The first two text replies in the maximum-3 session also showed adaptive decisions before any image was processed. Older `Q4R_PROFILE adapt=0` alone cannot diagnose Auto28. Check `Q4R_AUTO28`, `Q4R_AUTO28_REQUEST`, `Q4R_ADAPT` and `Q4R_AUTO28_CHOICE` alongside actual proposal counts.

The server distinguishes a projector being available from media chunks in the effective prompt. Image batches can reduce physical batch size for dense inputs. Both earlier sessions recorded limits down to 1,024 during image processing. Media work during prefill does not by itself establish the cause of the decode gap. There is no evidence here that disabling MTP on image requests improves overall time. Nano has a separate projector restriction. See the [Test35 comparison plan](TEST35_CANDIDATES.md).

## Nano physical batch follow-up

Two additional sessions with MTP off and no projector. At logical batch 1,024 and physical batch 512 the server restored 18,432 tokens. Evaluating the remaining 6,842 took 25.040 s (273.24 tok/s). Decode was 27.71 tok/s. Exclude this partial prompt from cold comparisons.

At logical batch 2,048 and physical batch 1,024 the full 25,274-token cold prompt took 89.110 s (283.63 tok/s). Compared with the earlier 512 physical batch, this saved 6.33 s and increased throughput by 7.1% over one equal-length observation per setting. The cold reply decoded at 27.66 tok/s. All four replies combined yielded 27.59 tok/s. The [2,048 / 2,048 follow-up](TEST34_AUTO_ANALYSIS.md) completed at 292.51 tok/s. Repeated trials remain open.
