# Test32 · Studio Auto-MTP and prompt lookup

**Experimental Windows x64 HIP · AMD gfx1151.** [Qwen4-Rulith_Portable_gfx1151_Test32-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50328877831/artifacts/17241880654) · [Test31 observations](TEST31_RESULTS.md) · [Test30 fallback](TEST30_STUDIO.md)

## Two checks on each model

Extract the GitHub download and the inner portable ZIP into a fresh directory. Leave `hip`, `ds41` and `.kpack` together. Select **hip** in Unsloth Studio. The router still says 27.2 and the profile still says auto-mtp. Confirm `Q4R_GATE32` in a sampled request. Keep the existing installation available.

Use one slot and MTP alone. Minimum 0 or 1, maximum **3 for Flash-Next EXL3** with its existing head or **2 for Qwen4 Q8_0** with the embedded head. Retain the normal random seed and existing sampling settings. Leave separate n-gram chains and DFlash off. No launcher flags are required.

1. **Ordinary chat.** Start with Flash-Next. Ask for at least 256 newly written tokens in a long chat. Check output, termination and a follow-up turn. Few or no lookup matches are plausible.
2. **File edit.** Supply a non-sensitive code file of at least 500 tokens and ask for one small change with the whole file returned. Check unchanged sections, the edit and the next turn. Repeat both workloads on Qwen4. Preserve ordinary server logs privately.

For a controlled comparison alternate Test31 HIP and Test32 in A–B–B–A order with the same model, prompt, context occupation, cache conditions and output budget. Separate prose from edits. Check resumed image conversations and cancellation independently. Avoid evaluating the policy from peak speeds or a single short reply. Test32 has no Nano support. DeepSeek is frozen.

## Reading the log

| Marker | Interpretation |
| --- | --- |
| `Q4R_AUTO28` and `Q4R_AUTO28_REQUEST` | Server and sampler admission. A fixed sampled seed disables timed adaptation. |
| `Q4R_GATE32` | Expect `rate=1 lookup=1 shadow=0` on eligible sampled requests. `fit=0` can be correct. `sampler_fit=0` on this native path is consistent with grammar protection. Check seed, mode, proposal, explicit scale and ADAPT30 fields for overrides. |
| `Q4R_RATE30 reached` and `Q4R_AUTO28_CHOICE` | Evidence of MTP learning and a depth decision after timed probes. These scores are estimates. |
| `Q4R_LOOKUP32` | First and periodic selected copy rounds. Class 0 means 6–11 matched tokens, class 1 means at least 12. Width is bounded by the actual user and request limits. |
| `Q4R_RESULT32` | Request counters for searches, text matches, offers, verified copy rounds, proposed and accepted tokens, restores, class/width totals and reached/hit per position. `search_us` includes indexing. `through_accept_us` spans step start through acceptance on verified copy rounds and overlaps search. |
| `Q4R_REQUEST` | All sources together. Use total generation milliseconds and generated tokens minus one per request to compare decode. Restore/replay or early termination can complicate attribution. |

Admission alone does not demonstrate a speedup. Look for actual `verified` and `accepted` counts on copy-heavy workloads. Timing windows are not per-kernel measurements. Standalone restore latency remains unmeasured.

## Controls and verification

Optional process-start developer controls are `Q4R_TEST32=0` to restore the previous policy, `Q4R_LOOKUP32=0` for rate learning alone with eligible fitting, and `Q4R_SHADOW32=1` to observe candidate matches without using them. Shadow offers have no measured verification cost. `Q4R_ADAPT30=0` also disables lookup. The existing model, grammar, sampler and fixed-seed protections remain in force.

- [Implementation and safety checks](TEST32_PLAN.md) · [Counters](../verification/test32/summarize.py) · [Synthetic state test](../verification/test32/state.py)
- [Windows build and package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50328877831) PASS at [3875d5e9](https://github.com/Griggelor/Qwen4-Rulith/commit/3875d5e911c091e14c46c3c5ba2204eb6ab1e577). All 583 payload hashes rechecked. Only the common and server implementation DLLs changed at runtime. The launcher, GPU binaries, ds41 and .kpack match the verified Test31 input. 50 launcher cases, 4,269 HIP-folder local imports and inherited synthetic CPU checks passed. Dynamic loading coverage is partial.
- Outer ZIP 259777444 bytes, `sha256:e7620d8cb4378c72484a862c9f2875fd7518ad107ca3c6a238311d6ca35d640f`. Listed through 17 January 2027. Inner ZIP 259777236 bytes, `sha256:b2e3d471ba813f58f51d635678ccb9467c5835ee9ecdb7d4bd7eb16b73167d68`.
- [Subsequent device observations](TEST32_RESULTS.md) cover Q8, Flash-Next and Q4. Controlled performance, full-model parity and 200K acceptance remain open. Roll back to the existing engine on any output, cache or stability regression.
