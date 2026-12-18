# Mistral 5 Nano Preview · integration plan

**Decision · 18 December 2026.** [NemoChonk-Nano-95B-A7B-Preview](https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview) is the next model for Strix Halo optimization. Qwen4 Q8_0 remains the acceptance baseline. DeepSeek development is frozen at [Test31](TEST31_STUDIO.md). No Nano runtime, automatic route, device result or qualified ZIP exists here yet.

## Why investigate Nano

Mistral lists 95.2B parameters with 6.7B active. The [ggml-org GGUF](https://huggingface.co/ggml-org/NemoChonk-Nano-95B-A7B-Preview-GGUF) lists approximately 59.9 GB for MXFP4 with original expert weights and an embedded MTP head. This is the first candidate to evaluate. The smaller IQ2_M variant changes expert precision. Keep it separate.

**Hypothesis** — more of the model may stay resident than in the [DeepSeek streaming workload](TEST31_STUDIO.md), reducing dependence on repeated storage reads. File size alone cannot establish memory fit or speed. Measure available shared memory, actual device placement, KV and scratch allocations, expert traffic and paging at the intended context. Establish Nano's own baseline before setting throughput goals.

## First device candidate

Use a native MXFP4 expert GGUF with its embedded MTP head. The device reported 110,505 MiB (107.9 GiB) to ROCm in the [Test31 session](TEST31_RESULTS.md). An approximately 59.9 GB file represents 55.8 GiB. The difference is only a gross budget, before other allocations. A hypothetical all-BF16 version of 95.2B parameters would require about 177.3 GiB for weights alone. A BF16 vision projector is a separate choice.

The pinned source contains [MXFP4 vector products](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmvq.cu#L51) and [matrix dispatch](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/mmq.cu#L73-L81). Verify the actual HIP route including expert selection, activation type and any fallback. Do not infer native FP4 hardware throughput from the weight format.

## Compatibility gap

| Source | Finding |
| --- | --- |
| [Pinned Rulith registry](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/llama-arch.cpp) | Has `mistral3` and `mistral4`. Lacks `nemochonk`. A router alias cannot supply this graph. |
| [llama.cpp #35028](https://github.com/ggml-org/llama.cpp/pull/35028) · [80ca635](https://github.com/ggml-org/llama.cpp/commit/80ca635e13fe0baadbb82861e5937b0400ce7ba2) | Adds the architecture, tensor mapping, graph, template and related support. |
| [llama.cpp #35052](https://github.com/ggml-org/llama.cpp/pull/35052) · [3ea58b1](https://github.com/ggml-org/llama.cpp/commit/3ea58b123c87a5a9f414fd9cd7476092655e6b8f) | Adds integrated MTP handling. Upstream Metal slice checks cover layout and short greedy output. Full-weight acceptance and HIP speed remain open here. |

## Qualification sequence

1. Pin the candidate revision, shards and hashes, actual GGUF metadata, tensor types, template, tokenizer and head layout. Check license and notices. Keep weights external. Compare the upstream changes and dependencies with the [pinned source](../source-lock.json) in an isolated build. Preserve the existing engine pins.
2. Establish one-slot text inference with speculation off. Verify model loading, HIP dispatch versus CPU fallback, prompt construction, output, stop tokens, restore and cancellation. Compare short and long prompts against a compatible upstream reference. Record cold and warm prefill, time to first token, decode and peak memory.
3. Test the embedded head at fixed depth one, then additional supported depths. Check actual acceptance, full round time, greedy parity, sampled behavior and rollback. Require independent architecture and tensor guards before enabling adaptation. Keep Qwen4 and Flash-Next fast paths isolated.
4. Validate vision separately with the matching projector. Check Studio launch and fallback, run Qwen4 and Flash-Next regressions, then qualify a complete portable package. Keep this experiment independent of [Test32](TEST32_PLAN.md) so throughput comparisons remain attributable.
