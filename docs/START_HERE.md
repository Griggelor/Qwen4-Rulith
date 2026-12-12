# START HERE — active handover (2026-12-12)

Active branch: `test16-topk-ties`. Read [STATUS](STATUS.md) (top snapshot is authoritative), [AGENTS](../AGENTS.md), [BASELINE](BASELINE.md), [BENCHMARK_PROTOCOL](BENCHMARK_PROTOCOL.md) and [review remediation ledger](REVIEW_REMEDIATION_2026-12-11.md) before engine changes.

## Goal and constraints

Windows x64 HIP/gfx1151 Strix Halo, existing Unsloth Studio; primary Unsloth Qwen4-35B-A3B Q8_0 GGUF unchanged. Target >=50 output t/s at ~200K occupied in 262144 window (60–80 desired), stable multi-hour coding. Preserve Flash-Next GGUF/mixed/EXL3, direct-read loader, precision/sampling/context semantics and original backend. No installation, scripts, SDK, GUI or user-side assembly. Complete hip/ and sibling .kpack/ required. Keep private data out of public Git. Separate source/host/native/runtime/device/model/performance claims; experimental research remains default OFF.

## Current complete backend

- [Test18 full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272), native/portable CI PASS; restore fix, explicit embedded MTP and role-aware ordinary QSA diagnostics. Physical GPU/Unsloth validation NOT_RUN. Archive expires 2027-01-10T15:13:18Z. [Exact provenance](PORTABLE.md).
- [Test17 full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16524975585) independent. [Preserved Test16 performance reference](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) independently retained. Earlier versions and original installed backend remain independent fallbacks. No new portable package or release from current research. Top-K experimental default OFF.
- R01–R13 review remediation: see [ledger](REVIEW_REMEDIATION_2026-12-11.md). Embedded admission and QSA restore fix native/portable CI PASS; actual internal MTP, original checkpoint failure replay, 200K performance, stable coding and Flash-Next vision remain unqualified.

## Current verified research (not in Test18)

| Work | Last verified result | Next gate |
|---|---|---|
| R1/R4 [MMVQ direct scan](../research/expert_plan_integration/) | [48894909651](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48894909651) source/forced original+candidate objects/full native link and CI-local version smoke off/on PASS. Exact [downloaded evidence fixture](../benchmarks/fixtures/direct_scan_native_8f03552.json) retained; final object equals candidate, 22 PE/4256 local symbols. | Actual device planner+output parity/dispatch, isolated timing. No binary export. |
| R3 [QSA rank](../research/qsa_rank_integration/) | [48895290502](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48895290502) 520200 supported +718 negative guard, full native link [48899607517](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48899607517) PASS; [downloaded evidence](../benchmarks/fixtures/qsa_rank_native_d3eddc8.json) retained. | Runtime version smoke and actual device parity/timing separate. |
| R5 [exact Test18 hybrid](../research/suffix_test18_integration/) | [48896159861](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48896159861) composition and actual linked Linux 1224 API cases each off/on PASS. [48899607495](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48899607495) Windows full native link, PE/runtime version smoke and 1224 linked API cases each off/on PASS; exact downloaded off/on logs retained as fixtures. | Actual local reference traces/target acceptance; no model proof. |
| R5 [paired trace replay](../research/suffix_trace/) | [48900567796](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48900567796) exact linked synthetic 5 positive/12 negative input/8 negative report PASS. Parser fallback correction follow-up [48901007994](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48901007994) PASS (9 negative report + accounted fallback). | local actual reference traces when available, not live model acceptance. |
| Client/analysis | [48900882124](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48900882124) actual 251/251 PASS incl independently downloaded MMVQ report regression; latest [269/269 PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48958101946) incl exact R5 Windows fixtures, rank fixture and GDN log/smoke scope. | Use strict native evidence contract and exact CI project commit; do not infer device results. |
| R2 [GDN alpha](../research/gdn_alpha_integration/) | [48947413256](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48947413256) host 384 cells, 45/48 normal, 48/48 pinned, 288 negative, actual forced original/candidate dispatcher TU PASS. [48947930251](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48947930251) full native link, PE audit, both version smoke modes PASS; independently downloaded reports retained. | Full link/runtime report verified; [actual scheduler lifetime](../research/gdn_alpha_lifetime/) [288 cells PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48948492610): dt-only 48/48, normal 45/48; three T1 N1 dt aliases, zero host arena delta. Separate [dt-only HIP scheduler candidate](../research/gdn_alpha_dt/) [480 host/source cases PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48956646685), actual native TU PASS, [full link/four-mode smoke](../research/gdn_alpha_dt_link/) first CI target-name error corrected, retry pending; device parity/timing NOT_RUN. |
| R1 [late shared tail](../research/hc_late_tail/) | [176 host/source cases PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48957221067); normal 0/16, pinned 16/16; native TU PASS. | [160 scheduler cases PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48957461807): routed+shared 16/16; 0–337920 B extra host arena. [Separate two-dependency candidate](../research/hc_late_tail_deps/) [CI 48957896168](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48957896168) source/320 host cases PASS, two roots 32/32, 26 zero arena delta, native running; no prior-owner takeover. |
| Other R1/R2-state/R6/R7 | Existing host/native probes and scheduler/allocator analyses documented in [R1–R7](DEVELOPMENT_R1_R7.md). | Actual dispatch ownership, device parity/timing, allocation visibility, model GGUF ratio; keep experimental branches separate. |

