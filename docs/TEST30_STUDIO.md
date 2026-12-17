# Test30 · Studio MTP throughput

[Qwen4-Rulith_Portable_gfx1151_Test30-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50147979861/artifacts/17161111855) · Windows x64 HIP gfx1151 · experimental · [Cost analysis and project comparison](TEST30_ANALYSIS.md) · [Test29 rollback](TEST29_STUDIO.md)

## Device check

Extract both ZIP layers into a fresh directory. Keep hip, .kpack and ds41 together. Select **hip** in Unsloth Studio for either model. The inherited router version 27.2 and auto-mtp launcher name are expected. Leave the existing engine untouched.

1. Prioritize Flash-Next EXL3 with the separate MTP head, minimum 0 or 1, maximum 3. Use a single slot, standard random seed and a long answer of at least 256 generated tokens. Leave DFlash and chained lookups off.
2. Optionally repeat on Qwen4-35B-A3B Q8_0 with its embedded MTP head and maximum 2. Use similar context and sampling settings to the previous run. No fixed-depth sweep is required.

The earlier settings were temperature 0.6, top-k 20, top-p 0.95, min-p 0, presence penalty 1.5 over 64 tokens, repeat penalty 1, frequency penalty 0. Flash Q4 uses the same architecture guards. No separate Q4 result is available. The normal server log suffices.

## What to check in the log

| Marker | Meaning |
| --- | --- |
| Q4R_AUTO28 and Q4R_AUTO28_REQUEST | Server and request admission. A fixed seed disables sampled adaptation. |
| Q4R_RATE30 enabled=1 | New policy eligible for this request. |
| Q4R_RATE30 reached | Counts capped at 32, conditional acceptance and mean ms by depth at first decision. |
| Q4R_AUTO28_CHOICE | Chosen cap after probing. With Test30 active, the tps fields are estimated scores. |
| Q4R_FIT30 | Candidate scale and estimated local overlap change, no measured speedup implied. |
| Q4R_DRAW30 | First non-default scale actually drawn per position in the process. Can be absent when 1.0 wins. |
| Q4R_REQUEST | Timed generation and total verification counters. Compare aggregate elapsed time per token. |

## Guardrails

One pure MTP proposer, native sampling, one slot and the Test29 model and head guards are required. The fitter additionally requires the supported 64-token presence snapshot. It uses only verified proposals on reached positions and skips grammar, replay, forced reasoning rows, singletons and oversized supports. Explicit STRIX_SPEC_QSCALE, even 1, disables Test30 for the request. Set Q4R_ADAPT30=0 before process start to retain Test29 behavior. The original seed policy, sampler and all pre-existing feature switches remain available.

- The overlap estimate sums the minimum of the two token probabilities on the draft support. Evaluate multipliers 0.70, 0.85, 1.00, 1.15 and 1.30 on stored proposal logits after support truncation. After 16 eligible observations, require at least 1.5 percentage points estimated advantage over baseline and more than 0.5 points over the incumbent. Drop back to 1.00 below 0.5 points. Update weight bottoms out at 1/32. The estimator never draws randomness. Actual q goes to the existing acceptance and residual draw. The fit resets on each request.
- Depth scoring estimates the chance of surviving each position from every width that reached it. Estimated tokens equal one plus the sum of cumulative survival probabilities. At each depth, blend 75% of this estimate with 25% of directly observed emitted tokens and divide by that depth's measured milliseconds. Depth state resets by request, sampling mode and context band. Existing probes, switch warm-up and stall guards remain. Short responses may end during probing.
- Sampling a different proposal can change individual responses. The rejection law is designed to preserve target probabilities. [CPU tests](../research/test30_rate/test.cpp) sample synthetic distributions. They do not prove numerical parity of device execution.

## Validation

- Local CPU PASS. The single-row 240,000-draw case used a non-default scale on 180,000 draws. Output counts were 100,943 / 84,175 / 54,882 for a 42% / 35% / 23% target. The same test passed AddressSanitizer and UndefinedBehaviorSanitizer with leak detection disabled because the sandbox prevents LeakSanitizer from running.
- [Multi-step CPU check](../research/rate_analysis/joint.cpp) PASS. A synthetic four-state target, missing proposal support, changing logit gaps, 1–3 proposals and a bonus draw produced 654,629 tokens across 300,000 rounds. Maximum conditional-frequency error across 16 cells was 0.116 percentage points rounded upward. Suffixes after a rejection did not update the fit.
- [Estimator microbenchmark](../research/rate_analysis/cost.cpp) on an EPYC 9V45 with GCC 14.2 -O2 measured a median of 0.268 microseconds per synthetic 20-by-10 update over nine batches of 120,000. Hot CPU data only. This excludes all model work, transfers and synchronization.
- [Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50147979861) PASS at `65f3b951cd584323a22f4c4f2392dcac4d6df167`. The Test28 and Test29 controls and the Test30 tests ran before relinking. Archive qualification passed the launcher probes, hostile path test, 4,269 local HIP-folder import checks and inherited synthetic CPU HTTP checks. Dynamic loading has partial coverage.
- Download verification PASS. Rehashed all 580 payload files and checked the five changed source records against the staged tree. Compared with the downloaded Test29 payload, only hip/llama-common.dll, hip/llama-server-impl.dll, START_HIER.txt and provenance changed. The GPU binaries, ds41, launcher and .kpack files are identical.
- [GitHub ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50147979861/artifacts/17161111855) · 259700075 bytes · `sha256:6ea090fad366e049e594801118445e030753eaf339e3a3429a9bffd1ceac2fe0`. Listed retention through 2027-01-16.
- Inner portable ZIP · 259699867 bytes · SHA-256 `74cee726706917d5bb268bd4eb8df2afc112ed7eec92ebb09e00ad95db5a4685`.
- GPU throughput, model output parity and Studio on target hardware remain NOT_RUN. The CPU checks cannot establish any device gain.
