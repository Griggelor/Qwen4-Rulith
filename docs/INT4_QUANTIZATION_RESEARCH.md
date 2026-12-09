# Native INT4 quantization research — 2026-12-09

## Scope and evidence

Independent research, not a shipping engine path. Existing Qwen4-35B-A3B Q8_0 model/precision and 262144 context are invariant. Existing low-bit GGUF formats need not imply native W4A4 multiplication. IQ4_NL nonlinear table and Q4_K scales/mins require their real semantics; no silent conversion to signed INT4. Test15 optimizes native low-bit fragments without changing their format or Q8_1 activation quantization. Keep EXL3 fallback unchanged. W4A4 is a separately qualified future model option, not mandatory for the Q8 objective.

RDNA3/3.5 native INT4 and INT8 WMMA are distinct operations. For exact signed-byte decomposition into nibbles, W4A8 requires two IU4 operations and W8A8 four, versus one IU8; nominal cycles alone do not prove speed. Genuine W4A4 reduces operand precision and needs calibration and real model quality evaluation. [External gfx1151 Vulkan experiment, exact revision](https://github.com/Nathanw1014/strix-halo-llamacpp/blob/06e66d856ca925679f490aea53876ee9924f4ba8/EXPLORING.md): reported 108.6 INT4 TOPS versus 53.6 FP16 synthetic, 362.05 to 440.30 t/s (~21.6%) pp2048/ub256 on Qwen3.8-27B, plain W4A4 KLD 0.073. This is external, driver/workload-specific prefill evidence, not our HIP or 200K decode measurement. Source also reports quality tradeoffs with wider coverage. No direct transplant of Vulkan-specific code.

## Implemented calibration prototype

`research/w4a4/calibrate.py`: group sizes 16/32/64/128, symmetric signed 4/8-bit with FP16 scales; per-row calibration-weighted scale/clipping selection, per-group activation clipping, greedy group sensitivity ranking and protected W8A8 groups. Calibration and independent held-out activations strictly separate. Test report synthetic only, optional private NPZ inputs not uploaded. No source weights/activations available, no model quantized or converted. No model quality inference. [Run 48399648300](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48399648300) PASS six tests, report artifact 16330913886.

Held-out relative MSE = sum squared output error / sum squared reference output. Example synthetic outlier fixture G32:

| Mode | Effective weight bits (payload+scales) | Relative MSE (%) |
|---|---:|---:|
| W8A8 | 8.5 | 0.002579 |
| W4A8 | 4.5 | 0.183740 |
| Plain W4A4 | 4.5 | 0.635664 |
| Calibrated W4A4 | 4.5 | 0.619141 |
| 12.5% groups protected W8A8 | 5.0 | 0.509991 |
| 25% protected | 5.5 | 0.433747 |
| 50% protected | 6.5 | 0.302463 |

25% protection nominally reduces weight payload+scales 35.29% vs the W8A8 prototype, excludes map/alignment and runtime activation cost. Not actual GGUF size or quality percentage. Calibration is heuristic: G128 outlier calibrated 1.859656% versus plain 1.854101% slightly worse. G32 normal calibrated 1.723432% vs plain 1.786235%; W8A8 0.005731%. Do not choose universal group size or protected fraction on these synthetic cases.

## Native scaled WMMA experiment

`make_scaled_fixtures.py` generates 6 fixtures: M640/N32/K2560 and M2560/N32/K640 G32, all4, 25% protected, all8. Common source identity per shape; Q4RWMMA1 compact signed nibble/byte payload, per-row/group FP16 scale, signed map. `scaled_probe.cu` native IU4/IU8 builtins, wave-uniform group branch, K16, FP32 accumulation with contraction disabled; checks exact CPU quantized integer-dot/scaled reference before event timing, six balanced rounds x20. Prepacked microbenchmark excludes quantization/packing and full inference. Native compile and generation PASS [48399648178](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48399648178); research-only artifact 16331922734 and fixtures 16331333444, both expire Dec 16. Device parity/performance NOT_RUN. Do not copy binaries into portable engine or require user scripts.

## Future decision gates

1. Run separate physical GPU parity and timing only when hardware available. Compare all4/mixed/all8 actual bytes, throughput, group sizes, tile sizes and end-to-end packing costs, register/LDS occupancy. Reject failures, no native default from compile alone.
2. If beneficial, use exact original BF16/F16 weights (not repeated lossy Q8 requantization), representative calibration and genuinely disjoint held-out real layer activations; compare full model perplexity/KLD and coding/tool/vision/retrieval, MTP/DFlash compatibility and long-context quality. Preserve sensitive router, attention, embeddings, norm/output and other layers where required. No claim until measured.
3. Only after quality/runtime evidence, design independently selectable supported format, loader and exact native fallback; evaluate end-to-end prefill/TTFT/decode at 8K/200K, memory and multi-hour stability. Keep existing Q8 acceptance unchanged.

## Test16 follow-up: diagonal activation-aware rescaling

`research/w4a4/rescale_study.py` adds per-input-channel positive FP16 scale s (range [1/16,16]) with W'=W*s and A'=A/s, selected independently per aligned group from no scaling and five alpha exponents using calibration-only loss. Same weight fit and clip grid as base calibrated W4A4. Evaluate independent synthetic holdout, prequant floating-point transform error, metadata bytes, worst-case extra activation divides. Group-local calibration objective cannot establish improvement of full layer or held-out output. No automatic folding across graph consumers/nonlinearities, no actual model weights, no inference integration. [Research CI](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48404768701) pending, synthetic-only. Existing scaled-WMMA research compiled, physical GPU still NOT_RUN. Do not convert Qwen4 Q8 or require user scripts.


## Test16 follow-up — evidence and next experiments

Diagonal rescale [CI 48404768701](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48404768701) PASS 9 tests, artifact 16336311154. Held-out relative MSE (percent, not model quality):
| Group | normal calibrated | normal rescaled | outlier calibrated | outlier rescaled |
|---|---:|---:|---:|---:|
|16|1.361692|1.386821|0.246656|0.146663|
|32|1.723432|1.743628|0.619141|0.539963|
|64|2.021816|2.092878|1.147184|1.065204|
|128|2.185978|2.264805|1.859656|1.642381|

No universal rescale default. New `selective_precision.py` splits calibration rows into fit and selection (interleaved, caller must ensure corpus independence). Frozen per-group fit; choose nontrivial rescaling only if selection group loss improves by strictly >5%. Compare group-local W8A8 protection rank to greedy full-residual cross terms (FP64 selection surrogate). Final evaluate in original group FP32 order, holdout and shifted holdout cannot affect decisions. Same-fit baseline, not previous full-calibration baseline. Explicit scale metadata/runtime division costs; bounded workspace. [Selective CI 48406750764](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406750764) PASS 13 tests, artifact 16336134225.

New `make_activation_fixtures.py` and `activation_probe.cu` are independent synthetic research. Q4RACT01 sidecar binds raw finite FP32 activation, per-group clip and positive FP16 channel scales to same source/geometry as all4/mixed25/all8 compact Q4RWMMA1 fixtures. Includes all-zero row and tiny group. Two projection geometries M640/N32/K2560 G32 and M2560/N32/K640 G16. One wave per activation row/group, register extrema and signed min/max reduction, stored-scale rounding before nearest-even quantization, shuffle packing into disjoint words, no LDS or atomics. Uses native packed WMMA implementation unchanged. Require exact activation bytes/scales and CPU/device output parity before timing; test after timing too. Nine rotated timing arms (three precisions × pack-only/WMMA-only/pack+WMMA), 9 position-balanced rounds ×20 launches. Inputs resident, excludes host transfers, model IO and full inference. Native compile is not device execution; [CI 48407269085](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48407269085) Windows native compile PASS, executable artifact 16336740359, fixture job PASS: 14 tests and 8 synthetic files (2 raw sidecars and 6 packed fixtures). Research never goes in operator backend. No real model quantization, no measured hardware performance.


### Selective study outcome — independent synthetic holdout and shift

G16 fit-only calibration split, held-out relative output MSE (%):

| Distribution | W8A8 | Base W4A4 | Ungated rescale | Gated rescale | Gated +25% protected local | Gated +25% protected full residual |
|---|---:|---:|---:|---:|---:|---:|
| Normal |0.004445|1.379829|1.376990|1.382588|0.995713|1.003396|
| Outlier |0.001229|0.246925|0.151972|0.151972|0.104616|0.103529|
| Shifted outlier |0.012206|2.316661|5.033900|5.033900|3.454877|2.999351|

G32 normal: base 1.749174%, ungated 1.823313%, gated 1.747014%. G32 outlier: base 0.617297%, gated 0.531430%. G32 shifted: base 3.931772%, gated 7.016935%. At G16 on normal only one of 16 groups passes scale gate; on outlier all 16 do. Exact identical decisions for outlier and shifted held-out. Full residual ranking is not uniformly better than group-local ranking. No chosen universal policy. These data are synthetic matrix output error, not model accuracy or GPU throughput. Distribution shift is a decisive qualification risk: before any real model integration require representative and disjoint multi-domain calibration/validation (coding, long context, tool and vision where relevant), held-out distribution shifts and task-quality comparison, actual device pack/WMMA cost. Do not select or refit based on final held-out. Qwen4 Q8 and Flash-Next existing GGUF paths unchanged. Executable compilation alone is not device parity.


Dynamic activation CI 48407269085 both jobs PASS: 14 host unit tests, 8 generated synthetic files, native gfx1151 Windows compile. Fixture artifact 16333844443 SHA256 `8abb1af78653cfff709e2fc81aadbbae18931b6a99f9726cafda29919b8398a3`; executable artifact 16336740359 SHA256 `5e7904f4b0c34f06bf250cc0ea62cbe4b77d841666087aec3677342345bf7d26`. Device byte/scale parity and performance NOT_RUN. No actual model or operator delivery.


### Multi-domain robustness experiment

New `domain_robust.py` compares same-weight single-outlier-domain calibration with joint normal/outlier-A/outlier-B calibration, using independently generated fit/selection/held-out rows and a fourth unseen activation distribution excluded from decisions, three seeds. More calibration rows for multi-domain, not equal-data efficiency comparison. For each group, nontrivial rescaling requires >5% worst-selection-domain relative loss improvement and no individual selection domain >2% relative regression. Choose INT8 protection order greedily by minimax normalized full-output residual across selection domains. Evaluate the original FP32 K-group order to choose smallest passing budget (0/12.5/25/50/100% protected) against a fixed synthetic illustration limit of 0.1% relative MSE. All8 fallback and explicit failed status if none pass; no model-quality threshold implied. No held-out tuning. [CI 48410382701](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410382701) pending. No real model or native integration.


### Multi-domain outcome — completed

[Run 48410382701](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48410382701) PASS 17 tests; result artifact 16338596112, SHA256 `f0f48c8dea181d353b0428af11713a974c2a234474fac17bcb2bac82e5eb175b`. All 12 multi-domain cells (3 seeds ×4 group sizes) selected 100% INT8 groups under the fixed demonstration selection limit of 0.1% relative output MSE. All8 passes selection; no evidence that the tested low-bit budgets qualify. Single-outlier G16 selection passes at 0%, 25%, 12.5% protected groups across seeds, yet unseen-domain holdout relative MSE is 7.03138%, 3.977847%, 11.452158%, respectively. This illustrates single-domain overfitting. For seed 1608 G16, multi-domain all4 held-out unseen error falls from 7.03138% to 2.697272%; at 25% protected, 5.798228% to 1.598828%; at 50%, 4.421445% to 1.0495%. These are matched synthetic budget comparisons with different calibration sample counts, not actual model quality or throughput. Strict selection may prefer all8, sacrificing memory reduction and IU4 use. Do not relax the fixed limit post hoc to manufacture a pass or convert actual models. Further low-bit research requires representative real activation samples, explicit acceptable model-quality tradeoff and actual pack+WMMA device timing. Q8 and existing Flash-Next paths unchanged.
