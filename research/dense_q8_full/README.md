# R1/R4 complete pinned dense Q8 kernel + activation reference

Separate follow-up to dense_q8. Extracts complete original mul_mat_vec_q and quantize_q8_1 bodies, original vecdot/DPP/warp helpers and MIT notices from pinned sources. Actual generic and existing unroll-Q8 reference selected by pinned K>=2048, M<=1024 gate within explicit narrow single-channel/sample Q8 no-IDs/no-fusion scope. Minimal adapters fix one wave/one row, Q8 traits, fastdiv divisor=1, HIP no-op PDL; unsupported fused ops trap, not production TU, full scheduler or code-object identity. Original quantizer used in all three arms; independently verifies full quantized Q8_1 bytes (codes, half scale and sum) against CPU for finite synthetic values and zero/padded blocks. Timing includes quantization plus matvec. Candidate arms explicit register reuse, one/four waves; full output byte parity vs original and sampled host dot parity, four mutation epochs and six rotated rounds. K256 M8192, K8192 M256, conditional K2048 M248320, K288 M129 odd-tail shape; widths 1–4, 0/3 row padding, three arms =96 cells. Actual GGUF types, upstream compile flags/dispatch and actual physical device proof remain open. No HC combine/norm, no precision or production changes, no operator steps.

## Actual small-K baseline follow-up — 2026-12-11

- R4 dense Q8 actual reference corrected for pinned default RDNA3.5 small-K width 1: original one-wave four-row kernel, source anchors for STRIX_MMVQ_SK=8 and four rows; 18 new timing cells K352/640/1024, full row groups only (no unsafe odd-tail extrapolation), original 96 retained. Output poison and finite timing checks. This is a standalone native research probe, not production dispatch. Host extraction/native CI pending; GPU NOT_RUN.

## CI checkpoint — 2026-12-11

- R4 [48861770573](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48861770573) at c764c8f small-K corrected dense reference: arithmetic/extraction job 150254295408 PASS; Windows compile job 150254295639 in progress at inspection. No result or physical execution asserted.
