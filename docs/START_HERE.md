# Active handover — Test16 frozen engine, offline tools expanded

Read [STATUS](STATUS.md), [Echtsystem test](ECHTSYSTEM_TEST.md), [benchmark protocol](BENCHMARK_PROTOCOL.md). Latest complete [Test16 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499), native/portable CI PASS, expires 2026-12-16 21:38:16 UTC. [Test15 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470). Offline benchmark CI 135 tests PASS at 0bdf98ea; new cache trajectory, runtime integrity checks, routed Q8 payload model. No new native engine build or operator installation. Actual GPU parity, performance and stability NOT_RUN. Next physical evidence, not blind additional native changes.

---

# Test16 complete diagnostic candidate

**Test16 native and complete portable CI PASS (2026-12-09), physical GPU/Unsloth NOT_RUN.** Native [48403709478](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48403709478), exact source d221daaaef1b059f027254f03c26a7182f1d3cfb, engine artifact 16335518310 SHA256 `8ec4c4cf0aaa597038b9ea4e5583fa478759f584b941a5b69b3f8ee177f2272e`, exact pin b396f417bfd34f26996d9944d109a79cdce15d14. [Portable qualification 48410036181](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181) both jobs PASS, including mandatory actual native header/profile probes, runtime/PE/PathFix/ZIP gates. [Complete ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16335954499) outer 149577992 bytes SHA256 `020ebc4d04dd59ff27845d73f337d234d62e9c26f6594827712f65b5e7414543`, expires 2026-12-16 21:38:16 UTC. Inner ZIP 149577798 bytes SHA256 `5d92aab1d5ab7bae2b30a418ae624e267338289a66140c17b8947337e2514979`. [Audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410036181/artifacts/16338376286) 19527 bytes SHA256 `89369968ed55c529791d2ebaa8ad1eaaca767e24e6a2411af121b244cc13b774`, expires 2027-03-09 21:31:09 UTC. Verified CI logs and API metadata; no independent binary download or physical GPU execution. [Test15 rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470).

Use the newest complete package, not raw engine or research archives. Extract the entire ZIP including hip/ and sibling .kpack/, select hip in existing Unsloth Studio; preserve original engine independently. No operator script/SDK/install. Same model/head/KV/settings and existing procedure below; no actual requantization, experimental Top-K default off. Corrected offline benchmark client 122 tests PASS. Multi-domain W4A4 study 17 tests PASS; all 12 strict synthetic selections choose all8. No actual model conversion. No intermediate operator test requested. Prior versions in the following historical instructions are superseded by Test16 for the newest-candidate run.

---

# Active handover — Test16 native PASS

Read [STATUS](STATUS.md). Test16 native 48403709478 PASS, exact pin b396f417bfd34f26996d9944d109a79cdce15d14, portable 48410036181 pending. Latest complete [Test15 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470). Corrected first-token decode rate and new bounded Windows log ingestion; 120 client tests PASS before rate correction, follow-up CI pending. Multi-domain W4A4 synthetic study pending. No new native change after pin, no model conversion, no physical GPU validation. Keep Test15 fallback, no intermediate operator test.

---

Historical handover:

# Active handover — Test16 follow-up

Latest complete [Test15 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470), native and portable CI PASS, expires 2026-12-16 21:14:42 UTC; [Test14 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553). Read [STATUS](STATUS.md) first for exact identities and outstanding run IDs. Test16 native compile pending; 116 client tests and host fixtures PASS. Diagonal rescale study PASS (9 tests), helps outlier synthetic but worsens normal synthetic. Selective precision research PASS (13 tests), dynamic pack+WMMA native compile PASS, fixture job PASS: 14 tests and 8 synthetic files (2 raw sidecars and 6 packed fixtures). Distribution shift materially worsens W4A4 error; no production adoption. No physical GPU run, no model conversion, no interim operator test, no research payload in portable. Top-K candidate default OFF.

---

Historical handover follows.

# Active handover — Test16

**Latest complete portable remains [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, native/portable CI PASS; expiry 2026-12-16 20:24:05 UTC. [Exact Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md); [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). Actual GPU, Unsloth stability and 200K throughput NOT_RUN. No intermediate operator test requested.

Read [STATUS](STATUS.md), [Top-K technical notes](TOPK_TIE_SCAN.md), [runtime diagnostics](RUNTIME_DIAGNOSTICS.md) and [INT4 research](INT4_QUANTIZATION_RESEARCH.md). Test15 native 48398084144 and Test16 native 48403709478 compiling at last inspection. Exact source replay passed; pin/qualify separately only on successful completed native artifacts. Test16 35 portable fixtures/platform and 116 benchmark tests PASS including latest classification follow-up; W4A4 rescale research pending. No new operator intermediate test. Experimental top-k default off until physical GPU measurements. No actual model conversion, no GPU performance claim.

---

Historical handover below.

# Active handover — Test15

**Latest complete portable: [Test14 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)**, both native and portable CI PASS, 35 actual native synthetic header probes, exact PathFix/runtime/PE/ZIP gates. Native run 48380175313, engine source 40864cdff352c15a3df479fbf05ed9bd9d60e668, exact pin 4f7f26b79db681edc561eecb083f235588019238. Outer ZIP 149512253 bytes SHA256 `dddfeaafcbdae11d77d6976ded609e858fbe320370ec1e6d54b0c4ab6ee25aef`, expires 2026-12-16 20:24:05 UTC. Inner ZIP 149512059 bytes SHA256 `4e6afe1888844e665919f412b9a2a3738c8ffff3e46ab974d267f33edddb7f2b`. [Full archived Test14 provenance](https://github.com/Griggelor/Qwen4-Rulith/blob/test14-integer-reuse/docs/STATUS.md). [Test13 fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735). No real GPU results or independent download.

Read [current STATUS](STATUS.md), [INT4 research](INT4_QUANTIZATION_RESEARCH.md), [runtime diagnostics](RUNTIME_DIAGNOSTICS.md) first. Native Test15 run 48398084144 pending at last check; 34 portable fixtures/platform, 110 benchmark tests and scaled-WMMA research compile PASS. Verify native result, pin exact engine artifact, then portable qualification. No operator intermediate test. Separate research from native production paths, no Q8 requantization, no user install/scripts. Prior handover below is historical.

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
