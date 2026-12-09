# Native INT4 format research — independent from the production GGUF engine

Aim: test a genuine hardware-native W4A4 option on gfx1151 without changing the existing Qwen4 Q8 model or Flash-Next GGUF/EXL3 behavior. Native INT4 is faster only if both operands fit; do not silently reduce existing activation precision.

The calibrator uses positive FP16 scales, signed linear INT4 groups (16/32/64/128, all K16-aligned), per-output-row weight scale search weighted by calibration activation energy, per-token/group dynamic activation scales with calibrated clipping, and groups protected in W8A8 based on calibration dot error. Compare W8A8, W4A8, plain W4A4, calibrated W4A4 and mixed W4A4/W8A8 at several byte budgets. Native GGUF Q4_0/Q4_K/IQ/EXL3 scale and code semantics are different; this is not a model converter. Row-level error surrogate and byte estimates are not model quality or GPU speed.

CI uses only bounded synthetic matrices and independent normal/outlier splits. Developer-only local `--private-npz` accepts exact weights/calibration/evaluation arrays, no pickle, bounded archive and tensor shapes. Keep real input/output reports private. No operator-side scripts, no data upload, no new dependencies in portable engine. For actual model calibration collect representative, disjoint activation samples from same full precision checkpoint, preserve model architecture/tokenizer and sensitive tensors. Evaluate perplexity/KLD and coding/long-context/vision quality before any runtime option. Quantization from Q8 instead of original BF16 is a separate, potentially compounded-error experiment. No silent replacement of Q8.

Next native research: aligned compact signed-nibble payload and separate FP16 scales, per-K-group uniform mixed precision map, actual scaled WMMA device parity and timing including pack/quantize and epilogue. Existing integer research proved compile only. Do not equate synthetic held-out error with real quality. See docs/HARDWARE_RESEARCH_2026-12-09.md and docs/STATUS.md.

## Native scaled fixture contract

`make_scaled_fixtures.py` generates only deterministic synthetic fixtures with exact common source SHA256, two real-shaped 640×2560 / 2560×640 projections, N32, group32, all4 / 25% protected W8A8 / all8. The compact format Q4RWMMA1 stores 7 little-endian uint32 shape/count fields, 32-byte source digest, signed int32 group map, compact aligned row/group W4/A4 nibble payloads and W8/A8 byte payloads, and separated FP16 scales. Exact pack/unpack and map tested. No model or private fixture generation in CI.

`scaled_probe.cu` compares exact CPU signed integer group dot + FP16 scale / FP32 epilogue to native IU4/IU8 WMMA on gfx1151, no floating FMA contraction. Mixed group branch is wave-uniform. Require bitwise device output before event timings. Six position-balanced rounds × 20 launches, median/range, actual packed layout bytes. Same synthetic source and geometry required across three arms. Offline packing and activation quantization excluded from timing; cannot infer model throughput. Windows native build workflow separate from engine; no GPU on CI. Do not copy research files into operator ZIP. Real device, end-to-end activation costs, actual model quality and speed still required.

## Test16 diagonal rescaling (independent research)

`rescale_study.py` compares the original calibrated W4A4 with a diagonal W'=W*s, A'=A/s transformation chosen per K-group from no scaling and five alpha exponents. Scales are positive bounded FP16; only the calibration split selects clipping and scaling. Held-out error, prequant floating-point reparameterization error, metadata cost and worst-case extra activation divides are recorded. No assumption that scales can be folded through nonlinearities or shared graph consumers. Synthetic results are not model quality. Separate CI, no native engine change or operator payload.


## Selective calibration and dynamic pack research

The rescale study completed: improves synthetic outlier cases but worsens all four normal cases. See docs/INT4_QUANTIZATION_RESEARCH.md. `selective_precision.py` uses separate fit and selection rows, frozen group fit and strict >5% selection gain before rescaling. Compare local vs full-output-residual greedy protection and holdout shift with identical decisions. `make_activation_fixtures.py` binds raw activation sidecars to exact same-source packed fixtures; `activation_probe.cu` reuses existing WMMA and adds native wave32 dynamic quantization/packing. Require exact packed bytes/scales and device output before event timings of pack, WMMA, and both; no actual GPU result yet. Separate CI, no operator install/scripts or model changes.
