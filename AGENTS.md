# Development contract

Maintain this repository as source of truth. Current active development is on the branch identified in main README and that branch's docs/STATUS.md. Main engine baseline and earlier version-specific build pins remain immutable; only documentation pointers on main may be refreshed. Read docs/START_HERE.md, docs/STATUS.md, docs/BASELINE.md and docs/BENCHMARK_PROTOCOL.md before changing the engine. Keep changes small, reproducible and tied to evidence.

- Target native Windows x64 HIP, gfx1151, existing Unsloth Studio custom-engine integration; no new GUI or agent harness.
- Deliver complete portable ZIP (hip/ plus sibling .kpack/); download, extract, select hip in Unsloth and load model. No user-side installation, assembly, scripts or copying files from another engine. Engine-only artifacts are internal build inputs, not user delivery.
- Protect existing Flash-Next paths and direct-read loader behavior. Never change the user's installed engine or models.
- Pin source and toolchain revisions. Preserve all upstream licenses and notices; do not copy code with unresolved licensing.
- Prioritize Mistral Nano and then Flash-Next. Keep Unsloth Qwen4-35B-A3B Q8_0 GGUF as the baseline and regression target. Keep shared features independent of file quantization with no separate Q4 tuning. Require actual dispatch and parity before promoting QSA/MTP and other experimental kernels. Flash-Next standard GGUF, mixed and existing EXL3 are regression targets; shared optimizations require actual shape/type guards. EXL3 is deferred, not a release gate; do not introduce a new quantization path without a separate scope decision. No silent sampling, context semantics or quantization changes.
- Separate source inspection, CI build, CPU tests, GPU tests, external reports and hypotheses. Record PASS/FAIL/NOT_RUN/BLOCKED separately; no hardware claims without hardware evidence.
- No private logs, prompts, credentials, local paths or weights in public Git.
- No release tags or binary publication until artifacts, dependency closure, licenses and verification status are documented.
- Update current status snapshot and chronological evidence in every substantive change; maintain a short current START_HERE, README and PORTABLE pointer. Do not duplicate stale resume instructions. Exact version-specific portable pins require successful native export and actual artifact metadata; never guess IDs/digests. Preserve explicit overrides; automatic profile is experimental until GPU qualification.
