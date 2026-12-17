# Test27.2 · Studio on Windows x64 gfx1151

[Qwen4-Rulith_Portable_gfx1151_Test27.2-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50095661553/artifacts/17136386668) · experimental · GPU timing NOT_RUN. GitHub lists retention through 2027-01-16. Development branch `test27-deepseek41`. [Test27.1 rollback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50044505424/artifacts/17110896946).

## One device check

Extract the GitHub download and its inner ZIP into a new directory. Keep `hip`, `ds41` and `.kpack` together. In Unsloth Studio use **ds41** from **27.2** for DeepSeek 4.1. Use **hip** for Qwen4 and Flash-Next. The original Test27 ds41 folder bypasses the policy wrapper.

Load the first shard of the same local UD-Q2_K_XL 1214 model. Run one cold text request using the previous long prompt, context, slots, KV, sampling and draft settings. Keep the logical batch at 2048 or more and the physical batch on automatic. If Studio sends a fixed micro-batch limit, choose 2048 before loading. Do not introduce a drafter for this comparison.

Check for `Q4R_ROUTER27 schema=1 revision=27.2 route=ds41 selector=ds41`. The `Q4R_PREFILL27` line reports the launcher plan. Use the **server** values for n_batch, n_ubatch, MoE cache size and direct I/O. Compare the time to the same early prompt progress point as well as prompt eval time and decode rate. Confirm the request started with zero cached tokens. A warm prompt is a different measurement.

## Why change physical batch size?

