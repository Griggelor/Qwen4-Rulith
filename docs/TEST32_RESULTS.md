# Test32 · Studio observations on Strix Halo

18 December 2026 · [Package and controls](TEST32_STUDIO.md) · [Test31 observations](TEST31_RESULTS.md) · [Next experiments](TEST33_PLAN.md)

Three operator-reported Test32 runs. The [summarizer](../verification/test32/summarize.py) reads local server counters. The Q4 log shows the older model guard and lacks Test32-specific request markers, so the exact binary identity cannot be inferred from that log alone. No raw logs, user inputs or local paths are included.

| Metric | Qwen4 Q8_0 | Flash-Next EXL3 | Qwen4 UD-Q4_K_XL |
| --- | ---: | ---: | ---: |
| Completed requests | 22 | 13 | 7 |
| Occupied context at request end | 126,698–145,488 | 128,327–146,804 | 126,690–131,177 |
| Generated / timed tokens | 4,505 / 4,483 | 3,523 / 3,510 | 1,906 / 1,899 |
| First uncached prompt tokens | 126,624 | 128,241 | 126,624 |
| First prompt seconds | 77.44 | 119.65 | 107.60 |
| Cold prefill tok/s | 1,635.15 | 1,071.84 | 1,176.78 |
| Timed decode tok/s | **41.23** | **35.77** | **36.25** |
| Median request decode tok/s | 42.16 | 36.41 | 37.98 |
| Accepted / proposed, all sources | 2,374 / 3,444 | 1,925 / 3,214 | 1,018 / 1,762 |
| Verification rounds | 2,109 | 1,585 | 881 |
| Tokens per round | 2.126 | 2.215 | 2.156 |
| Mean round ms | 51.56 | 61.91 | 59.45 |
| Effective batch / ubatch | 8,196 / 8,196 | 8,192 / 8,192 | 2,048 / 512 |
| Main KV | Q8_0 | Q8_0 | F16 |
| MTP depth | Adaptive 1–2 | Adaptive 1–3 | Fixed 2 |

Sum generation time across requests. Subtract the first token of each response because it comes from prefill. Accepted plus verifies equals timed tokens in every aggregate. All used a 262,144 window, one slot, temperature 0.6, top-k 20, top-p 0.95 and presence penalty 1.5 over 64. No reported checkpoint restores. Image-related position warnings warrant follow-up with resume and cancellation checks. Full-model parity and 200K acceptance remain open.

## What changed

Compared with Test31, Q8 and Flash timed rates were 4.1% and 2.0% higher respectively. Different prompts and answer lengths prevent causal attribution. Both earned more tokens per round while taking longer per round. The Test30 timing policy and Test32 lookup were enabled on all 35 eligible requests. Fitting stayed off with `sampler_fit=0`. The native sampler checks point to a grammar object. Keep grammar behavior intact and record the precise reason next time.

| Lookup evidence | Q8 | Flash |
| --- | ---: | ---: |
| Suffix matches / searches | 442 / 2,109 | 192 / 1,585 |
| Verified lookup rounds | 295 (14.0%) | 126 (7.9%) |
| Accepted / proposed via lookup | 354 / 470 (75.3%) | 172 / 277 (62.1%) |
| Accepted / proposed via MTP | 2,020 / 2,974 (67.9%) | 1,753 / 2,937 (59.7%) |
| Mean search cost | 3.39 µs | 3.03 µs |

Lookup is selected on repeated text. Acceptance alone cannot measure its net benefit. Flash accepted 23 of 26 reached third lookup positions. This small, selected sample supports a bounded experiment only.

## Why Q4 needs a matched rerun

Q4 loaded 42/42 layers on GPU and used its embedded head. The Q8 file type check (7 versus 15) excluded Q4 with `reason=family`. All 881 sampler clones were retained. No adaptive lookup, presence snapshot or paired wave32 dispatch was observed. The file mixes Q8_0, Q4_K, Q5_K, Q6_K and IQ4_NL tensors. File type alone cannot choose the kernel. Different KV formats, batch limits, speculative policies and context ranges confound any conclusion about quantization speed.

Filtered server windows show target decode intervals of 39.36, 52.63 and 44.73 ms per pass respectively (1,255, 1,162 and 509 passes). These are host intervals with synchronization, mixed widths and partial coverage. Profile target execution before assigning a cost to individual GPU kernels.
