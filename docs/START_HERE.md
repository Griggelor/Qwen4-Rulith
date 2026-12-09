# START HERE — current handover, 2026-12-09

**Active branch: test12-decode-observability.** Read [STATUS.md](STATUS.md) current snapshot first. [Previous Test11 handover](https://github.com/Griggelor/Qwen4-Rulith/blob/ecce65bde8aced2fdd5eba7ca9c4737fe6e066b1/docs/START_HERE.md) is historical. Keep main's source baseline and older independent branch pins. No merge/stable release.

## Goal and constraints

Native Windows x64 HIP / gfx1151 Strix Halo using existing Unsloth Studio custom llama.cpp backend. Qwen4-35B-A3B Q8_0 GGUF primary >=50 output t/s at ~200K occupied in 262144 window, ideally 60–80. Preserve on-direct lazy loader, model precision, context, sampling, quality. Flash-Next standard GGUF/mixed/EXL3 regression; Qwen4 EXL3 deferred. No separate GUI/manager/agent framework. Complete hip/ plus sibling .kpack/ portable ZIP, no user installation/scripts, no modification of existing model/backend. Keep independent rollback.

## Read next

[Development contract](../AGENTS.md), [source lock](../source-lock.json), [baseline](BASELINE.md), [portable](PORTABLE.md), [runtime diagnostics](RUNTIME_DIAGNOSTICS.md), [PathFix](FLASH_NEXT_ROCBLAS_REGRESSION.md), [benchmark protocol](BENCHMARK_PROTOCOL.md), [benchmark client](../benchmarks/README.md).

## Resume here

- Test10/11 native exports PASS, exact pins committed (1535dfa / 1550de7), but both complete packaging workflows failed real native compatible MTP header probe (mtp=0 instead of 1). Do not relax expectations, distribute engine-only or repin. See STATUS evidence and root-cause source reasoning.
- Test12 from 1550de7 adds conditional sampler cloning, grouped descriptor sentinel-tail-only initialization at >=8192 rows, native profile correction for local explicit NONE+MTP/DFlash CLI list, default numeric runtime telemetry. Latest **corrected native** run [48356615465](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48356615465), commit 801179cef73ca67178d018b75be524b5a0c8c4cc. Previous 48356081823 is superseded and not a delivery input. New host policy [48356878948](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48356878948) PASS incl. 28 portable fixtures per platform; benchmark CI 48357351826 and 48357976130 PASS, 91 tests confirmed.
- Test12 packaging workflow prepared, 28 actual native synthetic GGUF profile cases, exact runtime/PathFix, explicit override and normalization checks. Only after corrected native full export PASS, exact artifact ID+digest and matching policy/lock, create portable/test12-build.json. Inspect portable CI and archive metadata; no new package yet.
- Do not require intermediate operator tests. Test09 latest complete [16306304760](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48346359727/artifacts/16306304760), Test02-PathFix operator-confirmed rollback. Real 200K and long-image regression still open.
- User wants default compatible performance and optimal logs in real test. New numeric markers are automatic, no user scripts; [RUNTIME_DIAGNOSTICS](RUNTIME_DIAGNOSTICS.md). No GPU sync by new logging. Optional deep GPU timeline separate. Use auto-profile-runtime/-check, sampler-clone-skip, q8-compact-tail/-check, flash-compact-tail/-check in controlled developer A/B. Actual dispatch and parity, exact input/model/head, one context per experimental process; profile timings are not performance evidence.
- Test12 profile includes cumulative Test10/11 optimizations. Explicit overrides authoritative. Native geometry/rollback guards, not arbitrary new default drafter or cap. Dualadaptive is one proposer per cycle greedy experiment, not joint DMTP. NPU compile research separate. No additional GPU claims or stable release.
- On continuation, evaluate new results first, use actual CPU/GPU bottleneck evidence for further native improvements; maintain status snapshot, exact version branches/pins, short current handover. No private logs, prompts, model weights, paths in public Git.

## Code map

instrumentation/ exact source patches; docs/engine-only-test-policy.json reviewed source/spec/SDK/dependency evidence; scripts/ staging/export; portable/ complete package and exact native probes; tests/ C++ host fixtures; benchmarks/ controlled client, support_report.py, runtime_evidence.py, comparison, Flash-Next regression; research/ independent DMTP/Q8/NPU; .github/workflows/ Windows HIP, host policy, per-version packaging, Windows I/O fixtures.
