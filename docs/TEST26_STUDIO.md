# Test26 · Studio Auto-MTP

Experimental Windows HIP gfx1151 build. The previous [Test25 package](TEST25_STUDIO.md) remains the rollback point.

## Measured baseline

Test25 Qwen4 Q8_0 completed 12 requests and 3,887 tokens over 1,718 MTP2 rounds at 40.71 tokens/s and 55.57 ms per round. All 12 Pool25 tuples matched and ran. Flash-Next EXL3 4.05 bpw completed 11 requests and 3,191 tokens over 1,332 MTP3 rounds at 32.60 tokens/s and 73.48 ms per round. All 24 Pool25 tuples matched and ran. The Flash run took 1,332 sampler copies, zero restores and showed declined decode score matches at four and sixteen query rows. Acceptance was 46.25% over three proposal positions. The log cannot establish whether MTP2 wins.

## Changes

- One generating slot and an initialized pure MTP proposer can try depths 1 through the configured maximum of 2 or 3. Start with 2. Compare generated tokens per millisecond in generation-only steps. Ignore warm-up after a change, require eight samples for each probe, keep a 3% switching threshold, hold the winner for 32 steps and revisit stale alternatives. Respect remaining context, caller cap, minimum, slot tables, explicit opt-outs and fixed-seed sampled requests. Reset across tasks and context bands.
- Skip Flash sampler clones only with the existing PART or bounded RS rollback proof. Replay, unknown rollback capacity and explicit overrides retain their original handling. This is separate from the Qwen4 MTP2 presence proposal.
- After an image, Flash EXL3 and Q4 can use F16 identity gathers with Wave32 pair scoring. Compare the entire F32 score against the reference before reuse per family, layer and width. A mismatch keeps the normal chain. Retain the native clean-text cache.
- Both targets can prepare 2,051 selections padded to 2,304 in one HIP pass. Require the exact closed graph and compare both the I32 rows and every F16 mask bit before reuse. Exclude the 2,115-entry MTP route.

The separate experimental MTP/DFlash2 controller chooses one proposer per cycle. It requires a compatible external head, a second draft context and greedy text-only execution. This profile leaves it off and does not change multimodal cache or sampling semantics.

Test26 physical GPU checks and latency are NOT_RUN.

Test26 [engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49587867155) at `a9fe4d420b49152206a5773a5aa7a82bed34c886`. Host profile selects Fresh-Score, MTP presence, Pool25 and Auto26. Launcher policy PASS for one profile and 31 flags.

[Launcher fixtures](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49588012598) PASS. Local replay of the actual controller selected each synthetic winner at maximum 2 and 3. Checked clone logic for replay, partial rollback, insufficient RS and opt-out. Host evidence tests 37 PASS including Test25 EXL3 and Qwen4 regression replay checked separately. No Test26 GPU results.

[First graph run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49587867155) refused the valid mask graph before HIP compilation. GGML counts a cast's self-edge while its general fusion check counts later consumers only. Check both internal casts explicitly for exactly two uses and no exposed output. Added external reader and mutated padding regressions. [Benchmark tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49588673896) 325 PASS.

[Host graph retry](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49589143415) PASS on both target layouts at widths 1–4 with mutated padding and extra consumer rejected. Linux server build PASS. Exact 40-file source manifest `94ee3e92de3c08f70c5c137fd9a5c2411e989d01aca44fc23f257895f88ee8c2`. Local packaging suite 49 PASS. Require real successful native export metadata before assembly.

## Reading the previous MTP3 run

Flash-Next accepted positions 1, 2 and 3 in 903, 562 and 383 of 1,332 rounds. Under unchanged prefix acceptance, MTP2 would need a mean below 73.48 × (1,332 + 903 + 562) / (1,332 + 903 + 562 + 383) ≈ 64.63 ms to beat MTP3 on cycle throughput. The threshold is 66.87 ms for the last 390 rounds. These estimates omit request-boundary tokens and do not predict the actual latency at depth 2.
