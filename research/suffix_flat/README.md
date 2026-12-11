# R5 flat exact index and bounded chain — 2026-12-11

The unrestricted last-token chain regressed on frequent last tokens (101021 candidates per query). Two isolated remedies: flat open addressing with latest exact pattern start, <=50% load sized by eligible positions, no per-pattern allocations; and bounded last-token chain with explicit exhausted (not no-match) at 128 examined positions, then promote to flat for fixture lifetime and release the chain. Flat hash collisions always compare exact tokens; worst-case collision work still not bounded to constant time. No production or default change. All authoritative histories validated exactly, including rebuild after edit/shrink; no speculative insertion. Both preserve latest match, position-zero exclusion and decisive empty.

Exhaustive binary cases (786048, forced full hash collisions included), 2400 lifecycle cases, 18 context-limit cases; bounded partial probe correctness on decisive and exhausted cases. A/B compares original simple, lazy fixed2, last2, flat2 and hybrid2 on initial 8K/200K, 64/512/2048 calls, random/periodic/mixed/edited/frequent last/frequent pair stimuli, five rotated repeats: 900 cells, 720 full-vector-list parity checks. Hybrid promotion is permanent per fixture, not a server policy; no request lifetime or acceptance integration. Timing includes index creation, prefix validation, fallback, rebuilds and route choice, excludes synthetic edit itself. Reported vector capacity excludes fixed map allocations and peak during reallocation. No actual model or GPU evidence; CI pending.

## Verified host result — 2026-12-11

[48819662803](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48819662803) PASS at 02ddf8996cd1d3e9148849fe8efe48ed511cab53; actual job 150104766907 log: 786048 exhaustive, 2400 lifecycle, 18 context-limit, 172416 exhausted bounded probes, 900 complete timing cells and 720 full-vector-list parity checks, strict report PASS.

Initial 200K total median ms (5 rotated repeats):

| trace | calls | simple | fixed2 | last2 | flat2 | hybrid2 |
|---|---:|---:|---:|---:|---:|---:|
| random | 64 | 9.1180 | 22.4257 | 2.7804 | 3.5095 | 1.6109 |
| random | 512 | 69.1828 | 25.7557 | 9.7581 | 10.3989 | 8.4258 |
| random | 2048 | 279.7836 | 49.8377 | 34.0443 | 34.8803 | 32.8340 |
| periodic | 64 | .0083 | .0046 | .0046 | .0045 | .0047 |
| periodic | 512 | .0641 | .0362 | .0362 | .0363 | .0360 |
| periodic | 2048 | .2544 | .1439 | .1441 | .1434 | .1441 |
| mixed | 64 | 2.2864 | 4.4504 | .9790 | 1.6601 | 2.0593 |
| mixed | 512 | 20.7115 | 7.3476 | 4.2861 | 4.5563 | 4.9420 |
| mixed | 2048 | 82.3046 | 17.0593 | 15.3699 | 14.1397 | 14.3500 |
| edited | 64 | 8.3749 | 57.6102 | 2.6175 | 7.6014 | 2.1708 |
| edited | 512 | 67.4565 | 56.5932 | 9.5586 | 14.2514 | 8.7309 |
| edited | 2048 | 269.6536 | 84.6446 | 32.8911 | 37.7468 | 32.3834 |
| frequent last | 64 | 10.1811 | 18.7237 | 9.9662 | 3.6433 | 3.8591 |
| frequent last | 512 | 81.9213 | 26.2029 | 92.3817 | 10.6883 | 11.0462 |
| frequent last | 2048 | 324.0749 | 54.0771 | 314.6878 | 35.4047 | 35.5871 |
| frequent pair | 64 | 9.2732 | 21.3279 | 6.9427 | 3.8230 | 4.1826 |
| frequent pair | 512 | 76.2597 | 26.7982 | 53.0428 | 10.9243 | 11.2365 |
| frequent pair | 2048 | 303.6795 | 51.0026 | 204.5011 | 35.6276 | 36.1050 |

