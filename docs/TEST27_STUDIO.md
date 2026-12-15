# Test27 · Studio on Windows x64 gfx1151

[Qwen4-Rulith_Portable_gfx1151_Test27-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49649321968/artifacts/16932335053) · experimental · GPU NOT_RUN. GitHub lists retention through 2027-01-14. Development branch `test27-deepseek41` from Test26 `c51a8329432e025e2ed7e415eb929dab64542740`.

## One device check

Unpack the complete archive to a new directory. Select only `hip` in Unsloth Studio. Leave `ds41` and `.kpack` next to it. Keep [Test26](TEST26_STUDIO.md) for rollback. No SDK, scripts, weights or downloader are included.

For DeepSeek-V4.1-Flash-1214, use whichever of the two targets is already present. Prefer **UD-Q2_K_XL** to UD-IQ3_XXS for the first 128 GB run. If starting from scratch and optimising only for throughput, UD-IQ2_XXS has the smaller expert footprint. Keep all GGUF parts on a fast local NVMe and open the first shard. Use one session, 32,768 context and one normal long text response. Select the matching 1214 DSpark drafter in Studio if available. A 1017 drafter or Qwen MTP head is unsuitable. No second quant or fixed-depth series is required.

Keep the normal server log for the load and generation. Look for Q4R_DS27, the actual server cache allocation, DSpark initialization or absence, draft acceptance, prompt and output timings and any cache hit/upload or direct I/O statistics. Cache size zero or an absent drafter needs investigation before interpreting low throughput. A configuration line cannot establish actual GPU execution.

## Architecture and safeguards

