# Test26 · Studio Auto-MTP

[Qwen4-Rulith_Portable_gfx1151_Test26-auto-mtp.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49590331233/artifacts/16908976533) · Windows x64 HIP gfx1151 · experimental · GPU NOT_RUN. GitHub lists retention through 2027-01-14.

Extract the artifact and inner ZIP into a new directory. Keep `hip` and `.kpack` side by side. Select `hip` in Unsloth Studio. The launcher selects `auto-mtp` automatically. Keep [Test25](TEST25_STUDIO.md) for rollback.

## One device check

Start with Flash-Next EXL3 in one long chat with an image, ideally at least 32k tokens already in context. Keep the existing MTP maximum of 3, allow minimum 0 or 1. Generate a long text response with the default seed and keep the normal server log. Leave DFlash off. Qwen4 Q8_0 can retain 2 as its configured maximum. Q4 GGUF uses the same package.

Q4R_AUTO26 shows eligibility. Q4R_ADAPT records chosen caps. Q4R_AUTO26_SAMPLE reports rolling estimates. These estimates are not controlled fixed-depth benchmarks. Look for Q4R_SCORE26_CHECK and RUN for Flash, and Q4R_MASK26_CHECK and RUN for both targets. A single CHECK or dispatch string during the initial comparison cannot establish later reuse. Q4R_POOL25 markers remain valid.

## Measured baseline

Test25 Qwen4 Q8_0 completed 12 requests and 3,887 tokens over 1,718 MTP2 rounds at 40.71 tokens/s and 55.57 ms per round. All 12 Pool25 tuples matched and ran. Flash-Next EXL3 4.05 bpw completed 11 requests and 3,191 tokens over 1,332 MTP3 rounds at 32.60 tokens/s and 73.48 ms per round. All 24 Pool25 tuples matched and ran. The Flash run took 1,332 sampler copies, zero restores and showed declined decode score matches at four and sixteen query rows. Acceptance was 46.25% over three proposal positions. The log cannot establish whether MTP2 wins.

## Changes

- One generating slot and an initialized pure MTP proposer can try depths 1 through the configured maximum of 2 or 3. Start with 2. Compare generated tokens per millisecond in generation-only steps. Ignore warm-up after a change, require eight samples for each probe, keep a 3% switching threshold, hold the winner for 32 steps and revisit stale alternatives. Respect remaining context, caller cap, minimum, slot tables, explicit opt-outs and fixed-seed sampled requests. Reset across tasks and context bands.
- Skip Flash sampler clones only with the existing PART or bounded RS rollback proof. Replay, unknown rollback capacity and explicit overrides retain their original handling. This is separate from the Qwen4 MTP2 presence proposal.
- After an image, Flash EXL3 and Q4 can use F16 identity gathers with Wave32 pair scoring. Compare the entire F32 score against the reference before reuse per family, layer and width. A mismatch keeps the normal chain. Retain the native clean-text cache.
- Both targets can prepare 2,051 selections padded to 2,304 in one HIP pass. Require the exact closed graph and compare both the I32 rows and every F16 mask bit before reuse. Exclude the 2,115-entry MTP route.

The separate experimental MTP/DFlash2 controller chooses one proposer per cycle. It requires a compatible external head, a second draft context and greedy text-only execution. This profile leaves it off and does not change multimodal cache or sampling semantics.

## Reading the previous MTP3 run

Flash-Next accepted positions 1, 2 and 3 in 903, 562 and 383 of 1,332 rounds. Under unchanged prefix acceptance, MTP2 would need a mean below 73.48 × (1,332 + 903 + 562) / (1,332 + 903 + 562 + 383) ≈ 64.63 ms to beat MTP3 on cycle throughput. The threshold is 66.87 ms for the last 390 rounds. These estimates omit request-boundary tokens and do not predict the actual latency at depth 2.

## Verification

- [Engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49589143415) PASS at `7ce1ab8043cb2a7324e8fd13ee5bfcc8668a8826`. Linux and Windows agreed on the 40-file source manifest `94ee3e92de3c08f70c5c137fd9a5c2411e989d01aca44fc23f257895f88ee8c2`. Five files changed from Test25. The inspected HIP object contains the new row and mask stores and four separate square instructions. This was an instruction spot check.
- CPU graph fixtures PASS for Qwen4, Flash-Next EXL3 and Q4. The graph closure check accounts for GGML cast self-edges. Host controller replay passed five synthetic winner cases. Flash scorer matched 40 fresh graphs and rejected 40 original and 40 extra-reader controls. [Benchmark tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49588673896) 325 PASS.
- [Windows launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49588012598), [portable parent](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49590230686) and [profile](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49590331233) PASS. Both native header probes passed 50 cases each. PathFix and startup checks passed. The archive contains 23 x64 PE files with 4,268 local imports checked. All 292 parent payload hashes were preserved and all 297 profile payloads verified.
- Outer archive 149799672 bytes, SHA-256 `6cf62b4af19066d4458da543d37279c094427eeb4541302e14f015223c5dc601`.
- Inner archive 149799460 bytes, SHA-256 `7838582082f233b284e968c49c0681c20804b66dea9b38d848c5345a3b166988`.

Test26 device dispatch, parity and end-to-end timing are NOT_RUN.
