# R5 full-horizon economics — 2026-12-11

Separate synthetic host experiment; no operator steps or production binding. Earlier adaptive timings measured only 64 calls, with initial-build cost displaced into the steady interval on delayed index creation. Compare **total** wall time, first, remaining, largest and mutation-triggering calls for each arm. Exact recent candidates preserve pinned simple proposals, unlike earliest-match compact SAM.

Grid: initial context 8192 / 200000; 64 / 512 / 2048 calls; random, periodic, mixed, and random with deterministic interior edit at one third and deletion of an eighth of prefix at two thirds; seven cyclic rotations of seven arms (1176 cells). All arms see identical authoritative stimulus. Append one known synthetic token per call, not simulated accepted drafts. No claim of model acceptance, real coding trace or actual context compactor. Start context held fixed across horizons; final length differs. Timing includes index creation, exact prefix verification, query, fallback, draft result creation and route selection; excludes construction of synthetic stimulus, mutation itself, result recording and parity assertions. Exact index rebuild counter counts only non-prefix sync, not initial construction; lazy routes can skip a rebuild until next use. Owned vector bytes are a lower bound, excluding map allocation and buckets. Compact index does not expose a rebuild counter here.

Arms: pinned simple, always compact, existing adaptive compact after two exhausted probes, always exact recent index, lazy exact after two or sixteen consecutive exhaustions, and bounded recent plus original simple (never builds an index). Seven cyclic rotations place every arm in every order position once. Four exact arms must match every proposed token vector against original simple after each rotation; 672 vector-list comparisons. Compact arms deliberately differ. Strict report validates grid, accounting, arm routes and aggregate parity; C++ establishes full vector parity. Median total timing is a synthetic comparative observation, not statistical significance or emitted-token throughput.

CI pending. No new default, no engine change. Determine whether exact-policy acceleration amortizes at long horizons, and whether edits erase any gain; only then consider a bounded lifetime policy or linked integration. Actual real coding acceptance remains separate.

## Verified host result — 2026-12-11

[48815432171](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48815432171) PASS at 0e459b9110d97e1b3b5389f0510bc98a3fd73a11; actual job [150089722589](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48815432171/job/150089722589) log: four pinned blobs, 1176 cells, 672 full vector-list parity checks, strict report PASS; all 1176 cell records retrieved. Linux host test step ~45 s. No model or device.

Initial context 200K, total median ms (7 rotated repeats; includes first build and all sync, query, edit-triggered rebuild and route costs, excludes actual synthetic mutation):

| Trace | Calls | simple | compact | compact2 | exact | exact2 | exact16 | recent-simple |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| random | 64 | 16.0498 | 40.6310 | 43.7754 | 26.5992 | 26.5903 | 30.1785 | 16.0095 |
| random | 512 | 128.2400 | 58.2397 | 56.4510 | 35.7263 | 35.7272 | 39.4124 | 128.2801 |
| random | 2048 | 515.7728 | 89.8255 | 86.7921 | 66.7033 | 68.1032 | 70.8308 | 516.0716 |
| periodic | 64 | .0072 | 17.7652 | .0049 | 4.0743 | .0051 | .0047 | .0046 |
| periodic | 512 | .0528 | 32.4692 | .0345 | 13.4886 | .0353 | .0347 | .0347 |
| periodic | 2048 | .2177 | 65.8440 | .1364 | 44.6514 | .1396 | .1399 | .1381 |
| mixed | 64 | 4.2514 | 35.7202 | 35.0395 | 9.5909 | 7.3746 | 10.4190 | 4.2494 |
| mixed | 512 | 37.4154 | 47.4009 | 40.3652 | 18.5175 | 11.6131 | 31.4908 | 37.5169 |
| mixed | 2048 | 142.8982 | 81.6165 | 56.5118 | 49.5103 | 24.6508 | 99.2710 | 142.8981 |
| random-edit | 64 | 15.3170 | 119.5118 | 119.7853 | 53.3458 | 50.9164 | 54.1247 | 15.3658 |
| random-edit | 512 | 122.6957 | 136.1400 | 135.3868 | 62.8680 | 62.5740 | 64.5184 | 122.8112 |
| random-edit | 2048 | 493.4750 | 169.3549 | 167.8471 | 93.4849 | 91.3818 | 94.2643 | 493.5905 |

At 200K / 2048 calls / rotation 0: exact2 random and random-edit proposed zero tokens (so saved host time does NOT imply useful speculation), 1 simple + 2047 exact; edited arm rebuilt twice (~29.77 ms sum of two affected calls). Mixed exact2 22 simple / 1491 recent / 535 exact, 11928 proposed and 10416 matched synthetic trace tokens exactly as simple; periodic 2048 recent, no index built. Mixed exact16 only 227 exact vs 330 baseline. Exact2 owned-vector capacity ~5.79 MB random (351061 map buckets not included), ~2.65 MB mixed (85229 map buckets not included). These are not full allocation measurements. Different starting positions from prior short 64-call study explain different mixed-trace routes; no direct timing comparison across studies. No general two-miss default: all index builds lose at 200K / 64 calls on random/mixed/edited traces; amortization observed at 512+ here. Exact2 reduces 2048-call host boundary time ~7.57x random, ~5.80x mixed, ~5.40x random-edit versus original. Preserve exact-policy candidate separate; next investigate bounded delayed build based on known request budget, actual scan work and history lifetime; do not infer real coding benefit or physical throughput. Initial exhaustive exact-index workflow independent, check separately.
