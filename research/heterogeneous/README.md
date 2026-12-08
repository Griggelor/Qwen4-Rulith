# Heterogeneous prefill research (not a runtime provider)

## Source findings

Pinned Gufo [Q8Gemm](https://github.com/gufo-org/gufo/blob/3f6616542ccede1a2c14a2a08168e899c9f03467/src/platform/npu/q8_gemm.hpp) preserves the integer weight codes, but quantizes each activation row to int16 and replaces each FP16 block scale with an integer fraction. Its documented relative difference is about 5e-5, not bitwise parity. [BfpGemm](https://github.com/gufo-org/gufo/blob/3f6616542ccede1a2c14a2a08168e899c9f03467/src/platform/npu/bfp_gemm.hpp) re-encodes weights/activations and accumulates BF16; documented difference about 1%. Both are valuable references, neither qualifies as an exact substitute for the current Q8_0 engine arithmetic. [NPU runtime notes](https://github.com/gufo-org/gufo/blob/3f6616542ccede1a2c14a2a08168e899c9f03467/docs/internal/npu.md) describe shim and DMA limits, host wait, context-switch cost and data-movement bottlenecks.

## Exact candidate

Split output columns, not K: each device owns complete output products, no cross-device floating-point reduction. Use baseline activation quantization and weight scales, native output ordering, explicit completion before consumption. Exact AIE arithmetic must match the specific GPU reference; preserving Q8 bytes alone is insufficient. A naive exact variant emitting an int32 dot for each 32-weight block before host scaling would produce M*N*K/32*4 bytes; for M=512,N=1024,K=2048 that is 128 MiB of partials vs 2 MiB of final F32 output. Avoid that transport. Develop an on-NPU scale and accumulation epilogue or prove a different equivalent formulation before integration.

## Measurement gate

`split_gate.py` consumes **externally measured**, local evidence. It does not launch a device, prove evidence provenance or select a production path. Identity hashes bind engine/model/tensor/activation/config/driver/design. One output-column range per device, exact full-output SHA equality on every paired trial, no faults, checked coherence, explicit GPU-visible result, all staging/wait included. Bounded additional memory (maximum 512 MiB) and at least 5% median speedup with no p90 regression are provisional research admission criteria. At least five paired trials; record pack, submit, GPU, NPU, sync and join timings but do not add overlapped intervals. A passing result means only HARDWARE_FOLLOWUP_ONLY. No XRT dependency, xclbin, device activation or approximation is added to the portable backend.

Run: `python research/heterogeneous/split_gate.py measured.json --out result.json`. Fixture tests use fabricated data only and provide no hardware evidence. The test module's fixture documents the schema; never substitute it for measurements.
