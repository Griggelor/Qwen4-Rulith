# Development status — 2026-12-08

Phase P0. Repository initialized. Distribution revision and engine release candidate pinned; upstream manifest, build instructions, bootstrap and Qwen4 graph inspected. Source replay and verification passed in Windows CI. HIP build passed in Windows CI. No GPU benchmark or engine modification yet.

| Gate | State |
|---|---|
| Source identity of release candidate | PASS (manifest inspection) |
| Exact identity of installed engine | BLOCKED (local evidence unavailable) |
| Source replay in Windows CI | PASS (runs 48023922764 and 48024309840; verification step succeeded) |
| SDK availability, Windows build | PASS (manual run 48024309840, SDK/build step success; full log exceeded connector size limit) |
| Runtime redistribution/dependency closure | BLOCKED pending audit |
| Unsloth compatibility | NOT_RUN |
| GPU performance, correctness, stability | NOT_RUN |

Windows source-replay CI and opt-in HIP build workflow created in commit 17467fa2a2557f56de570cd1175fffa6c755981a. Push run [48023922764](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48023922764) completed successfully, with HIP build skipped. User manually dispatched [48024309840](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48024309840); source replay and SDK/build steps succeeded. No binaries uploaded or published.

Next: obtain CI run evidence and inspect errors, then resolve the pinned SDK and runtime packaging. Capture installed engine version, hashes and help privately. Verify current Unsloth integration contract and runtime packaging before distributing any ZIP. Then instrument long-context dispatch before patching.

Planned milestone versions (not released): v0.1.0-baseline, v0.2.0-qsa, v0.3.0-mtp, v1.0.0 after acceptance.

Scope decision (2026-12-08, user): primary model for development, benchmarks and acceptance is Unsloth Qwen4-35B-A3B Q8_0 GGUF. EXL3 5.05 is not currently available according to user and is deferred; no EXL3 milestone or release gate. Keep existing Flash-Next EXL3 support intact. Q8 performance targets unchanged but unverified.

Decision: use a pinned external upstream checkout plus isolated project patches initially rather than duplicating the whole engine tree. Revisit if the patch workflow becomes impractical. Source provenance stays explicit. Repository is public; no raw user handover/logs committed.

P1 preparation: direct benchmark client, measurement-contract tests and Windows client-test CI added. No end-to-end benchmark run yet. Backend packaging dependencies inspected (docs/PACKAGING.md); actual DLL/asset closure and redistribution still open. Manual HIP run 48024309840 completed successfully. Benchmark client run 48027248276: 7 tests passed (job log confirmed). These are client tests, not GPU tests.

P0 packaging audit workflow: rebuild pinned recipe, stage backend-only files and local ZIP, upload metadata only. No runtime redistribution until component/license audit. Tests and staging not yet executed at time of implementation. Full previous build log was too large to retrieve; use bounded log tails in the new workflow. No binary artifact was retained from the first build.
