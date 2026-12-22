# Test61g HC probe

`Q4R_HC_TRACE=1` enables bounded stderr diagnostics. The NemoChonk `graph` line describes construction, not execution: `gemm=1` chooses matrix products, while `pre_op=0` or `post_op=0` describes arithmetic fallback when GEMM is off. Backend `path=pre_norm_3`, `pre_generic`, `post_3`, and `post_generic` records are made immediately before the named kernel launch. Dimensions, gated/comb and aggregate contiguity are recorded; no input values, addresses or names are printed. Limits are 64 graph records and 64 launch records *per path*, per process. Captured HIP/CUDA graph replay may execute without another host launch record, and a launch record does not prove successful completion. Disabled by default; enabling adds logging and atomic operations and should not be used for throughput measurements. The disabled path still has a cached flag/branch.

Controls for separate runs: default; `NEMO_HC_NORM=0` for generic pre; `NEMO_HC_POST3=0` for generic post; `NEMO_HC_UNFUSED=1` for arithmetic graph; `NEMO_STREAMS_GEMM=1` for the separate matrix-product graph. Fix model, weights, quantization, effective token batches, seeds and all other settings. Capture the effective shape and path each time; a graph line alone does not establish GPU execution. Disable graph capture if per-dispatch observation is required, using the backend's existing graph control. Synchronize and check errors and compare actual resulting tensors or logits before claiming parity. A disabled HC operation in the graph cannot produce an HC launch trace.

## Repeatable local test

From the workspace root:

```sh
python3 verification/test61/hc/run.py --source work/rulith/src/llama.cpp/ggml/src/ggml-cuda/dsv4-hc.cu
```

Python 3 and a C++17 compiler are required. The script extracts the actual generic pre/post and specialized post3 kernel bodies from the specified source, compiles them as scalar host functions with synthetic CUDA indexing, and compares them against independently evaluated FP64 formulas. It covers dimensions 1/7/31/3072, stream counts 1/3/4, token counts 1/2/16/65, padded strides, gated/ungated and present/identity combinations, plus specialized 3072-by-3 post at 16 and 65 tokens. Inputs are deterministic, contain signed values and non-diagonal mixing. The acceptance bound is `abs_error <= 2e-6 + 2e-6*abs(reference)`, plus a finite check. Maximum relative error can be large near zero; the bound includes an absolute term.

Observed local result: PASS, 12,244,752 element comparisons, maximum absolute error 1.19508894e-6, maximum relative error 0.0482713673. This is host emulation of selected kernel bodies against an FP64 oracle; it does not execute ggml CPU graphs, HIP, GPU math, graph capture, the fused pre-plus-RMS reduction, model outputs, or GPU dispatch. It does not establish GPU numerical tolerances or functional parity. Those remain NOT_RUN pending repeatable actual-device comparisons, including `pre_norm_3` versus generic pre plus RMS and `post_3` versus generic post with representative contiguous and broadcast shapes and boundary token counts. A GPU build or a launch trace alone is not a parity test.

## Separate fused pre-normalization check

The same invocation extracts the mix and scale loops from `hc_pre_norm_3`. A first pass collects 1,024 partial sums per row. The host calculates a two-stage tree with 32 lanes per group and reruns the mix for output using the shared sum. The scalar reciprocal square root, summation order and CUDA synchronization are stand-ins. They cannot validate GPU reduction, driver, fast math, memory ordering or dispatch.

An independent FP64 calculation uses the original inputs, zero rows, near-zero rows, signed coefficients, 3- and 9-element strides and 1, 32, 64, 65, 128, 256, 512, 1,024 and 2,048 tokens. Local PASS with 25,374,720 comparisons at the same tolerance. Maximum absolute error was 5.21696558e-7. The test only measures this host emulation.
