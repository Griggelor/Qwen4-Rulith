# Test33 · Studio observations on the Radeon 8060S

19 December 2026 · [Current evidence](STATUS.md) · [Test34 procedure](TEST34_STUDIO.md)

Six supplied Test33 process logs. Windows HIP, one slot, 262,144 configured context, Q8_0 target KV. Model filenames and runtime markers identify the variants. Binary and weight hashes were not independently captured. Only aggregate results are retained. The Test34 Windows CPU suite is separate.

## Nano MXFP4_MOE · prefill failure

All three sessions reached model loaded with 42/42 layers offloaded and the Pixtral projector loaded. One MTP session ended idle without a prompt. Both sessions with a request failed during the first uncached 24,213-token prompt, before any completed generation. The first had an embedded MTP head with maximum 4. The second had speculation disabled. Both recorded rocBLAS `hipErrorInvalidConfiguration` (9), then `CUBLAS_STATUS_INTERNAL_ERROR` in the ROCm wrapper for `hipblasSgemm` and exit 3221226505. No Nano throughput or acceptance figure is available for Test33.

- The target ran with batch and physical batch 8,192. `Q4R_PREFILL33` recommended 4,096 but recorded actual 8,192. The 2,048 line belongs to the draft context. The Sgemm call site alone cannot identify the failing matrix or exclude an earlier asynchronous device error. Neither an allocation failure nor a specific kernel cause is established.
- The active projector is a separate issue. The Nano compatibility rule requires an embedded NextN head and no projector. Both MTP loads reported `matched=0 embedded=1`, `mmproj=1` and `reason=family`. Test33 also disabled direct rollback above three, so maximum 4 used checkpoints. The plain run reproduced the failure without any speculative step. There is no evidence that the projector alone caused the crash.
- Test34 retains the GGML libraries and changes the Nano graph. Verify it independently. With the projector unloaded, check a short plain prompt first. Repeat the cold long prompt with identical target settings. On failure reduce only physical batch to 2,048 if exposed separately, otherwise set both to 2,048. Record actual sizes, then test 4,096 and 8,192 separately if stable. Keep the successful batch fixed for MTP comparisons. If unresolved, identify the first failing operation with synchronized traces and matrix types, dimensions and strides before changing dispatch. Use stock for a working Nano fallback.

## Completed requests

| Model and mode | Occupied context | Requests | Timed tokens | Decode tok/s | Accepted / drafted | Cold prefill tok/s (tokens) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen4 Q8_0, effective depth 3 | 25–26K | 3 | 671 | 47.26 | 393 / 834 (47.1%) | 2,082.25 (25,416) |
| Flash-Next EXL3 4.05 bpw, Auto up to 3 | 27K | 2 | 377 | 42.78 | 211 / 403 (52.4%) | 1,364.18 (27,111) |
| Flash-Next EXL3 4.05 bpw, Auto up to 3 | 128–149K | 12 | 3,055 | 28.69 | 1,667 / 2,806 (59.4%) | 980.75 (128,241) |
| Flash-Next EXL3 4.05 bpw, Auto up to 2 | 128–133K | 7 | 1,952 | 31.83 | 1,035 / 1,710 (60.5%) | 869.30 (128,241) |

Qwen4 had maximum 4 configured. The adaptive controller declined it with `reason=bounds`. Runtime capacity was 3 and 834 proposals across 278 verifications confirm three per round. All 21 Flash-Next requests allowed adaptation. At maximum 3 the controller recorded 3, 10 and 8 choice events for depths 1, 2 and 3. At maximum 2 all five choice events selected 2. These counts exclude probes and do not measure time at depth. Lookup proposals yielded 223/313 and 56/86 accepted respectively. No request reported a restore.

At about 25–27K the observed Flash-Next decode was 9.5% below Qwen4, with only five requests across both models. In the overlapping 128–133K range the first three long requests at maximum 3 gave 29.30 tok/s versus 31.83 at maximum 2. A 128,241-token cold prompt took 130.76 s versus 147.52 s respectively. The runs differ in content and output lengths. Repeat matched prompts and control the cache, sampling and power state before preferring one cap.

## Sampled verification cost

| Run | Passes | Round ms | Target decode ms |
| --- | ---: | ---: | ---: |
| Qwen4 25–26K | 115 | 52.78 | 35.91 |
| Flash-Next up to 3, 27K | 113 | 53.80 | 42.70 |
| Flash-Next up to 3, 128–149K | 1,056 | 77.85 | 65.91 |
| Flash-Next up to 2, 128–133K | 647 | 65.83 | 56.31 |

Use server windows with at least ten passes, more than one and at most six rows per pass on average, and less than 10 ms aggregate gap. Assign windows to the current prompt band. Divide summed wall and decode times by retained passes. These are sampled wall-clock intervals. Flash-Next target decode accounts for most of the additional round time in the longer maximum-3 workload. Profile that interval on the device before attributing the difference to any specific kernel.

## Calculation

Group completed `Q4R_REQUEST` records by model, cap and ending context. Sum generated tokens minus one per reply, divide by summed generation seconds. The first token is produced during prefill. Count cold prefill only when cached tokens are zero. Divide total accepted by total drafted proposals. The [offline parser](../verification/test34/summarize.py) summarizes full processes. The combined 14-request Flash-Next maximum-3 result is 29.77 tok/s across both context ranges. No 200K qualification or controlled cross-version speedup follows from these logs.