## Resume order

1. Previous R3/R4/R5 runs verified, exact rank/direct-scan and R5 Windows logs preserved. Base R2 full link/runtime verified; inspect outstanding dt full link/four-mode smoke and R1 two-root native TU; latest 269 clients PASS; use `benchmarks/native_research_build_report.py` with expected full CI commit. Do not start duplicate expensive native builds.
2. Keep the rank-link-only, direct-scan version smoke and suffix model-free API scope distinct. No automatic promotion or merged research binary before actual parity/activation and hardware cost evidence.
3. For eventual consolidated operator pass, [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md) uses complete portable Test18; replay original checkpoint restore independently, then cold/normal AR vs explicit embedded MTP at matched occupied context and same settings. Normal Studio logs only. No intermediate user scripts or research binaries.
4. [200K performance budget](PERFORMANCE_BUDGET_200K.md): evaluate actual disjoint stage costs, isolated matched off/on timings and full output/restore/Flash-Next correctness. Never derive kernel benefit from compiler resources, host timing or absent markers.
5. [R1–R7 checkpoint](DEVELOPMENT_R1_R7.md): continue remaining exact graph/allocator/device gates after evidence. Dual adaptive means one proposer per cycle, not joint DMTP. Model/GPU/device gain NOT_RUN.

## Code map

- `instrumentation/`, `tests/`: hash-bound engine patches and native host fixtures.
- `scripts/`, `portable/`: exact export/staging/dependency/license/PE/header/PathFix gates and pinned full ZIP.
- `benchmarks/`: matrix, controlled comparisons, cache trajectory/compare, support reports, runtime identity, Flash-Next regression, GPU timeline and strict native research evidence.
- `research/`: isolated HC/GDN, QSA, Q8/INT4, suffix/DMTP and heterogeneous/NPU prototypes; no portable payload.
- `.github/workflows/`: native Windows build, portable qualification and client/host evidence.

[Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [QSA](QSA_DIAGNOSTICS.md) · [DMTP](DMTP.md) · [INT4](INT4_QUANTIZATION_RESEARCH.md) · [Original review](PROJECT_REVIEW_2026-12-11.md) · [Previous chronological handover](https://github.com/Griggelor/Qwen4-Rulith/blob/9cc5703f3eade24d80eb9dca69d23fd6edee5b1d/docs/START_HERE.md). Full prior evidence remains in STATUS, research documents and Git history.
