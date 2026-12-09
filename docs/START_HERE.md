# START HERE — current handover, 2026-12-09

**Active branch: test13-qsa-pair-decode.** Read [STATUS.md](STATUS.md) current snapshot first. [Test12 handover](https://github.com/Griggelor/Qwen4-Rulith/blob/a719defd596a8f0a5de2cb714e50cfb02336e988/docs/START_HERE.md) is historical. Keep main's source baseline and older independent branch pins. No merge/stable release.

## Goal and constraints

Native Windows x64 HIP / gfx1151 Strix Halo using existing Unsloth Studio custom llama.cpp backend. Qwen4-35B-A3B Q8_0 GGUF primary >=50 output t/s at ~200K occupied in 262144 window, ideally 60–80. Preserve on-direct lazy loader, model precision, context, sampling, quality. Flash-Next standard GGUF/mixed/EXL3 regression; Qwen4 EXL3 deferred. No separate GUI/manager/agent framework. Complete hip/ plus sibling .kpack/ portable ZIP, no user installation/scripts, no modification of existing model/backend. Keep independent rollback.

## Read next

[Development contract](../AGENTS.md), [source lock](../source-lock.json), [baseline](BASELINE.md), [portable](PORTABLE.md), [runtime diagnostics](RUNTIME_DIAGNOSTICS.md), [PathFix](FLASH_NEXT_ROCBLAS_REGRESSION.md), [benchmark protocol](BENCHMARK_PROTOCOL.md), [benchmark client](../benchmarks/README.md).

## Resume here

- Test10/11 native exports PASS, exact pins committed, but both complete packaging workflows failed real native compatible MTP header probe (mtp=0 instead of 1). Do not relax expectations or distribute engine-only.
- Test12 corrected local explicit NONE+MTP/DFlash CLI list, adds conditional sampler cloning, MoE descriptor tail initialization and default numeric runtime telemetry. Corrected native [48356615465](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48356615465), 801179cef73ca67178d018b75be524b5a0c8c4cc, source gates PASS, compile running at last check. Host/client PASS. First 48356081823 superseded. Pin Test12 on Test12 branch only after full native export PASS, exact provenance; independent portable native probes required.
- Test13 from a719def adds paired-key QSA decode for 8192..65536 block keys, 1..4 queries within existing Wave32 native guard; two keys per wave, NQ LDS specialization, default-on compatible profile with individual override. Native commit b3d51a66c208249f4c56b1c167be48d09a8837c1, [48359672488](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48359672488) exact source/patch gates PASS, compile running. New host policy [48360040591](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48360040591) queued; initial benchmark [48359938271](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48359938271) PASS (93 tests), latest weighted-context benchmark [48360258834](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48360258834) IN_PROGRESS at last inspection. Prepare immutable Test13 pin only after native export PASS and host/client gates; package requires 31 actual native synthetic header probes including all Test12 normalization/override cases, exact PathFix, PE/ZIP closure. No Test13 ZIP yet.
- No intermediate operator tests. Test09 latest complete [16306304760](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48346359727/artifacts/16306304760), Test02-PathFix operator-confirmed rollback. Real 200K and long-image regression open.
- Automatic logs plus weighted context-end summaries, see RUNTIME_DIAGNOSTICS. Use auto-profile-pair/-check, qsa-pair-decode/-check vs qsa-wave32-decode on same binary, one occupied context, actual pair-width evidence, separate parity/timing. Older auto-profile phases not suitable for Test13 defaults. User-side scripts not required.
- No silent model, sampling, drafter, draft-cap or device changes. Native guards and explicit overrides. Dualadaptive single proposer per cycle experimental, NPU separate. No GPU speed claims.
- On continuation, evaluate new results first, use actual CPU/GPU bottleneck evidence for further native improvements; maintain status snapshot, exact version branches/pins, short current handover. No private logs, prompts, model weights, paths in public Git.

## Code map

instrumentation/ exact source patches; docs/engine-only-test-policy.json reviewed source/spec/SDK/dependency evidence; scripts/ staging/export; portable/ complete package and exact native probes; tests/ C++ host fixtures; benchmarks/ controlled client, support_report.py, runtime_evidence.py, comparison, Flash-Next regression; research/ independent DMTP/Q8/NPU; .github/workflows/ Windows HIP, host policy, per-version packaging, Windows I/O fixtures.