- The native launcher reads a bounded local GGUF v2/v3 metadata prefix. Only an exact `general.architecture=deepseek41` selects `ds41/llama-server.exe`. Filenames and draft model metadata do not trigger this. Unrecognized or missing headers and global capability probes retain the original route. Use a local model path. The launcher cannot determine the architecture of a remote identifier.
- Qwen4 Q8_0 and Flash-Next EXL3/Q4 retain Test26's profile, job handling, original argument tail, PathFix and engine DLLs. The DeepSeek server has its own DLL directory and process-local rocBLAS catalog. The two backends share the original sibling kernel packs. Both inherit the parent's limited standard handles and are placed in a kill-on-close job at process creation.
- [Pinned llama.cpp](https://github.com/ggml-org/llama.cpp/tree/08c00f2becc85024ef5cb4d705e402bf9a65b0a0) supplies the DeepSeek model, sparse attention, per-layer Engram hashing, MoE cache and draft-dspark. It shares an n-gram lookup idea with Flash-Next, but requires its own compression groups, KV/index sources, hyper-connections and drafter. No Gufo code is shipped. This architecture does not use Test26's Qwen Auto-MTP controller.
- For automatic placement the launcher requests mapped weights, lazy Engram, CPU expert storage and GPU caching. The backend decides which expert reads use direct I/O. It can use the Windows file cache for other accesses. A side process calls the local HIP DLL to read free memory on a single visible device, then exits to release its context before server startup. No double-counting of shared RAM. Unavailable device information or a budget below 4 GiB disables automatic GPU cache allocation.
- The initial cache heuristic reserves 16 GiB plus 1 GiB per 32,768 configured context tokens, 10 GiB for an explicit drafter and 2 GiB for a projector. It rounds down to 256 MiB and caps the result at 84 GiB. Unknown or zero context uses a 1M-token reserve. For 96 GiB free and 32K context with a drafter, this gives 69 GiB before any projector. The formula is a starting estimate. Measure actual allocations on the device. Numeric cache settings (including zero), explicit load/lazy modes and custom placement take precedence. No automatic changes to sampling or the draft depth.
- The launcher forwards Studio's speculative settings. Select DSpark and supply a compatible GGUF such as the [Unsloth 1214 sidecar](https://huggingface.co/unsloth/DeepSeek-V4.1-Flash-1214-GGUF/tree/main) in the model directory. No implicit download, validation of third-party drafter identity or conversion of MTP to DSpark.

## Evidence and optimization priorities

[Unsloth's estimates](https://unsloth.ai/docs/models/deepseek-v4.1-flash) are decimal GB. The weight column excludes the Engram shard. Plenty of storage is still needed for expert streaming.

| 1214 variant | Download | Engram | Other weights |
| --- | ---: | ---: | ---: |
| UD-IQ2_XXS | 300.5 | 135.2 | 165.3 |
| UD-Q2_K_XL | 334.8 | 135.2 | 199.6 |
| UD-IQ3_XXS | 394.7 | 161.3 | 233.5 |

The 25–30 decoded tokens/s target is unverified. [Gufo 1214](https://github.com/gufo-org/gufo/pull/2053#issuecomment-7725827605) reported 18.8 plain and 24.1 DSpark on new prompts with a 144.7 GiB cache on Gorgon Halo. [Gufo on 128 GiB Strix Halo](https://gufo.blog/docs/development/models/deepseek-v4.1-flash) measured 26.04 with 1017 UD-IQ2_XXS and DSpark. Different weights, hardware and runtime preclude treating either as a Test27 number. The first DeepSeek diagnostic priority is expert misses and SSD traffic per generated token, followed by verification acceptance. Raising cache size can trigger memory pressure and increase latency.

Source comparison with [Gufo ad5b5706](https://github.com/gufo-org/gufo/tree/ad5b57065ac0c43632667019003a5886254d047d) and our Test26 source:

1. **Qwen4 and Flash-Next.** [Gufo #1459](https://github.com/gufo-org/gufo/pull/1459) combines the router projection and top-k for 1–8 rows. [#1829](https://github.com/gufo-org/gufo/pull/1829) integrates expert counts. Our existing ggml_cuda_match_topk_moe consumes logits. Check producer layout and intermediate consumers first. Compare expert IDs, tie ordering and weights before enabling a wider fusion. Gufo's larger router tiles regressed Flash-Next.
2. **Flash-Next EXL3.** [Gufo #1433](https://github.com/gufo-org/gufo/pull/1433) batches GDN state rollback after rejection. Our code already fuses some state writes and exposes GDN replay. Count remaining per-layer replay calls on rejects before combining them. Require identical post-rejection state and restored output for partial acceptance, images and subsequent turns. Gufo measured GGUF. The benefit for EXL3 is unknown.
3. **Avoid a redundant workaround.** [Gufo #1935](https://github.com/gufo-org/gufo/pull/1935) addresses blocking streams after graph creation. The Test26 ggml CUDA/HIP stream pool already requests cudaStreamNonBlocking. No unconditional query or barrier was added.

These three observations are source research. The shipped Qwen and Flash kernels remain Test26.

## Verification

- [DeepSeek native build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49628655789) PASS at `b7af8cfe7f54fbab45ff13cfc9521e0ef6e8a8bd`. TheRock and Ninja from the original source-lock.json. HIP graphs enabled. Build check covered 170 device commands. Independent binary inspection identified 160 embedded AMDGPU ELF objects with gfx1151 metadata. IQ3_XXS, IQ3_S and MXFP4 names are present. This cannot establish device dispatch.
- [Router fixtures](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49629922123) PASS, Linux and Windows. Includes GGUF truncations, explicit settings, argument quoting, model and sidecar selection, process lifetime and missing pack.
- [Linux CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49649253278) and [Windows portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49649321968) PASS on synthetic, untrained data. The local HTTP server generated four tokens using two GGUF shards with lazy Q5_K Engram, shared index and compressed KV sources and mixed IQ2_XXS, IQ3_XXS, IQ3_S and MXFP4 expert tensors. The Windows test used the packaged router with CPU placement. A previous cleanup race was fixed by verifying release of the mapped shards.
- Windows qualification includes hostile catalog override, 50 existing profile header cases, DSpark help, 23 + 22 x64 PE files and 4,268 + 4,321 resolved local import symbols. Not all dynamic loads are exercised on a CPU runner.
- Downloaded and rechecked all 576 payload records including the 295 Test26 files preserved in place and the complete 13-file DeepSeek export. The replaced items are the top launcher and operator guide. Source pins, parent manifest and license records are included.
- Package commit `7246c9ea14b30a0a5e2a9b033e8d4950f4bb1ccc`. GitHub archive 259498911 bytes, SHA-256 `7e089c4d6c1ff83392d457daeec126b12f7a89d8fd6c2c322090692192540d55`.
- Inner ZIP 259498703 bytes, SHA-256 `6585500b67bb09dd259a0874f3e543e66bcfb69d44f807570c770b5547bfa720`.

Studio interaction, GPU cache residency, real models, DSpark output, image and tool behavior, and performance remain NOT_RUN.
