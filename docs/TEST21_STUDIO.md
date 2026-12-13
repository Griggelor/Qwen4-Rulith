# Test21 · Qwen4 Q8_0 · Strix Halo

[Measured baseline](TEST20_STUDIO.md)

## Goal and scope

Reduce time per MTP2 verification by reusing unchanged post-image target keys and test proposal acceptance separately. The [Test20 logs](TEST20_STUDIO.md) show 63.04 ms/round for fresh-score, 65.77 ms for reference and no net throughput win. Reaching 50 tokens/s at 60% acceptance needs about 44 ms per round. That remains an objective. No Test21 hardware result yet.

## Studio packages for Windows x64 gfx1151

| Profile download | Use |
| --- | --- |
| [rank-cache-check](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16690276536) | First • check cache correctness, exclude timing |
| [fresh-score](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16690730232) | Control for both independent tests |
| [rank-cache](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16689573685) | Measure cache reuse |
| [mtp-presence](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16689932752) | Measure proposal adjustment |
| [combined](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16689199751) | Optional after both standalone tests |
| [reference](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16689154998) | Optional with all three experiments disabled |

GitHub Actions downloads may require sign-in. Extract each complete portable ZIP in its own directory, including the inner ZIP if the download is wrapped. Keep hip and .kpack together. Choose that profile's hip directory in Unsloth Studio, then reload the same model. Keep the known Test20 reference separately. No scripts, manual copying or environment changes.

## Smallest useful test

1. Run **rank-cache-check** on the saved image history, followed by ordinary text with MTP2. This is intentionally expensive. A few dozen output tokens generally suffice to look for transitions. Require Q4R_RANK_CACHE with full=1 followed by full=0, rebuilt=8, layers=10 and checked=1. It compares all F16 rows in all ten target indexer layers and also requests existing fused score checks. A successful fill alone says nothing about reuse. Stop on mismatch, abort, missing incremental checks or corrupt answers. Retain the log. Exclude diagnostic time.
2. Run **fresh-score** and **rank-cache** with normal graphs. This pair isolates the incremental cache. Require actual incremental markers with checked=0 for rank-cache. Check how often full rebuilds recur. Counts are separate for full and incremental, printed for the first three and then every 64. Last counts are lower bounds.
3. Compare **mtp-presence** to **fresh-score** with the same Studio sampling settings. Require Q4R_MTP_ADMISSION snapshot=1 and Q4R_MTP_PRESENCE adjusted=1 at both positions. The proposal changes can change seeded output. The target sampler and the rejection verifier remain unchanged. Review answer quality separately.
4. Only after the standalone checks, try **combined** to test interaction. **reference** is the control with all three experiments off. Keep the Test20 installation as fallback.

Start with the same 126K image chat, Unsloth Qwen4-35B-A3B Q8_0, embedded MTP2, single slot, Q8 target KV, F16 draft KV, temperature 0.6, top-k 20, top-p 0.95 and presence 1.5 over 64. Use one process per log. For a sustained comparison use a long plain answer without tools, same prompt, same context, at least 512 output tokens if feasible. Rewind between runs. Alternate order over three pairs, with matched seeds where available. Keep first requests separate when later prompts diverge.

Count final Q4R_REQUEST once per reply. Validate gen minus one equals verifies plus accepted. Use aggregate generation seconds for tokens/s, aggregate verifies for ms/round, accepted/drafted for acceptance. Keep prefill separate. The [log reader](../benchmarks/test21_evidence.py) distinguishes no sample, fill only, verified reuse, timing observations and mixed evidence. It does not award a speed or quality pass. Before promotion require real GPU/Studio runs with text controls, long occupied context up to 200K, edits, rollback, restore, cancel/restart, Flash-Next regression, greedy output comparison for the cache and blinded sampled quality.

## Implementation and limits

