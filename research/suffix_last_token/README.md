# R5 exact last-token chain — 2026-12-11

Alternative exact-policy host candidate after full-horizon study: one dense head per vocabulary token and one predecessor position per indexed token, only eligible end positions <= n-2, descending chains and exact comparison of preceding k-1 tokens. Start zero excluded; newest matching pattern with too short continuation is decisive empty. No hash or per-pattern allocation. Exact full authoritative prefix validation, rebuild on edit/shrink, no unverified draft token, reject unsupported vocabulary/geometry, reset partial state on allocation failure. Vocabulary explicit, bounded <= 1048576; synthetic benchmark uses 248320, not verified local GGUF header. Retained capacity after reset; vector bytes are owned capacity excluding allocator overhead; fixed-key map comparison excludes map nodes/buckets. Frequent identical final tokens with different prefixes may cause long chain scans; no constant-time guarantee.

Independent exhaustive binary histories (393024), lifecycle two-sequence edits/reset/shrink (2400), context-limit tests (18), invalid vocabulary/draft/length. Compare exact original simple, always fixed-key index, always last-token chain, and both lazy after two exhausted recent probes. Initial 8K/200K; 64/512/2048 calls; five rotating repeats of five arms; random, periodic, mixed, random-edit and adversarial frequent-last-token alternating with random nonzero tokens. 750 timing cells; 600 full token-vector-list comparisons against pinned simple. Candidate scan count/maximum included; no timing claim until CI. Stress can expose candidate worst case and inform fallback, not an actual model distribution. No production integration, default change, operator steps, actual GPU or model acceptance.

## Verified qualification — 2026-12-11

[48817120910](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48817120910) PASS at 0d894440545b88a6ccd97a7c471138a1430055cc; actual job 150095689246 log confirms 393024 exhaustive, 2400 lifecycle, 18 large, 750 cells, 600 full-vector parity and complete-grid report.

Initial 200K, total median ms (5 rotated repeats):

| trace | calls | simple | fixed | last | fixed2 | last2 |
|---|---:|---:|---:|---:|---:|---:|
| random | 64 | 6.2701 | 15.7019 | 2.0616 | 15.8384 | 2.1934 |
| random | 512 | 48.4243 | 21.0737 | 7.9173 | 20.9301 | 8.0466 |
| random | 2048 | 196.5808 | 41.6327 | 28.2761 | 41.7690 | 28.6266 |
| periodic | 64 | .0040 | 2.0534 | 1.1797 | .0030 | .0028 |
| periodic | 512 | .0288 | 7.8933 | 7.0104 | .0196 | .0197 |
| periodic | 2048 | .1143 | 30.4495 | 27.1272 | .0805 | .0779 |
| mixed | 64 | 1.5875 | 4.1523 | 1.2295 | 3.6406 | .6967 |
| mixed | 512 | 14.5951 | 10.1065 | 7.5253 | 6.1289 | 3.5759 |
| mixed | 2048 | 56.4092 | 30.4051 | 28.8338 | 14.2391 | 12.7487 |
| edited | 64 | 5.7434 | 30.3110 | 1.8792 | 30.2670 | 1.9685 |
| edited | 512 | 47.4332 | 36.6199 | 7.6910 | 36.7592 | 7.6362 |
| edited | 2048 | 189.3858 | 56.2785 | 27.5375 | 57.1802 | 27.8191 |
| frequent-last adversary | 64 | 6.7824 | 14.5309 | 7.3565 | 14.8270 | 7.4974 |
| frequent-last adversary | 512 | 57.0618 | 21.4876 | 54.9646 | 21.8076 | 73.7553 |
| frequent-last adversary | 2048 | 225.1614 | 42.1239 | 264.4042 | 42.1467 | 264.2934 |

Rotation 0 at 200K/2048: last2 max chain 7 random, 11852 mixed, 101021 adversarial; adversarial 102922152 total candidate comparisons and zero proposed tokens. Owned vector capacity ~3.64 MB where built, periodic lazy never allocates; mixed 1491 recent, 22 simple, 535 index, 11928 proposed and 10416 matched synthetic trace tokens. Edited two rebuilds. Different host execution from prior full-horizon run: compare only within this run. No model acceptance or GPU timing. Decision: no unrestricted last-chain adoption; bound chain and evaluate flat exact index fallback.
