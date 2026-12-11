# START HERE — active handover (2026-12-11)

Active branch: `test16-topk-ties`. Read [STATUS](STATUS.md) (top snapshot is authoritative), [review remediation ledger](REVIEW_REMEDIATION_2026-12-11.md), [AGENTS](../AGENTS.md), [BASELINE](BASELINE.md) and [BENCHMARK_PROTOCOL](BENCHMARK_PROTOCOL.md) before engine changes.

## Goal and constraints

Windows x64 HIP/gfx1151 Strix Halo, existing Unsloth Studio; primary Unsloth Qwen4-35B-A3B Q8_0 GGUF unchanged. Target >=50 output t/s at ~200K occupied in 262144 window (60–80 desired), stable multi-hour coding. Preserve Flash-Next GGUF/mixed/EXL3, direct-read loader, precision/sampling/context semantics and original backend. No installation, scripts, SDK, GUI or user-side assembly. Complete hip/ and sibling .kpack/ required. Keep private data out of public Git.

## Current development and operator candidates

- Latest complete diagnostic archive: [Test17 full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48789152371/artifacts/16524975585), native/portable CI PASS; ordinary QSA graph/score markers. Physical validation NOT_RUN. It predates the restore fix.
- Previous performance reference: [Test16 byte-identical full ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031); original [portable qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181). Test15 and original backend independent fallbacks. Exact digests and expiry in STATUS.
- R13 restore fix host and native Windows HIP CI PASS; engine-only output is NOT a complete delivery. R03 embedded MTP and role-aware QSA native Windows builds in progress at inspection. R05/R10 host fixtures PASS and 196 client tests PASS; expanded client/policy CI pending. R01 historical packaging source fixed; R02 exact original PathFix parent preserved through 2027-01-10 (not permanent). Test18 identity, packaging and native probe contract prepared, but no engine pin/full ZIP until successful actual native export.
- No new consolidated operator ZIP yet, no intermediate operator test requested. Actual restored session, GPU parity, long-context performance and Flash-Next regression NOT_RUN. Top-K experimental default OFF. Do not copy research or engine-only artifacts into a backend.

## Resume

1. Check the current native role-aware QSA build and expanded client/policy runs in STATUS; resolve failures without weakening gates. Keep Test16/17 inputs and outputs immutable.
2. After successful native export, bind actual Test18 engine artifact ID/digest/size and exact source; run mandatory Windows portable qualification including added embedded MTP header probes. R08/R11 distinguish candidate/bundle gain from device gain; activation and parity still require physical evidence. Do not treat host samples as a device activation census.
3. For the operator pass, use the complete qualified archive and existing Studio flow. Replay the checkpoint restore independently of cold AR/MTP throughput. Compare same-engine speculation off versus explicit internal MTP, same effective settings, at matched occupied context; a separate-head mode is not interchangeable. The current embedded developer matrix mode is baseline-only; do not claim auto-profile activation from it.
4. Collect ordinary Studio logs privately. Developer intake via benchmarks/test16_intake.py; review actual context, QSA/MoE/PLE/draft dispatch, cache behavior, output quality, first-token delay and weighted throughput. Keep check/profiling modes separate from timing, isolate one changed factor. See [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md) and [200K protocol](BENCHMARK_PROTOCOL.md#test16-200k-decode-screening) for prior controlled protocol and updated STATUS for scope.
5. [R1–R7 research checkpoint](DEVELOPMENT_R1_R7.md) remains separate. Linked Windows suffix job failed; do not report pending or infer root cause without logs. Experimental dual is one proposer per cycle, not joint DMTP. No device gain inferred from host/native builds.

## Code map

- instrumentation/, tests/: hash-bound engine patches and native host fixtures.
- scripts/, portable/: exact export/staging/dependency/license/PE/header/PathFix gates and pinned full ZIP.
- benchmarks/: matrix, controlled comparisons, cache trajectory/compare, support reports, runtime identity, Flash-Next regression and GPU timeline.
- research/: isolated DMTP, Q8/INT4, heterogeneous/NPU prototypes; no portable payload.
- .github/workflows/: native Windows build, portable qualification and client/host evidence.

[Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [Portable](PORTABLE.md) · [QSA](QSA_DIAGNOSTICS.md) · [DMTP](DMTP.md) · [INT4](INT4_QUANTIZATION_RESEARCH.md) · [Original review](PROJECT_REVIEW_2026-12-11.md) · [Historical handover before remediation](https://github.com/Griggelor/Qwen4-Rulith/blob/d6b149c4441499dfd01896c5f153dd0c2b2674cd/docs/START_HERE.md).