- [Ranked cache](../research/test21_cache) starts from Test20 fresh-score eligibility. Restrict to the ten-layer target indexer, one stream, one owner seq0, zero window offset, compact post-image or gap text, Q8_0, width three. Leave MTP's own cache and the existing no-ranked-reuse restriction for ordinary residue rows in place.
- Compute current membership, all four position axes, limits and tails using the original input path before choosing full or incremental graph. A committed ordinal row is reusable only with identical ordered members and RoPE positions and no current raw-key write to any member. Nonparticipating ubatches break continuity. A simple seq0 suffix trim can retain valid keys because all rows are checked again. Invalidate on moves, restore, copy, shift, clear, failed evaluation and unsupported operations. Mark the ordinary layout stale before reusing its storage.
- On first use, change in padded block count or more than eight dirty ordinals, rebuild all keys. Otherwise rebuild eight distinct rows, using distinct existing rows to fill spare work. At 31616 blocks this reduces key reconstruction to 8 rows per eligible layer. Scoring, selection, MoE, attention, the metadata scan and the draft still run. The explicit scheduler synchronization before commit, host staging, graph switches and read-back in diagnostics can cost time.
- [Proposal alignment](../research/mtp_presence) is included in Test21 only under explicit profiles, with the [corrected capture condition](../research/test21_cache/stage.py). Use the sole initialized MTP implementation instead of the requested type vector. Copy the last 64 accepted tokens. Apply the presence adjustment once per token in a private top-ten buffer, with the first proposed token included and oldest evicted for the second step. Draw and record the same adjusted q. No broader support or extra RNG draw. Only sampled MTP2 with matching penalty and shape settings qualifies.
- The Test20 logs already show Q4R_Q8_REUSE_NARROW for three tokens in both fused and unfused projections. Test19 Direct Scan showed no gain. No MoE kernel or weight-format change is bundled in this comparison. A future alternative needs actual expert overlap and time attribution.

## Build evidence

- [Native engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143714400) at `098709e70c74b081d6aedf14472c7b6f6f0f9843` passed Linux host checks including 400 randomized planner rounds and 600,000 synthetic proposal draws. Windows HIP compilation and model-free startup passed. The 40-file source manifest SHA-256 was `571438b755db7093db9af795e992082f8f9a431508bd582b7bb4c1ad34aed56c` on Linux and before and after the Windows build.
- [Extended CPU replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144222349) checked the same staged sources after normalizing the checkout identifier. F16 full and incremental comparisons and structural matcher tests passed at 8,192 and 31,616 blocks. Physical GPU execution remains open.
- [Portable parent](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144104159) and [profile packaging](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/job/151186454578) passed. Each derivative passed the launch check, 50 native header cases, PE checks and ZIP content verification before upload. The [build audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938/artifacts/16689723427) records the inner ZIP hashes. The table below covers the outer GitHub artifacts as published, scheduled to expire on 2027-01-12.

<details>
<summary>GitHub artifact SHA-256 values</summary>

| Profile | SHA-256 |
| --- | --- |
| rank-cache-check | `170e51d67dc63af0662addfb31c0e8fc9f292874e39882c6caffc75ca6a4d218` |
| fresh-score | `27661bdbeeb9cfe8a65ef5fcbfdd367901ad25d309823c38cb5e2068e3359f8c` |
| rank-cache | `e75e58fdb433048ea7e349b0b00d2925f647c9991f511911996cd1beb51635a1` |
| mtp-presence | `06c4ce0a88ad1e62b6cedada0aaee38a08fb0753cec8f27f570feb6ff5ddb329` |
| combined | `09cdd102a34b94ae2f5b202792c29082b6bf2516a60ef4568a9fc4688cae2228` |
| reference | `f0ccffa3b8796aa8e0b20f025c79e08818f33f6abddaafa5827568c5b3a3c27e` |

</details>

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

- 2026-12-13 · [Native build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49143714400), [CPU replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144222349), [portable base](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144104159) and [all six profiles](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49144140938) passed. Use rank-cache-check on the saved 126K image chat first. Require checked incremental reuse before benchmarking. No Test21 GPU or Studio results yet.