At 200K/2048 rotation 0: hybrid random 2047 chain calls, max 7; mixed 1491 recent,22 simple,13 chain,522 flat, one exhaustion at 128; frequent last and frequent pair both promote once (max 128), periodic all 2048 recent, zero index capacity. Edited two rebuilds, max 7 chain comparisons. Owned vector capacity ~3.64–3.70 MB when built; not peak memory. Frequent pair 3136 proposed/196 synthetic trace matches, random/frequent-last zero proposals. Same exact vectors as pinned simple. Short-horizon 200K gains in this grid but not proof for real requests or for every history; flat hash worst case still linear, full authoritative prefix scan costs remain, need safe fallback and explicit admission/limits before linking. Do not compare absolute ms across CI hosts. No GPU or actual acceptance.

## Bounded hybrid actual API candidate (pending CI)

Reusable research-only HybridDraftBoundary, at most four sequences, <=262144 context and explicit supported token-ID ceiling 262144 (not model-vocabulary discovery). Existing pure-text position and sampled/result_q fallback gates preserved. A decisive bounded recent probe needs no extra full prefix scan; indexed paths validate new authoritative tokens exactly; unsupported returned token falls back. First exhausted recent call uses original; second can allocate chain, at most 128 checked chain candidates, then release chain and promote to flat. Separate bounded-flat version caps insertion/query/rehash probing (default 256 occupied-slot comparisons; rehash may fail earlier). Any allocation, range or probe-budget failure discards candidate state and disables that sequence until reset/invalid geometry; false never means a valid empty result. No production default, no user steps. Original measured unbounded flat/last experiment unchanged.

Host fixture covers actual routes, invalid geometry, cap, edits, shrink, independent sequences, forced collision-budget disable and invalid indexed history; verifies successful outputs exactly against pinned simple. Linked Linux experiment stages only clean exact upstream, builds original llama-common and separate target, 1224 actual API calls each off/on including 200K histories, exact proposal parity, route marker requires actual recent/chain/flat/promotion/fallback in opt-in and absence off. No model or target acceptance, no GPU, no Windows linked proof. Do not mix with compact research or Test18. CI pending.

## Windows-linked qualification follow-up — 2026-12-11

- Exact hybrid Windows qualification prepared: extend existing linked Windows driver with explicit compact/hybrid target and environment allowlist; stage only its own engine/executable plus exact audited Test18 dependency reference, retain logs, bounded model-free off/on smoke, validate phase/route evidence and negative fixtures. New Windows job pending; no model, physical GPU, production or delivery claim. Compact default unchanged. R5 exact hybrid Linux prior PASS unchanged.


## CI checkpoint — 2026-12-11

- R5 [exact hybrid Windows/Linux CI 48856201912](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48856201912) at 68e5a58: boundary job 150234516882 PASS actual route counts and 2 parser fixture tests; linked Linux job 150234516267 PASS 1224 actual API cases each off/on, exact proposal parity; on recent=951 chain=7 flat=7 fallback=88 promotions=1 disabled=0 max_chain=128; strict reports both PASS. Windows job 150234516942 in progress at inspection (native link/smoke step). Shared driver compact regression [48856201421](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48856201421) Linux PASS, Windows 150234515613 in progress. Other host/TU workflows 48856201383/48856201471/48856201434 PASS. No model or physical GPU evidence.

## CI checkpoint — 2026-12-11

- R5 exact hybrid [48856201912](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48856201912) ALL PASS at 68e5a58: actual Windows job 150234516942 log inspected, build/link, 23 x64 PE/4254 local symbols, server --version, off/on each 1224 actual API cases and strict report PASS, exit 0; on recent=951 chain=7 flat=7 fallback=88 promotions=1 disabled=0 max_chain=128 (same as Linux); off no route marker. Boundary job 150234516882 PASS incl two parser tests. Shared driver compact regression [48856201421](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48856201421) both jobs PASS, actual Windows job 150234515613 build/link, 23 PE/4255 symbols, off/on 1200 each (0/74 intentional differences), exit 0. No model acceptance, device execution, full dynamic-load or production proof.
