# Development status — 2026-12-08

Phase P0. Repository initialized. Distribution revision and engine release candidate pinned; upstream manifest, build instructions, bootstrap and Qwen4 graph inspected. No project build, GPU benchmark or engine modification yet.

| Gate | State |
|---|---|
| Source identity of release candidate | PASS (manifest inspection) |
| Exact identity of installed engine | BLOCKED (local evidence unavailable) |
| Source replay in our environment | NOT_RUN |
| SDK availability, Windows build | NOT_RUN |
| Runtime redistribution/dependency closure | BLOCKED pending audit |
| Unsloth compatibility | NOT_RUN |
| GPU performance, correctness, stability | NOT_RUN |

Windows source-replay CI and opt-in HIP build workflow created in commit 17467fa2a2557f56de570cd1175fffa6c755981a. No push-triggered run was returned by the Actions API at initial inspection. Workflow is untested; manually dispatch with build_hip enabled to attempt the pinned SDK build. No binaries uploaded or published.

Next: obtain CI run evidence and inspect errors, then resolve the pinned SDK and runtime packaging. Capture installed engine version, hashes and help privately. Verify current Unsloth integration contract and runtime packaging before distributing any ZIP. Then instrument long-context dispatch before patching.

Planned milestone versions (not released): v0.1.0-baseline, v0.2.0-qsa, v0.3.0-mtp, v0.4.0-exl3, v1.0.0 after acceptance.

Decision: use a pinned external upstream checkout plus isolated project patches initially rather than duplicating the whole engine tree. Revisit if the patch workflow becomes impractical. Source provenance stays explicit. Repository is public; no raw user handover/logs committed.
