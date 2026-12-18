# Test32 · Adaptive MTP and prompt lookup

**18 December 2026 · Design only.** [Windows replay](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50311330463) passed at [8e352418](https://github.com/Griggelor/Qwen4-Rulith/commit/8e352418fbb0c3d5e8198786d26e3fd285196922). The [workflow](../.github/workflows/test32-lookup.yml) stages Test26, applies Test28–30 and runs host fixtures. Its only artifact is `staged-source-check`. The [initial delta from Test31](https://github.com/Griggelor/Qwen4-Rulith/compare/281bee27ef04e071be1bcc2088c05e836a2a2380...8e352418fbb0c3d5e8198786d26e3fd285196922) contains documentation and the workflow. No new selector, native export, Studio package or device result exists for Test32.

## Where the current controller stops

| Layer | Implemented behavior | Evidence in a normal log |
| --- | --- | --- |
| [Test28](../research/test28_auto/policy.inc) | Checks family, placement, one slot, pure MTP, bounds and sampler. Probes eligible depths and retains the incumbent on close scores. | `Q4R_AUTO28`, `Q4R_AUTO28_REQUEST`, `Q4R_ADAPT`, `Q4R_AUTO28_CHOICE` |
| [Test29](../research/test29_verify/stage.py) | Guards proposal and verifier shortcuts, with native comparison and fallback. | `Q4R_MTP29`, `Q4R_VERIFY29_CHECK`, `Q4R_VERIFY29_RUN` |
| [Test30](../research/test30_rate/stage.py) | Fits proposal scales on eligible prior rows. The [rate estimator](../research/test30_rate/rate.inc) combines conditional survival on reached positions with observed output and elapsed time per width. | `Q4R_RATE30`, `Q4R_FIT30`, `Q4R_DRAW30`, `Q4R_REQUEST` |

A cap is a maximum. Choice scores estimate throughput. Confirm actual proposals, accepted tokens, elapsed time and restores separately. Adding a chained n-gram proposer would violate the existing pure-MTP guard. Keep [Test30](TEST30_STUDIO.md) as the unchanged control. `Q4R_ADAPT30=0` falls back to Test29 behavior.

## What transfers from Nibbler

[Nibbler 0.4.2](https://github.com/HelgeMagnusKeck/Nibbler/blob/a215d4e7d9afe7c1ab7922f2ea65eb182af508cd/README.md) chooses between DFlash 2 and prompt lookup on RTX Spark with NVFP4. Its [engine notes](https://github.com/HelgeMagnusKeck/Nibbler/blob/a215d4e7d9afe7c1ab7922f2ea65eb182af508cd/src/engine/README.md) describe learning verification costs, grouping matches by length and extending a copy only after successful rounds. Its peak rewrite rate reflects copying. New code, edits and free-form chat need separate measurements.

**Proposed adaptation for Rulith** — compare the existing MTP path with one deterministic lookup candidate per round. Score each allowed source and depth by expected committed tokens divided by full round milliseconds. Include lookup search, draft, target verification, sampling and state repair. A longer proposal is useful only when its additional yield justifies its cost. Learn timings on gfx1151. Leave CUDA-specific kernels, widths and timing constants upstream.

## Implementation and acceptance order

1. **Audit state first.** Trace `common/speculative.cpp`, `common/sampling.cpp`, `tools/server/server-context.cpp` and `src/llama-context.cpp` in the replay. Establish how a lookup round will advance or restore the MTP head, target KV, recurrent state, sampler history and pending token. Cover partial rejection, budget limits, EOS, cancellation and cache resume.
2. **Observe before switching.** Index only committed tokens within the request. Match the current suffix against earlier text and propose its observed continuation. Mask invalid history and image boundaries. Begin with shadow decisions and bounded widths within verified capacity and explicit user limits. Track search cost separately. Shadow matches alone cannot establish real verification time.
3. **Choose before sampling.** Pick one source using prior evidence, before looking at a random proposal. Preserve the recorded MTP proposal law and native residual sampler. For deterministic lookup, compare against native target draws, commit the matching prefix and the first mismatch or bonus once. Keep learning separate by source, width, context band and lookup match class. Exclude unreached positions, replays and aborted rounds. Fall back to the existing policy on unsupported requests or uncertain state. Keep explicit overrides and fixed-seed protections.
4. **Prove correctness.** Test no match, false match, copy then divergence, full acceptance, repeated switching and rollback. Require greedy parity against token-by-token generation and sampled distribution checks including partial support. Exercise restore and follow-up turns. Confirm actual Windows build, dependency closure and portable hashes before Studio testing.
5. **Measure end to end.** Log aggregate counts by source, match class, selected cap, actual depth, reached and accepted positions, fallback reason, verify and restore costs, emitted tokens and elapsed time. Do not log token contents. Compare Test30 against Test32 in alternating A–B–B–A blocks within one session. Match [benchmark controls](BENCHMARK_PROTOCOL.md#benchmark-and-acceptance-protocol). Report edits, new code and ordinary long chats separately. Check Flash-Next text and image history. Only promote after repeatable gains with parity and no material regression.

Use the default random seed for sampled adaptation. A fixed sampled seed disables the existing adaptive path. Keep deterministic parity tests separate from active-policy measurements. [Test30 timing analysis](TEST30_ANALYSIS.md) identifies target verification as a separate profiling priority.
