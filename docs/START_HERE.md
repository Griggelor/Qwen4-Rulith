# Test14 completed checkpoint — 2026-12-09

**Test14 complete portable CI PASS (2026-12-09), physical GPU/Unsloth NOT_RUN.** Native [48380175313](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48380175313) at 40864cdff352c15a3df479fbf05ed9bd9d60e668; exact immutable pin 4f7f26b79db681edc561eecb083f235588019238, engine artifact 16325162995 SHA256 `0a4d1f6caf661375719d711d1279909e5e397a6abc17a2a5d949481f1888bcd8`. Portable [48396800340](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340) both jobs PASS, including 35 actual native synthetic header probes, exact PathFix, runtime/PE/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553) outer 149512253 bytes SHA256 `dddfeaafcbdae11d77d6976ded609e858fbe320370ec1e6d54b0c4ab6ee25aef`, expires 2026-12-16 20:24:05 UTC. Inner ZIP 149512059 bytes SHA256 `4e6afe1888844e665919f412b9a2a3738c8ffff3e46ab974d267f33edddb7f2b`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16331926153) 19346 bytes SHA256 `ce56b3e509290b52f6a90a63d65218cadf91e9939a87b94ab06d27ae5f1affe1`, expires 2027-03-09 20:21:55 UTC. Verified CI logs and API metadata; no independent download or physical GPU run. Test13 remains independent fallback.

Next active development: [Test15 low-bit reuse](https://github.com/Griggelor/Qwen4-Rulith/tree/test15-lowbit-reuse). The following earlier checkpoints are historical and superseded where they say build/packaging pending. No new user test requested.

---

# Current handover — Test14

Active development: `test14-integer-reuse`. Read [STATUS](STATUS.md) first, then [hardware research](HARDWARE_RESEARCH_2026-12-09.md). Test14 cumulative native 48380175313 must pass and be pinned before independent portable packaging. No new operator delivery yet; Test13 complete ZIP and Test12 fallback remain unchanged. No requantization, no operator installation/scripts, no intermediate test request.

---

# START HERE — current handover, 2026-12-09

**Active branch: test13-qsa-pair-decode. Test13 complete portable candidate PASS.** Read [STATUS.md](STATUS.md) current snapshot first. [Real-system test guide](ECHTSYSTEM_TEST.md). Preserve original main source baseline and older independent branch pins. No stable release.

## Goal and constraints

Native Windows x64 HIP / gfx1151 Strix Halo using existing Unsloth Studio custom llama.cpp backend. Qwen4-35B-A3B Q8_0 GGUF primary >=50 output t/s at ~200K occupied in 262144 window, ideally 60–80. Preserve on-direct lazy loader, model precision, context, sampling, quality. Flash-Next standard GGUF/mixed/EXL3 regression; Qwen4 EXL3 deferred. No separate GUI/manager/agent framework. Complete hip/ plus sibling .kpack/ portable ZIP, no user installation/scripts, no modification of existing model/backend. Keep independent rollback.

## Resume here

- [Test13 complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735), native [48359672488](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48359672488) PASS, source b3d51a66c208249f4c56b1c167be48d09a8837c1, exact pin 275279c087a0b2c0358ed2cd52d3b0cba1e920ae, portable [48369541306](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306) PASS with 31 real synthetic native header cases, exact PathFix/runtime/PE/startup/inventory and SHA256 checks. 149501750 bytes outer digest 4828e044f40871f8b88616e2d408647e57a7b4e102440d571821cd7eeb6c3857, expiry 2026-12-16 18:07:37 UTC.
- [Test12 full fallback ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973), corrected native 48356615465 and portable 48369503962 PASS, 28 real synthetic native header cases. Older Test10/11 native PASS but portable FAIL at compatible MTP admission, not distributed; their original failures and pins remain.
- Test12 native correction of explicit local NONE+MTP/DFlash now validated by actual header probe; conditional sampler clone, MoE descriptor tail init, normal numeric logs. Test13 adds 2 keys/Wave32 and width-specialized LDS at 8192..65536 actual block keys, 1..4 queries. Previous Wave32 fallback, native eligibility guards, explicit override. No proof of hardware parity or speed yet.
- Test13 host 30 portable fixtures per platform, 260 exact shape/map cases, 10,000 arithmetic host cases PASS. Benchmark/diagnostics 97 tests PASS [48370019514](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48370019514) including weighted context summaries and new private-log fault classifier. Offline reporting only; no native binary change after pin. Exact package/audit metadata and CI hashes in STATUS.
- User wants consolidated test, no intermediate tests, no user-side scripts. Test13 is ready for that test; use exact ECHTSYSTEM_TEST guide, same model/head/settings. Test02-PathFix operator-confirmed fallback; Test12 alternative not operator-tested. Actual long-image replay, 8K/200K throughput, long-run stability and GPU parity outstanding. Do not invent speed claims. Next optimize actual bottleneck evidence, no blind new versions.
- Automatic logs: configuration and dispatch distinct, numeric Q4R_REQUEST/PROGRESS/WINDOW, weighted context-end bands, fault signatures. Actual log from existing Studio, privately, one launch per file. See [RUNTIME_DIAGNOSTICS](RUNTIME_DIAGNOSTICS.md). Deep profiling separately, never combine timing with checks. Keep raw logs, paths, prompts, weights out of public Git.
- No silent model/sampling/drafter/cap/device changes. Experimental dual is one proposer per cycle not joint DMTP; NPU separate research. Keep old source locks and pins immutable. Any new source version gets its own branch and reviewed hash gate.

## Read next

[Development contract](../AGENTS.md), [source lock](../source-lock.json), [baseline](BASELINE.md), [portable](PORTABLE.md), [runtime diagnostics](RUNTIME_DIAGNOSTICS.md), [PathFix](FLASH_NEXT_ROCBLAS_REGRESSION.md), [benchmark protocol](BENCHMARK_PROTOCOL.md), [benchmark client](../benchmarks/README.md).

## Code map

instrumentation/ exact source patches; docs/engine-only-test-policy.json reviewed source/spec/SDK/dependency evidence; scripts/ staging/export; portable/ complete package and exact native probes; tests/ C++ host fixtures; benchmarks/ controlled client, support_report.py, runtime_evidence.py, log_triage.py, comparison, Flash-Next regression; research/ independent DMTP/Q8/NPU; .github/workflows/ Windows HIP, host policy, per-version packaging, Windows I/O fixtures.
