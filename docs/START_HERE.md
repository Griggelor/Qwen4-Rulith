# START HERE — Test16 active handover

Active branch: `test16-topk-ties`. Native Test16 engine and portable package are frozen; offline developer tools can improve independently. Read [STATUS](STATUS.md) (top snapshot is authoritative), [AGENTS](../AGENTS.md), [BASELINE](BASELINE.md) and [BENCHMARK_PROTOCOL](BENCHMARK_PROTOCOL.md) before any engine changes.

## Goal and constraints

Windows x64 HIP/gfx1151 Strix Halo, existing Unsloth Studio; primary Unsloth Qwen4-35B-A3B Q8_0 GGUF unchanged. Target >=50 output t/s at ~200K occupied in 262144 window (60–80 desired), stable multi-hour coding. Preserve Flash-Next GGUF/mixed/EXL3, direct-read loader, precision/sampling/context semantics and original backend. No installation, scripts, SDK, GUI or user-side assembly. Complete hip/ and sibling .kpack/ required. Keep all private data out of public Git.

## Current candidate and evidence

- [Test16 complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499) expires 2026-12-16 21:38:16 UTC; SHA256 `020ebc4d04dd59ff27845d73f337d234d62e9c26f6594827712f65b5e7414543` (outer Actions archive).
- [Native CI 48403709478](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48403709478) PASS, source d221daaaef1b059f027254f03c26a7182f1d3cfb; portable pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable CI 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) PASS.
- [Test15 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470). Original backend and Test02-PathFix remain independent. No stable release.
- Last confirmed developer benchmark CI: 177 tests PASS ([48632336741](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48632336741)). Actual device parity, long-context performance, Flash-Next long vision and stability NOT_RUN. Top-K remains experimental default OFF. W4A4 and XDNA2 research separate; no actual model conversion.

## Resume

No blind Test17, no operator intermediate tests. Consolidated real-system run when operator requests using [ECHTSYSTEM_TEST](ECHTSYSTEM_TEST.md); collect ordinary Studio logs privately. Developer-only initial intake via benchmarks/test16_intake.py, then inspect actual occupied context, QSA/MoE/PLE/draft dispatch, cache behavior, output quality and weighted throughput; then isolate bottleneck and compare exact controlled conditions. Check mode and profiling separate from throughput. Experimental dual is one proposer per cycle, not joint DMTP. Do not equate host model, CI or external benchmarks with measured GPU performance.

## Code map

- instrumentation/: hash-bound engine patches and replay; tests/: native host fixtures.
- scripts/, portable/: exact export/staging/dependency/license/PE/header/PathFix gates and pinned full ZIP.
- benchmarks/: matrix, controlled comparisons, cache trajectory/compare, support reports, runtime identity, Flash-Next regression and GPU timeline.
- research/: isolated DMTP, Q8/INT4, heterogeneous/NPU prototypes; no portable payload.
- .github/workflows/: native Windows build, portable qualification and client/host evidence.

[Runtime diagnostics](RUNTIME_DIAGNOSTICS.md) · [Portable](PORTABLE.md) · [QSA](QSA_DIAGNOSTICS.md) · [DMTP](DMTP.md) · [INT4](INT4_QUANTIZATION_RESEARCH.md) · [Historical handover at previous commit](https://github.com/Griggelor/Qwen4-Rulith/blob/c01ea887988bc84b344da669892af0d2c1eee2e1/docs/START_HERE.md).

## Current research follow-up (2026-12-10)

- [Expert planner](../research/expert_plan/README.md): four-arm host/native CI PASS [48486138767](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48486138767), device NOT_RUN.
- [QSA metadata, ordered block expansion and grouped combined pipeline](../research/qsa_metadata/README.md): host/source/native compile PASS [48550914521](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48550914521), device NOT_RUN; three probes preserve the shared ordered selection. [Integration gates](../research/qsa_metadata/INTEGRATION.md).
- Developer-only QSA/speculation diagnostic models and complete-grid report parsers, client CI [48632336741](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48632336741) PASS 177 tests.

- [Actual upstream host graph and allocator study](../research/qsa_graph/README.md): [48581498238](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48581498238) PASS, 0/288 broad regions admissible by conservative host gates; 192/192 narrow three-op chains meet host gates only. Broad contiguous fusion blocked; device evidence required before native matcher work.

- [Ordinary real-system intake](../benchmarks/test16_intake.py): qualified [48632336741](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48632336741), target-end observations and review flags only, no controlled performance or stability claim.

No production source/pin/ZIP changed. Do not copy research artifacts into backend. Consult top STATUS for exact artifacts, evidence and next physical qualification.
