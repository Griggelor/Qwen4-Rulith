# Test28 · Auto-MTP for Qwen4 and Flash-Next

[Qwen4-Rulith_Portable_gfx1151_Test28-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50113498565/artifacts/17144966221) · Windows x64 HIP gfx1151 · experimental · device timing pending. [Rollback to Test27.2](TEST27_STUDIO.md).

## One or two device checks

Extract both ZIP layers into a new directory. Keep `hip`, `ds41` and `.kpack` together. Select **hip** in Unsloth Studio for both models. Router revision 27.2 and the Test26 launcher profile name are expected. Look for **Q4R_AUTO28** in the server log.

1. Prioritize Flash-Next EXL3 with the current maximum of 3. Use a single slot with MTP only, minimum 0 or 1, default random seed and a normal long answer of at least 256 generated tokens. Keep the existing sampling settings. Leave DFlash and chained n-grams off.
2. Repeat once with Qwen4-35B-A3B Q8_0 and its existing maximum of 2. Prefer the same workload and context as before. No fixed-depth sweep is needed.

Flash-Next Q4 GGUF and EXL3 use the same architecture and shape guard. No new quantization code is involved. Keep the ordinary server log. The measurements of different depths come from different text segments within one reply and are indicative only.

| Marker | Meaning |
| --- | --- |
| `Q4R_AUTO28 schema=1 eligible=1` | Model and server configuration admitted. Check `reason`, `pure`, `probabilistic`, slots and bounds otherwise. |
| `Q4R_AUTO28_REQUEST schema=1 allowed=1` | This request passes the sampler and seed checks. A sampled request with a fixed seed stays on the prior policy. |
| `Q4R_ADAPT cap=… probe=1` | An actual depth trial is scheduled. A cap is an upper bound. |
| `Q4R_AUTO26_SAMPLE` | Valid generation measurements collected by the existing timing code. |
| `Q4R_AUTO28_CHOICE` | First measured selection or a subsequent change. The three rates are estimated output tokens per second. A zero for depth 3 with max 2 means unavailable. |

Short generations, restricted slot tables, replay and insufficient remaining context may prevent a choice even when the first two checks pass.

## Evidence and design

| Prior run | Requests | Rounds | Drafted | Accepted | Eval tokens / total eval time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen4 Q8_0 Test26 | 24 | 2,666 | 5,332 | 3,601 (67.54%) | 6,291 / 148.537 s = 42.35 t/s |
| Flash-Next EXL3 Test25 | 11 | 1,332 | 3,996 | 1,848 (46.25%) | 3,191 / 97.880 s = 32.60 t/s |

These rates include each response's first token as printed by the server. Qwen4 reported Auto26 ineligible, with exactly two proposals per round and native sampled proposal adjustment observed. Flash-Next used three before Auto26 existed. Its third candidate survived in about 28.8% of rounds. Assuming unchanged first and second position acceptance, MTP2 would need to average under about 64.6 ms per round to beat MTP3 at 73.5 ms. This is a crossover estimate. Changing draft length can change the observed prefix and acceptance.

[Studio's draft flag selection](https://github.com/unslothai/unsloth/blob/d18f8cd08a835863427b856baf8a6078bf03b0d4/studio/backend/core/inference/llama_cpp.py#L6106-L6128) can request probabilistic drafting. Test26 excluded that configuration globally. The old log omits the flag and override states, so the exact reason remains unconfirmed. Test28 permits that configuration for greedy requests and native sampled requests with proposal tracking and default seed. Existing explicit opt-outs and model, runtime, slot and remaining-context limits still apply. The sampler, draft probabilities, rejection logic and clone eligibility are unchanged.

[libosmos draft depth](https://github.com/mrsirg97-rgb/libosmos/blob/9cb9b6cb300fe7bb886adb6cdfd9e047ccf8fc26/include/osmos/run/draft.h#L22-L104) evaluates expected emitted tokens per cost. Our existing selector measures emitted tokens per millisecond on the device. We retain this empirical estimator without importing DSpark parameters. Test28 separates the chosen depth from the most recent probe, starts with 2 as the reference and requires more than a 3% measured advantage to switch. A depth change discards the first round. At least eight valid observations per depth are needed. Measurements reset on request, context band or sampling-mode changes. Prefill, replay selection and inconsistent row or token counts are excluded.

## Validation

[Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50113498565) at `1afe14ed940a531dfcdf0d52f1b3a0992b07430a`. Pinned Test27.2 input, Test26 source inventory replayed, and only server-context.cpp modified. The new server DLL is linked against the unchanged runtime. The controller replay, 50 launcher checks, PE dependency checks for both directories, hostile path test and synthetic DeepSeek CPU checks passed. The downloaded ZIP was independently verified against every recorded hash and the previous package. Only hip/llama-server-impl.dll and START_HIER.txt changed among previous payload files. The manifest and provenance records were refreshed. All HIP kernels and ds41 files are byte-identical to Test27.2.

- GitHub artifact 17144966221, 259691644 bytes, `sha256:0a39bb991e5ae1382253c7349559be970d7a9653441e375df7f122c5cd81533a`. Listed retention through 2027-01-16.
- Inner ZIP 259691436 bytes, SHA-256 `a7f57fffbe96b6c1420d39253eb2c6efbc95581b7b9b1b2c596c2f966fdecdf9`.
- GPU throughput, model output parity and Studio on target hardware remain NOT_RUN for Test28.

[Two independent upstream patch drafts](../contrib/rulith/README.md) passed [separate compilation and host checks](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50112212120) on Rulith a789d30. They are separate from the Test28 delta. No third-party PR was opened.
