# Test21 · Qwen4 Q8_0 · Strix Halo

[Measured baseline](TEST20_STUDIO.md)

## Chronology

- 2026-12-13 · Test20 measured. Target width 3 dispatched and checked, at least 12544 score strips compared without a reported mismatch. Reference 33.36 tokens/s, fresh 32.94. Round latency lower, overall throughput gain unproven. Keep the reference. Investigate target key reuse and proposal alignment independently.

- 2026-12-13 · [Target cache](../research/test21_cache) and independent proposal compiled into one experimental source, default OFF. Host planner tests PASS including 400 randomized transactions. Preflight uses actual compact metadata and global writes, full rebuild on layout change or over eight dirty records. Explicit scheduler fence before commit, diagnostic full F16 read-back on all ten target indexer layers. CPU GGML, native build, model parity, quality and timing pending. No new MoE default.

- 2026-12-13 · [Test21 native attempt](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143045454) passed initial source stage. Six isolated launcher profiles. Fresh-score is the shared control for rank-cache, mtp-presence and combined. rank-cache-check requires graphs off, original score verification and all-layer cache comparison. Local policy PASS. Windows fixtures and physical validation pending.

- 2026-12-13 · [Test21 launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143138067) Linux and Windows process fixtures PASS. Log intake requires an incremental sample in addition to the initial fill, both proposal positions when requested, rejects mixed profiles and diagnostic markers in production. Local Test19–21 intake 15/15 PASS. Three Test20 logs replayed without Test21 contamination. Device evidence pending.

- 2026-12-13 · [Test21 CPU qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143045454/job/151172170690) PASS. 40 staged files, 400 randomized planner iterations, 600000 synthetic proposal draws, server compile, eight fresh and twelve incremental GGML bitwise comparisons. [303/303 client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143351768) PASS. Portable gate pinned to successful native export only. Local packaging subset 34 tests PASS. GPU NOT_RUN.

- 2026-12-13 · [Canonical portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143496338) fixtures PASS. [Six profile definitions](../research/test21_profiles/profile-parent-pin.json) pinned to launcher and exact parent workflow. Local profile derivation and negative tests 6/6 PASS. Each full archive requires Windows launch, PE and header checks. Hardware results pending.

- 2026-12-13 · All three Test20 processes reported mtp_only=0 on the requested type vector, despite logging draft-mtp as the sole initialized drafter. The original Test21 proposal would remain inactive. Supersede run 49143045454 and its unpublished dependents. Require the existing initialized implementation inventory helper, a single slot, sampled verification and depth two. Added bounded admission diagnostics. Local capture replay PASS. Repeat source, CPU and Windows gates. No changes to the cache calculation.

- 2026-12-13 · [Corrected native workflow](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143714400) supersedes 49143045454. Intake now distinguishes no admitted target history, a partial proposal sample, both adjusted positions, and invalid evidence. 16 local marker tests PASS. Hardware validation outstanding.

- 2026-12-13 · [Corrected source](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143714400/job/151174426303) exact 40-file stage, server-context build, host planner, synthetic verifier and 20 GGML comparisons PASS. [304 client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143824929) PASS. Original dependent package gates stopped on cancelled predecessor as intended. Pin the corrected source and exercise the staged branch with synthetic pooling, normalization, four-axis RoPE and structural HIP matching. CPU-only additional probe pending.

- 2026-12-13 · [Corrected canonical package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144104159) and [key probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144104155) started. Six local package fixtures PASS with corrected engine and launcher ancestry. Windows publication gates and device validation outstanding.

- 2026-12-13 · The first extended probe ran out of its fixed 512 MiB GGML host arena at the larger shape. Increase only that test allocation to 1536 MiB, because the CPU probe keeps several unfused and reference graphs simultaneously. The native engine, graphics memory allocation and package inputs are unchanged. Corrected portable and profile fixtures PASS.
