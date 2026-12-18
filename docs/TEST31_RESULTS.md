# Test31 · Studio results on Strix Halo

18 December 2026. Aggregate observations from three Studio process logs. No model content, private logs, paths or prompts are included. The [Test31 package](TEST31_STUDIO.md) kept the Test30 HIP runtime byte-identical. Package attribution follows the operator report. These logs do not fingerprint every loaded binary.

## Long chat measurements

One slot, 262,144 window, Q8_0 KV, native speculative sampling, default seed, temperature 0.6, top-k 20, top-p 0.95 and presence penalty 1.5 over 64. Different models, prompts, draft limits and occupied contexts prevent a controlled speedup claim.

| Observed | Qwen4 Q8_0 | Flash-Next EXL3 |
| --- | ---: | ---: |
| Completed requests | 9 | 10 |
| End context range | 126,698–140,087 | 128,313–138,768 |
| Cold prompt tokens | 126,624 | 128,241 |
| Cold prompt seconds | 77.04 | 118.47 |
| Cold prefill tok/s | 1,643.57 | 1,082.52 |
| Total processed prompt tokens | 137,520 | 136,083 |
| Aggregate prefill tok/s | 1,587.33 | 1,016.57 |
| Generated tokens | 2,576 | 2,695 |
| Timed tokens / seconds | 2,567 / 64.819 | 2,685 / 76.544 |
| Timed decode tok/s | **39.60** | **35.08** |
| Accepted / drafted | 1,264 / 1,884 (67.09%) | 1,371 / 2,270 (60.40%) |
| Verification rounds | 1,303 | 1,314 |
| Timed tokens per round | 1.970 | 2.043 |
| Mean round ms | 49.75 | 58.25 |
| Skipped sampler clones / checkpoint restores | 1,303 / 0 | 1,314 / 0 |

Subtract one prompt-produced token per completed request from generation. Sum timed tokens and divide by summed generation seconds. Accepted plus verifies reconciles exactly to timed tokens in both runs. Including the first tokens would give 39.74 and 35.21 tok/s. The aggregate prefill measure includes incremental turns and excludes cached tokens.

**Flash emits slightly more tokens per round but spends 8.51 ms longer per round.** It trails by 11.4% in measured decode. To match Qwen4 here, Flash would need approximately 51.60 ms at the same yield or 12.9% more output at the same cost. This is a crossover calculation, not a Test32 forecast.

## What was active

- Auto28 admitted all 19 requests. Choice events for caps 1/2/3 were 5/7/0 and 3/6/4. These events count decisions, not how long each cap ran. Median first eight-sample estimates by depth were Qwen4 39.93/40.26 and Flash 33.16/36.43/34.52 tok/s. The probes cover different text and cannot establish the best fixed depth.
- `Q4R_RATE30 enabled=0` appeared on all 19 requests. No FIT30, DRAW30 or VERIFY29_CHECK/RUN events. Proposal adjustment and presence snapshots ran on both. Native speculation excludes backend sampling. A grammar could block both fit and verification shortcuts, but the original marker does not distinguish it from overrides. [Test32](TEST32_PLAN.md) separates timing from fitting and logs the guards. No grammar or sampler settings need to be changed.
- Both logs show wave32 paired target QSA dispatch. Qwen4 reports Q8 expert reuse. The two processes reached idle and saved state before Studio terminated them. No prompt or model parity test was supplied.

| Mean interval in filtered server windows | Qwen4 (726 passes) | Flash (942 passes) |
| --- | ---: | ---: |
| Draft | 7.53 ms | 4.21 ms |
| Target decode | 36.60 ms | 49.01 ms |
| Catch-up | 1.69 ms | 1.94 ms |
| Sampling | 1.61 ms | 1.73 ms |

[Local summarizer](../verification/test32/summarize.py) selects windows with at least 10 passes, more than one and at most four rows on average, and under 10 ms aggregate gap to reduce idle contamination. These host intervals include synchronization and are a subset, not isolated GPU timings. Even saving Flash's entire draft interval alone would fall short of the inferred 6.66 ms gap at fixed yield. Prioritize target verification and profile the EXL3 path separately.

## DeepSeek 4.1 Flash 1214 · frozen

The HIP selector routed to ds41 with the earlier automatic 2,048 / 2,048 batch plan, four slots and a 71,936 MiB planned expert cache. The Test31 reader was active and all three projection checks reported equal bytes. The dedicated Test31 wide-batch selector was not used. Last reported progress was 6,144 of 24,400 prompt tokens in 96.41 s (63.73 tok/s). Cancellation occurred during the fourth batch. The release count reached 8,192 after cancellation. Four I/O reports sum to 251.16 GiB of direct payload, including the final interrupted turn. No completed prefill or decode result exists. No further DeepSeek run is requested.