- A device report confirmed that Test27.1 enabled both the expert cache and direct I/O during a run with slow cold prefill. A large cache allocation alone does not establish a high hit rate.
- The [pinned cache](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1832-L1847) has a 32-token ceiling for its ordinary slot lookup. For larger batches the [scheduler](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-context.cpp#L3450-L3504) groups selected experts, copies usable hits and uploads remaining ranges. The [large-batch path](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L1916-L1953) does not fill the generation cache with these misses. A single physical batch of 2048 can group repeated expert selections that four separate batches of 512 otherwise handle independently. Checkpoints, prompt boundaries and architecture constraints may still split the work. Neither storage traffic nor a speedup can be inferred from batch count alone.
- The automatic increase requires a recognized deepseek41 header, compatible automatic cache placement, no explicit micro-batch or external drafter, context 2048–131072, logical batch at least 2048, at least 96 GiB reported free on one HIP device and at least 56 GiB of projected expert cache. Requested CLI and environment batch limits remain in force. A smaller cache can reduce decode throughput, so check both timings.
- Upstream fitting can stop at an existing CPU expert placement override. Test27.2 includes the first device's requested fit margin in automatic planning and leaves explicit cache sizes alone. This is a conservative estimate, not a measured allocation guarantee.

## Architecture and safeguards

- Both selectors use the same launcher. `hip` checks a bounded local GGUF v2/v3 metadata prefix including metadata-only first shards. An exact `general.architecture=deepseek41` starts `ds41/q4r-ds41.exe`. Other or unreadable headers and global probes via `hip` use Rulith. `ds41` goes directly to the DeepSeek backend including for probes and unresolved headers, rejecting known incompatible architectures. Model filenames and draft paths never select an engine. The route marker omits paths and arguments. Only the server validates the complete model.
- Qwen4 Q8_0 and Flash-Next EXL3/Q4 retain Test26's profile, job handling, original argument tail, PathFix and engine DLLs. The DeepSeek server has its own DLL directory and process-local rocBLAS catalog. The two backends share the original sibling kernel packs. Both inherit the parent's limited standard handles and are placed in a kill-on-close job at process creation.
- [Pinned llama.cpp](https://github.com/ggml-org/llama.cpp/tree/08c00f2becc85024ef5cb4d705e402bf9a65b0a0) supplies the DeepSeek model, sparse attention, per-layer Engram hashing, MoE cache and draft-dspark. It shares an n-gram lookup idea with Flash-Next, but requires its own compression groups, KV/index sources, hyper-connections and drafter. No Gufo code is shipped. This architecture does not use Test26's Qwen Auto-MTP controller.
- For automatic placement the launcher requests mapped weights, lazy Engram, CPU expert storage and GPU caching. The backend decides which expert reads use direct I/O. It can use the Windows file cache for other accesses. A side process calls the local HIP DLL to read free memory on a single visible device, then exits to release its context before server startup. No double-counting of shared RAM. Unavailable device information or a budget below 4 GiB disables automatic GPU cache allocation.
- Automatic cache sizing uses the larger of 16 GiB and 12 GiB plus the fit margin and scratch allowance. Scratch adds 2 GiB above a physical batch of 512 or 4 GiB above 1024. The fit margin defaults to 1024 MiB and becomes zero with fit off. Additional reserves are 1 GiB per 32,768 configured context tokens, 10 GiB for an explicit drafter and 2 GiB for a projector. An unknown context reserves for 1M tokens. The result rounds down to 256 MiB with an 84 GiB cap. Numeric cache settings (including zero), explicit load/lazy modes and custom placement take precedence. No sampling or draft depth changes.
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

## What transfers from libosmos 0.31.0

Source review only. No libosmos code, model conversion, flags or timing results are part of Test27.2. The [release](https://github.com/mrsirg97-rgb/libosmos/releases/tag/v0.31.0) reports 12.1–12.5 tokens/s for a 502 GB MXFP4/MXFP8 build and 42.8 greedy or 39.1 sampled for UD-IQ1_M. Neither measures the 1214 UD-Q2_K_XL GGUF in this package.

1. **Start with direct I/O completion order.** The [pinned cache reader](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/src/llama-moe-cache.cpp#L730-L810) has eight readers and 32 pinned slots of 2 MiB per device. It waits for piece i even when i+1 has completed. [libosmos](https://github.com/mrsirg97-rgb/libosmos/blob/560f1de0561a9856e268aab4bcbd61e7b17f414c/src/ds4/hip_ds4_lane.c#L209-L251) can dispatch groups of ready experts before other reads finish. Our first experiment would upload completed non-overlapping pieces early, keeping each slot until its GPU event completes. Preserve overlapping write order, failure fallback, the final dependency before compute and expert reduction order. This smaller change cannot overlap expert compute by itself. Measure blocked time with later reads ready before attempting to split kernels.
2. **Control DSpark work under memory pressure.** The [libosmos rule](https://github.com/mrsirg97-rgb/libosmos/blob/560f1de0561a9856e268aab4bcbd61e7b17f414c/include/osmos/run/draft.h#L116-L140) raises a cumulative confidence floor to 0.45 for one session with positive expert residency below 50%. The [native sampler](https://github.com/ggml-org/llama.cpp/blob/08c00f2becc85024ef5cb4d705e402bf9a65b0a0/common/speculative.cpp#L1639-L1647) compares each confidence output directly to p_min. Verify head semantics, per-position acceptance and expert traffic before changing thresholds. The cache hit rate is not the fraction of total model bytes resident.
3. **Bound speculative reads only if adding a predictor.** The native reader already issues multiple requested reads. An ahead queue would need priority for real requests and cancellation of stale guesses. The libosmos 1 MiB chunks and 6 MiB speculative budget apply to a different scheduler. No change to Qwen4 or Flash-Next follows from these MXFP4/MXFP8 results.

For the first run, separate the small-batch hit/miss and upload counters from prompt traffic. Record whether direct I/O actually engages. Its aggregate byte counter can include prefill. If the process is killed before final statistics, missing counters are unknown.

## Test27.2 verification

- [Linux sanitizers and Windows launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50094675738) PASS. Automatic planning, explicit CLI and environment overrides, low memory, fit margin, unknown windows and drafter guards covered.
- [Windows portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50095661553) PASS. Both selectors completed the short synthetic test. The dedicated selector processed 2057 synthetic input tokens on CPU at each physical limit (512 and 2048), with matching four-token greedy outputs. The pairing tests server execution and argument handling. Automatic sizing was tested separately with synthetic memory inputs. GPU performance, model quality and production output parity remain unverified.
- Download verification PASS for 577 file records, both launcher copies, all 13 native records and 295 Test26 files preserved in place. Both backend binaries are unchanged. Manifest includes 50 profile cases, PE checks and source pins.
- Package commit `374b3e2f40a08f8d2e7bc7c42fdd4dfaa033448a`. GitHub archive 259653888 bytes, SHA-256 `cbc15147b41f50c2a6c9da3183ff1535dbd15b552e6a4af23677b22be236b72f`.
- Inner ZIP 259653676 bytes, SHA-256 `c4aaa5c677a5ff4534e4516b28129852cf82b7a43f041164db3a3d3d1223b9d6`.

## Test27.1 verification (historical)

- [Launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50044346446) PASS on Linux with ASan/UBSan and on Windows with both selectors. Coverage includes metadata-only headers, unknown paths, CLI and environment settings, wrong architectures, capability probes and missing payload.
- [Windows package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50044505424) PASS for 50 profile cases, both PE trees (23 + 23 binaries), hostile catalog path and synthetic two-shard HTTP decode through each selector. The native DeepSeek server is renamed and retains its original digest.
- Download verification PASS for 577 files, both wrapper copies, 295 unchanged Test26 paths, all 13 native export records and source pins. Real 1214 load, mmproj, DSpark, Studio and GPU timing NOT_RUN.
- Package commit `4a229d81219495fcd7860ced4f5fc318841e5cce`. GitHub archive 259648375 bytes, SHA-256 `a65fbc9049f1de6e2c20b770fb5366d0eca473d59f8fdeeb597970316e727b50`.
- Inner ZIP 259648163 bytes, SHA-256 `76c79e119322916db553cd88d643108c5af387f91f2a0af2bea8b2b68479f7d3`.

## Original Test27 verification

- [DeepSeek native build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49628655789) PASS at `b7af8cfe7f54fbab45ff13cfc9521e0ef6e8a8bd`. TheRock and Ninja from the original source-lock.json. HIP graphs enabled. Build check covered 170 device commands. Independent binary inspection identified 160 embedded AMDGPU ELF objects with gfx1151 metadata. IQ3_XXS, IQ3_S and MXFP4 names are present. This cannot establish device dispatch.
- [Router fixtures](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49629922123) PASS, Linux and Windows. Includes GGUF truncations, explicit settings, argument quoting, model and sidecar selection, process lifetime and missing pack.
- [Linux CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49649253278) and [Windows portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49649321968) PASS on synthetic, untrained data. The local HTTP server generated four tokens using two GGUF shards with lazy Q5_K Engram, shared index and compressed KV sources and mixed IQ2_XXS, IQ3_XXS, IQ3_S and MXFP4 expert tensors. The Windows test used the packaged router with CPU placement. A previous cleanup race was fixed by verifying release of the mapped shards.
- Windows qualification includes hostile catalog override, 50 existing profile header cases, DSpark help, 23 + 22 x64 PE files and 4,268 + 4,321 resolved local import symbols. Not all dynamic loads are exercised on a CPU runner.
- Downloaded and rechecked all 576 payload records including the 295 Test26 files preserved in place and the complete 13-file DeepSeek export. The replaced items are the top launcher and operator guide. Source pins, parent manifest and license records are included.
- Package commit `7246c9ea14b30a0a5e2a9b033e8d4950f4bb1ccc`. GitHub archive 259498911 bytes, SHA-256 `7e089c4d6c1ff83392d457daeec126b12f7a89d8fd6c2c322090692192540d55`.
- Inner ZIP 259498703 bytes, SHA-256 `6585500b67bb09dd259a0874f3e543e66bcfb69d44f807570c770b5547bfa720`.

Studio interaction, GPU cache residency, real models, DSpark output, image and tool behavior, and performance remain NOT_RUN.
