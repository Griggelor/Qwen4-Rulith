# START HERE — current handover, 2026-12-09

**Active branch: test11-moe-compact.** The current gate table in [STATUS.md](STATUS.md) is authoritative; older entries are retained as history, not instructions to repeat previous steps. [Previous extensive handover](https://github.com/Griggelor/Qwen4-Rulith/blob/868505cda9dee88907a502c2f8fcd2e927050548/docs/START_HERE.md) remains in Git. The original source baseline on main and the earlier test branches are rollback references. Do not merge or alter earlier engine/artifact pins.

## 1. Goal and user constraints

Native Windows x64 HIP / gfx1151 Strix Halo inference engine using existing Unsloth Studio custom llama.cpp backend. Qwen4-35B-A3B Q8_0 GGUF primary (>=50 output t/s at ~200K actually occupied tokens in 262144 window, 60–80 desired); preserve direct-read `--load-mode none --lazy-mode on-direct`, weights, context, sampling and model quality. Flash-Next standard GGUF, mixed and EXL3 regression; Qwen4 EXL3 deferred. No separate GUI, model manager, training pipeline or agent framework. Original models and engine untouched; parallel rollback directories. Complete portable hip/ plus sibling .kpack/, no user-side setup or scripts.

## 2. Read in this order

1. [Current gate status and full chronological evidence](STATUS.md)
2. [Development contract](../AGENTS.md)
3. [Source provenance](BASELINE.md) / [immutable source lock](../source-lock.json)
4. [Portable delivery](PORTABLE.md) / [packaging/license gates](PACKAGING.md) / [Flash-Next PathFix](FLASH_NEXT_ROCBLAS_REGRESSION.md)
5. [QSA/MTP findings](QSA_DIAGNOSTICS.md) / [optimization history](OPTIMIZATION.md)
6. [Benchmark protocol](BENCHMARK_PROTOCOL.md) / [benchmark client](../benchmarks/README.md) / [GPU profiling](../benchmarks/PROFILING.md)

## 3. Resume from this exact checkpoint

- Test09 latest complete portable [artifact 16306304760](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48346359727/artifacts/16306304760), no GPU qualification. Test02-PathFix operator-confirmed fallback.
- Test10 [native 48345781708](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48345781708) and Test11 [native 48348733600](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48348733600) source gates passed, full HIP compile running at last check. Test10/11 host and benchmark fixtures pass at previous checkpoints. Do not confuse in-progress compile with completed export.
- Test11 packaging preparation commit d196a83: separate exact version/branch/workflow/commit/artifact digest gate, mandatory unchanged PathFix, portable startup and actual native synthetic GGUF profile probe extended for MoE defaults. New policy CI [48350580003](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48350580003) PASS, 26 portable fixtures on each platform. New Test11 auto-profile-moe / auto-profile-moe-check phases (ddbe8ea), benchmark CI [48351446854](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48351446854) PASS, 87 tests. Legacy Test10 profile phases cannot qualify Test11; exact new MoE marker and one occupied context mandatory. No native patch or source lock change; no speculative build pin.
- Check current Actions results first. If native PASS and exact artifact metadata available, create matching Test10 and Test11 immutable pin on their own branch (do not copy Test10 policy from Test11). Native source replay, patch and post-source hashes, SDK/dependency/licensing, candidate export and no-model smoke must all PASS. The packaging pin push starts independent packaging, not native recompilation. Check resulting archive/metadata and record evidence. If failed, diagnose and repair narrowly; never change a pin to an arbitrary build.
- Test11 automatic profile includes Test10 QSA prerequisites + model-scoped PLE/QSA/Q8/MTP/DFlash2 fast paths and new shared descriptor scan plus eligible Flash-Next compact MMQ. Explicit overrides remain authoritative; master off disables only auto defaults. No auto drafter, cap, dual, ring/rewind, NPU or check modes. Actual fast-path markers and GPU parity still required.
- Do not ask for intermediate operator tests. Prepare a cumulative candidate with standard defaults and preserve all previous packages. The release gate includes real Qwen4 Q8_0 8K/200K, MTP off/fixed1..4/adaptive, long-context Flash-Next text/vision (including >=72K and 200K), actual dispatch, exact applicable kernel parity checks separately from timing, cache and speculative rollback, retrieval/coding and multi-hour stability. Same model/head/corpus/config, greedy hashes, >=3 repeats for timing, no profiling in throughput results. See benchmark protocol.
- Dualadaptive: MTP and DFlash2 resident, one proposer per cycle plus AR fallback, greedy single slot only; not joint DMTP. No automatic dual. XDNA2 single-core and 32-core compiled separate research prototypes, no physical-device evidence; not a HIP release prerequisite.

## 4. Code map

- `instrumentation/`: exact source-hash gated native patch specifications and applicator. `docs/engine-only-test-policy.json`: reviewed patch/dependency fingerprints. `source-lock.json`: immutable original pins; initialization labels are historical, not CI status.
- `scripts/`: native staging, dependency/license evidence, export gate. `portable/`: version-specific candidate policy and complete archive, exact PathFix, header-only profile probe; historical pins remain immutable. `hardware/`: historical read-only/assembly tools, not operator prerequisites.
- `tests/`: extracted actual native C++ helper fixtures; `benchmarks/`: dedicated server/matrix/Flash-Next tests, actual dispatch markers, strict comparison and evidence hashing. `research/`: isolated dual-controller and Q8/NPU research.
- `.github/workflows/`: exact native Windows build, Linux/Windows host tests, independent per-version packaging, Windows file-I/O fixtures. No GPU hardware runner.

## 5. Rules for next handover

Keep this file short and current; update STATUS current snapshot plus dated evidence, not duplicated historical resume blocks. README and PORTABLE refer to the current snapshot. Update main documentation pointer when advancing the active branch; do not change main engine baseline/pins. Report source, host, CI build, package, GPU parity, performance and stability separately (PASS/FAIL/NOT_RUN/BLOCKED). No private logs, prompts, model weights or local paths in public Git. No release or performance promotion without real hardware evidence.
