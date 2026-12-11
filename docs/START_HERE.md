# START HERE — active handover (2026-12-11)

Active branch: `test16-topk-ties`. Read [STATUS](STATUS.md) (top snapshot is authoritative), [review remediation ledger](REVIEW_REMEDIATION_2026-12-11.md), [AGENTS](../AGENTS.md), [BASELINE](BASELINE.md) and [BENCHMARK_PROTOCOL](BENCHMARK_PROTOCOL.md) before engine changes.

## Goal and constraints

Windows x64 HIP/gfx1151 Strix Halo, existing Unsloth Studio; primary Unsloth Qwen4-35B-A3B Q8_0 GGUF unchanged. Target >=50 output t/s at ~200K occupied in 262144 window (60–80 desired), stable multi-hour coding. Preserve Flash-Next GGUF/mixed/EXL3, direct-read loader, precision/sampling/context semantics and original backend. No installation, scripts, SDK, GUI or user-side assembly. Complete hip/ and sibling .kpack/ required. Keep private data out of public Git.

## Current development and operator candidates

- Latest complete diagnostic archive: [Test18 full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272), native/portable CI PASS; includes restore fix, embedded MTP and role-aware QSA diagnostics. Physical validation NOT_RUN. [Test17 full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16524975585) remains independently available.
- Previous performance reference: [Test16 byte-identical full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031); original [portable qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181). Test15 and original backend independent fallbacks. Exact digests and expiry in STATUS.
- R01/R02: historical packaging source fixed; exact original PathFix parent preserved until 2027-01-10 (not permanent). R03/R05/R10 native CI PASS. R08/R09/R11 corrected client suite 205/205 PASS. Test18 complete portable qualification PASS, including eleven additional embedded header probes; no physical GPU evidence.
- New isolated R5 exact recent [786048 exhaustive + 7200 lifecycle + 18 large PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48815009742) and [1176-cell full-horizon PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48815432171); indexing loses at short 200K horizons, exact2 synthetic host savings at 512+ calls, no model benefit established. New [last-token chain CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48817120910) PASS (750 cells; long-chain adversary regresses). Actual [GDN single-CPU scheduler callback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48816517988) PASS 144 extra cells, dt-only 48/48, zero arena delta; [HC](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48816518147) PASS 48 scheduler cells, candidate deps 16/16, +76065–422532 bytes. See STATUS for precise scope.
- No intermediate operator test requested. Actual restored session, GPU parity, long-context performance and Flash-Next regression NOT_RUN. Top-K experimental default OFF. No research or engine-only artifacts in operator backend.

## Resume

1. Test18 is the exact current complete diagnostic reference. Preserve all earlier pins and ZIPs. See PORTABLE and STATUS for actual artifact identity.
2. Inspect [Windows linked R5 retry](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48811637044) (Linux PASS, Windows still in progress at last inspection) and record exact outcome. HC/last-token results above are qualified. R5 linked prior failure was post-link DLL startup 0xC0000135; exact missing module unknown. Compare last-token chain worst-case and short-horizon build cost, then decide bounded fallback and admission by request budget. R1 actual MoE tail ownership, R2 HIP scheduler/parity and R3/R4/R6/R7 device gates remain. Do not mix research into Test18. R08/R11 distinguish candidate/bundle gain from device gain.
3. For the operator pass, use the complete qualified archive and existing Studio flow. Replay the checkpoint restore independently of cold AR/MTP throughput. Compare same-engine speculation off versus explicit internal MTP, same effective settings, at matched occupied context; a separate-head mode is not interchangeable. The current embedded developer matrix mode is baseline-only; do not claim auto-profile activation from it.
4. Collect ordinary Studio logs privately. Developer intake via benchmarks/test16_intake.py; review actual context, QSA/MoE/PLE/draft dispatch, cache behavior, output quality, first-token delay and weighted throughput. Keep check/profiling modes separate from timing, isolate one changed factor. See [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md) and [200K protocol](BENCHMARK_PROTOCOL.md#test16-200k-decode-screening) for prior controlled protocol and updated STATUS for scope.
5. [R1–R7 research checkpoint](DEVELOPMENT_R1_R7.md) remains separate. Linked Windows suffix retry uses only its own binaries and an exact reviewed runtime; actual retry conclusion in STATUS. Experimental dual is one proposer per cycle, not joint DMTP. No device gain inferred from host/native builds.

## Code map

- instrumentation/, tests/: hash-bound engine patches and native host fixtures.
- scripts/, portable/: exact export/staging/dependency/license/PE/header/PathFix gates and pinned full ZIP.
- benchmarks/: matrix, controlled comparisons, cache trajectory/compare, support reports, runtime identity, Flash-Next regression and GPU timeline.
- research/: isolated DMTP, Q8/INT4, heterogeneous/NPU prototypes; no portable payload.
- .github/workflows/: native Windows build, portable qualification and client/host evidence.

[Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [Portable](PORTABLE.md) · [QSA](QSA_DIAGNOSTICS.md) · [DMTP](DMTP.md) · [INT4](INT4_QUANTIZATION_RESEARCH.md) · [Original review](PROJECT_REVIEW_2026-12-11.md) · [Historical handover before remediation](https://github.com/Griggelor/Qwen4-Rulith/blob/d6b149c4441499dfd01896c5f153dd0c2b2674cd/docs/START_HERE.md).
