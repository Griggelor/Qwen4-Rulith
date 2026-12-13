# Test20 · QSA decode with fresh block keys

## Why this path

Test19 reference spent 48.109 ms of 63.227 ms in the server decode section. After the first image both target and MTP reported cache=0. Existing fused decoding is matched at an F16 GET_ROWS followed by a reshape. The post-image path casts fresh F16 keys back to F32, so the matcher cannot start there. This experiment targets that distinction. It does not repair or bypass the persistent ranked cache.

- Pinned Test19 manifest `7eb245b4421a912d641b55617b5ba9ad1e3e865f5acfd70094d22e6ea35d5749` verified from [the build audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807/artifacts/16675896688). Exact input hashes, one occurrence per anchor, inverse reconstruction and a fresh Linux/Windows manifest are required.
- Default OFF. Only opt in via Q4R_EXPERIMENTAL_FRESH_SCORE=1. Restrict to offloaded Qwen4 Q8_0 geometry 40/256, scalar decode after duplicated positions or a gap, compact visibility, one stream/sequence, complete 1–4 query strip, dimension 128 × four heads, compression ratio four, 8192–65536 blocks.
- Rebuild members, norm, positions and RoPE as before. Round to F16 once. A shared per-input identity array maps block b to current row b. The existing RDNA3.5 decode matcher can now eliminate the conversion and fuse scoring with head reduction and visibility. On a missed match the ordinary GET_ROWS returns the same rounded keys. The input is populated every graph execution, including reuse. No persisted row identities or altered token membership.
- Keep the new temporary F16 source alive through the fused visibility result via the allocator dependency. Leave QSA after shifts/restores and the original duplicate-position protections intact. Only the identity array is reused. No new quantization, target sampler, model or persistent cache format.
- At 32768 blocks an F32 key array occupies 16 MiB per materialization. A fully fused path could avoid 16 MiB of writes and subsequent reads per eligible call, plus several score passes. The shared identity input costs 128 KiB per invocation. Neither traffic nor speed on the actual device has been measured. Initial graph setup and the longer F16 allocation lifetime can offset benefits.

## Evidence required

1. C++ guard and row tests, real GGML CPU cast versus identity graph at 8192/32768/50000/65536 blocks including rewritten input, full graph compile. Then audited native HIP build. An engine-only artifact is internal.
2. First run a dedicated diagnostic variant with GGML_CUDA_DISABLE_GRAPHS=1 and STRIX_IDX_SCORE_DEC=2. This retains the original score and compares the candidate bitwise. Require Q4R_FRESH_SCORE checked=1 per observed role/width. Graph construction or a regular score dispatch marker alone is insufficient. Verify against original Test19 greedy logits/output as a separate test. No performance inference from diagnostic runs.
3. For timing require Q4R_FRESH_SCORE checked=0 on the target, actual runtime comparisons with the same model, images, occupied context, seed and draft depth, three or more independent repeats of at least 512 generated tokens. Also test text-only control, edits, mixed image append, restore, rollback and Flash-Next. Stop on parity, quality or stability failure. No operator-side flags or manual assembly. Preserve the reference.

## External context

[Strix-Halo/strix-llama.cpp](https://github.com/Strix-Halo/strix-llama.cpp) reports acceptance-sensitive adaptive drafting, especially on structured output. [Strix Halo workload table](https://github.com/huppiflupp/strix-halo-llm-speeds) separates rewrite, replacement, new code and thinking workloads with other quants and proposers. Neither is a matched HIP Q8 vision reference. Prioritize a lower cost per verification before tuning proposal depth. No external code imported.
