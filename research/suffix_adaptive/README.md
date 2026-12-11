# R5 adaptive recent/compact suffix research — 2026-12-11

Separate host experiment, no production or Test18 modification. Prior full-boundary data show indiscriminate compact synchronization is much more expensive on recent repeating traces. New exact bounded recent search preserves pinned simple behavior if it can prove the nearest match, including decisive empty when that match lacks the minimum continuation. Budget exhaustion is not a no-match result. After two consecutive exhausted probes, try existing compact index; before that, or on its supported failures, call original simple. Compact policy deliberately uses earliest nonoverlapping match, not simple's most recent. Skipped index calls never bypass authoritative exact sync at next compact call. No server/sampler/KV integration; pure text stimulus only; no actual acceptance.

[CI 48812207501](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48812207501) PASS job 150078300253, source a198d8ef28e67af24930726746c5b3b2a8c24c7a. Extracted exact pinned original simple source and license. 589664 exhaustive/sequence lifecycle checks, 188640 exhausted probes, 26 recent/32 baseline/70 compact lifecycle routes. 81 timing cells, 3 context sizes x 3 traces x 3 rotated orders x 3 arms. 64 calls per cell, first and subsequent 63 wall-time sums measured separately. No physical GPU.

At 200K (ranges of 3 rotated repeats; times below are **total for calls 2–64**, not per-token model latency):

| Trace | Exact simple | Always compact | Adaptive | Adaptive routing |
|---|---:|---:|---:|---|
| random | 15.761–17.500 ms | 1.921–2.202 ms | 39.549–44.052 ms | 1 baseline + 63 compact |
| periodic | 7.381–9.265 us | 1.903–1.912 ms | 5.368–5.834 us | 64 recent |
| mixed | 6.033–6.475 us | 1.948–2.141 ms | 4.379–5.678 us | 64 recent |

Always-compact first call includes index build: random 41.181–44.352 ms, periodic 21.288–21.702 ms, mixed 33.334–36.500 ms. Adaptive random moves the build to call 2, which is why the subsequent-63 sum is worse. First-call time must be added for full-horizon comparisons. Random has zero proposed tokens on all arms. Periodic 512/512 trace matches all arms. Mixed exact simple/adaptive 443/512, compact 476/512; no actual target-model acceptance and no presumed net inference benefit. Nanosecond timings are synthetic Linux host observations, not Windows timings. No claim that small differences between recent/simple are stable.

Decision: keep default OFF and no production binding. Two-miss threshold rejected as general policy for short horizons. Next evaluate longer uninterrupted horizons and amortization, explicit rebuild accounting and real coding trace acceptance before any promotion. No operator steps.
