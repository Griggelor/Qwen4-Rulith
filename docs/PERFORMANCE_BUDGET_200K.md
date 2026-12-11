# 200K performance budget — research only (2026-12-11)

**Latest verified direct-scan checkpoint (2026-12-11):** [241/241 Windows client tests PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48889385426) at `569cf10`, actual job 150351646475 log inspected (0.624 s; all six direct-scan tests OK). Ordinary support/intake preserves bounded exact geometry and check evidence, reports malformed/orphan/duplicate/failure markers and rejects research evidence in existing production-phase validation. [Schema-3 source](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48888831957) at `2882ea8` PASS: 4548 host keys + cross-language parser fixture, 49 reviewed patches replayed, staged MMVQ SHA256 `5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03`. Native Windows compile/link job 150349716505 still in progress at inspection; earlier schema-2 job 150347460252 [48888182236](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48888182236) also in progress, not the current candidate. No physical GPU run, no export, no achieved parity or timing claim. Existing portable Test18 and reviewed policy untouched. Next: inspect actual native logs for original/candidate objects, HIP module and linked server, record exact result/fix failure; then establish actual device planner+output parity and matched off/on timings, separately from restore/Flash-Next qualification. Do not start another expensive native build before evaluating these jobs.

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

## Actual TU qualification and next gate

- Actual Test18 direct-scan TU [48881796755](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48881796755) BOTH PASS at be93a08. Linux source job 150325024231 and Windows 150325024593 actual logs inspected: exact 49-patch replay, original full `ggml/src/ggml-hip/CMakeFiles/ggml-hip.dir/__/ggml-cuda/mmvq.cu.obj` compiled, stage original SHA256 7dd14edf46b2175af532d9ca927710165ee3b038f336570a5bb7f712a861f224 -> candidate 97e985494e576948f32d1c12c8434591571c3acb94290c096726a52f24e17d15, default OFF modified=1, actual candidate object recompiled PASS. No final link, artifact/export, GPU execution, device parity or inference timing; Test18 remains exact operator candidate. Current bounded log key is family/orientation/width/cap8/fusion mode, NOT full K/M or activation-channel coverage (Qwen admits other aligned inner dimensions); next integration qualification must distinguish exact geometry/channel before claiming full dispatch coverage. Do not equate launched marker with actual execution. Exact planner resource fixture regression [48882586834](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48882586834) SUCCESS, actual job 150327777113; test_exact_planner_actual_resources (test_kernel_resource_report.KernelResourceTests.test_exact_planner_actual_resources) ... ok; Ran 235 tests in 0.709s; OK.

Direct scan retains original scan complexity but removes the job aggregate. Standalone compiler remarks show LDS 0–320 B vs ~40 KiB and no scratch/spills, not a model throughput estimate. Compare this conservative candidate independently before mask/compaction or other research promotions. No interim operator task.
