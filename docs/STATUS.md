# Test34 · Nano HIP

18 December 2026 · [Start here](START_HERE.md) · [Test34](TEST34.md) · [Test33 evidence](https://github.com/Griggelor/Qwen4-Rulith/blob/423bfa644a71e11652aa4a755cb398dfd55cb162/docs/STATUS.md)

[Native Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50383941919) and initial synthetic CPU checks PASS. Extended paired tests pending. Keep [Test33](TEST33_STUDIO.md) available. Test34 is experimental. GPU, real weights, long context and Studio NOT_RUN.

## 18 December · Initial Nano changes

Add a cache-only graph for the single NextN layer, strip the prompt index and attention work by query, and gather selected cache rows with their original per-query mask. Add opt-in fused gather, skip unused draft hidden-row reads, preserve the replay guard on sampler clones, and measure complete rounds for explicit caps four and five. Add Nano graph submission counters and optional synchronized graph timing. Host graph syntax, strict patch application, strip sizing, cap, rollback arithmetic and controller tests PASS.

## 19 December · Windows export

The Windows run at `f10a90764e6a5aeb0d6447ac66a2074ed4d61df1` verified all 588 payloads and the launcher. Packaged CPU greedy continuations agreed for plain generation, MTP1 checkpoint and MTP1/3 rollback. [Paired checks](../verification/test34/verify.py) pin both ZIP hashes and exercise larger prompts, cache reuse, MTP4/5 and compact attention. The local staged [controller replay](../verification/test34/replay.cpp) passed all winners, task and context resets, contaminated rounds and seed guards.

[First paired CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408351470) FAIL. Plain and MTP5 F16 continuations matched. The Q8_0 compact + segmented plain run diverged. Hold the candidate and isolate the two paths before selecting a default.

[Isolated runs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408483761) reproduced the difference with compact Q8_0 both with and without strips. Strips alone matched at depths 0 and 5. Restrict both compact variants to F16 caches. Keep native attention over Q8_0 caches, without changing user-selected cache or weight types. Rebuild and recheck all comparisons including depth 3. Pin the paired workflow to the revised archive only.

[Revised Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012) PASS at `477d4f659cdf8a78ffda91920e585366d79d5a02`. All 588 payload hashes checked. The CPU workflow reopens the exact archive and verifies both ZIP digests.

[Revised archive verification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50409961287) FAIL at the test's global Q8_0 assertion. Q8_0 plain matched. The rejected depth-three sample was a draft graph. The draft has a separate default F16 cache (common_params_speculative_draft and common_params_from_speculative). Verify each context independently. Add explicit Q8_0 for both caches at depths 3 and 5, retaining the mixed default cases, full token comparisons and the same artifact hashes.
