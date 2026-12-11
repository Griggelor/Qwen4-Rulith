# 200K performance budget — research only (2026-12-11)

The target is 50 output t/s at approximately 200K occupied context (60–80 desired). This is a wall-clock budget, not a sum of synthetic kernel speedups. No new physical run has been observed. Test18 remains unchanged.

| Target | Output token budget | Example reduction from hypothetical 25 t/s AR |
|---|---:|---:|
| 50 | 20 ms | 50% |
| 60 | 16.667 ms | 58.333% |
| 80 | 12.5 ms | 68.75% |

For full nonterminal speculation cycles, expected emitted = 1 + sum of conditional acceptance prefix survival probabilities. At a fixed hypothetical width two and conditional probabilities 0.5/0.5, expected emitted = 1.75; 50/60/80 output t/s require cycles no longer than 35/29.167/21.875 ms. These are illustrative inputs, not measured Qwen4 acceptance. Do not equate aggregate accepted/drafted with conditional probabilities.

For a disjoint wall component costing c within total cycle T, the target deadline D can be met by optimizing only c at a finite factor s if T-c < D and T>D. Then s >= c/(D-(T-c)). If T-c >= D, a finite speedup in that component alone cannot suffice. Do not add reductions from overlapping graph/CPU/GPU intervals. The current timeline categories are sampled corrected graph intervals, not a mutually exclusive wall partition.

Example developer-only scenario:
```json
{"stage_ms":{"qsa":24,"attention_other":0,"moe_routed":0,"dense_ple":0,"hc_gdn":0,"draft":0,"restore":0,"other":16},"conditional":[],"verify_rows":1,"speedups":{"qsa":6}}
```
This deliberately hypothetical 40 ms AR cycle reaches 20 ms at 6x QSA speedup; 80 t/s is impossible through QSA alone because 16 ms remains. Not an assertion that QSA actually occupies 24 ms.

Run the developer tool with a local scenario JSON and a new output file. The report also expresses routed Q8 payload per expected emitted token for explicitly supplied target rows. At the pinned geometry, one target row touches 1,069,547,520 logical routed bytes; no physical memory bandwidth is inferred. Uniform independent routing and perfect reuse bounds are separate logical scenarios.

## Priority for physical evidence

1. **Correctness first:** Test18 restore replay, actual internal MTP admission, greedy parity, Flash-Next regression. Without this, no release candidate.
2. **Attribution:** controlled AR versus fixed-width internal MTP at matched 200K; separate uninstrumented timing, profile and kernel checks. Identify actual draft/verify/restore/graph costs and context trajectory, not allocated window.
3. **R3/R4:** measure actual QSA and routed/dense shapes, then exact native reference/candidate parity and timing; existing source-level data/geometry savings do not imply wall-time shares.
4. **R1/R2:** only promote verified dispatch ownership and real safe closure; overlapping fusion must not be double counted.
5. **R5:** model-free exact proposal equivalence is not model acceptance or net cycle benefit; establish real coding proposals and full request cost.
6. **R6/R7:** actual allocation/visibility and real GGUF weighted compression gates before any performance assertion. Avoid assuming compression saves memory traffic or that a mapped allocation is zero-copy.

Priority is a developer-selected sequence based on dependencies, not a measured ranking of potential gains. No extra operator steps or research binary delivery.

## QSA / MoE follow-up — host and native qualification

- Exact original QSA expansion versus grouped and bounded rank: 1920 scalar rank cases, host/native PASS; 576 device timing cells plus 48 malformed correctness-only cases prepared. Five workgroup barriers in the valid rank path versus 45 sorting-stage barriers plus original initialization; different LDS footprint, atomics and occupancy, no measured benefit.
- Actual reviewed routed Q8 reuse MMVQ with original versus bitmask planners: host extraction/native PASS; 504 timing cells prepared. Separate fixed-grid compact mode: 3584 host routing cases/21504 task-grid checks and native PASS; additional 504 cells prepared. The synthetic repeated-routing case at 8 rows and M512 has 64 slots, 8 active jobs, 8192 rectangular groups of which 7168 are empty; compact arm changes launched groups and adds a device list, not the number of active arithmetic tasks. Fixed 4*reported CU grid is a research choice; not tuned or qualified on real device.
- Strict reports preserve distinct modes, reference paths and complete grids. No timings, compression/acceptance estimates or inference rate have been inferred from CI. See STATUS for exact artifacts and tests. Next gate is physical byte parity, timing and actual dispatch with real model routing; keep fused/shared paths out until separately qualified.

## Fused and native nonreuse follow-up

- Exact fused/shared Q8 reuse and compact paths, then actual native original nonreuse reference (default R4=1, fused 2 rows, unfused 4 rows per workgroup): host and native PASS, 227-client PASS. Five separate 504-cell modes now exist: planner-only comparison with same reuse kernel, compact versus narrow rectangular, fused compact versus narrow rectangular, original nonreuse versus reuse/compact (unfused), original nonreuse versus reuse/compact (fused). Not 2520 executed GPU measurements. Use the same-mode narrow rectangular/compact comparison for incremental attribution and original nonreuse comparison for cumulative attribution; never multiply the ratios from separate modes.
- Shared expert adds one independent task group and two weight matrices, not eight routed picks. Later down, sigmoid gating and tail ownership remain outside this study. Compiler resource remark diagnostics pending; no occupancy or speed inference.
- First physical qualification remains the exact Test18 correctness/occupied-context comparison and private ordinary Studio logs. No new operator package or research script requested. Do not promote until physical parity, dispatch and controlled model performance evidence exist.
