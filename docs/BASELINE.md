# P0 — source and build baseline

Source candidate: Rulith v0.9.0, immutable distribution and engine commits in source-lock.json. Manifest lists 183 output hashes. This identifies the release source, not a byte-identical installed executable. Installed engine identity remains unknown. This document describes the original source baseline, not current build status; see [STATUS](STATUS.md). The source-lock initialization labels are historical and intentionally not changed.

## Verified source paths

- [Bootstrap](https://github.com/rulith-dev/rulith-inference/blob/d878c07985f02e554767f16305b27e32f7e2035a/bootstrap/bootstrap.py)
- [Install/build instructions](https://github.com/rulith-dev/rulith-inference/blob/d878c07985f02e554767f16305b27e32f7e2035a/docs/install.md)
- [Third-party notices](https://github.com/rulith-dev/rulith-inference/blob/d878c07985f02e554767f16305b27e32f7e2035a/NOTICE.md)
- [Qwen4 graph](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/qwen4exp.cpp)

Upstream build uses Python, CMake, Git, VS2022 C++/Windows SDK, TheRock clang, Ninja 1.13.1 and gfx1151. The upstream bootstrap supports --toolchain, --fetch, --patch, --verify and --build. The SDK pin is from a rolling nightly index and may be unavailable; an alternative must be explicitly pinned and rebenchmarked. Do not silently fall forward.

Build plan in a clean Windows environment:
1. Check out the pinned distribution commit; disable Git line-ending conversion.
2. Run python bootstrap/bootstrap.py --fetch --patch; then --verify. Record hashes and failures.
3. Install explicitly pinned SDK via --toolchain --rocm-version VERSION.
4. Run --build. Record actual compiler, flags, binary hashes and logs.
5. Inspect bin/hip and runtime bundling dependency closure. The upstream build copies only selected runtime files; it is not automatically a self-contained ZIP. Verify ROCm/VC/OpenMP redistributability and required GPU code objects. No GUI distribution.
6. Verify executable help/version and test directly before Unsloth. Test Flash-Next regression and Unsloth Qwen4-35B-A3B Q8_0 GGUF separately on real gfx1151. Record model revisions and hashes locally; verify compatible official MTP sidecar before use. Q8_0 refers to model weights, not necessarily every auxiliary tensor or KV cache. EXL3 is outside current scope.

## Evidence and risk

Source inspection confirms opt-in LLAMA_MTP_QSA, LLAMA_QSA_DECODE_GATHER, LLAMA_QSA_SPARSE. LLAMA_MTP_QSA_MIN_T defaults to 128; LLAMA_QSA_DECODE_GATHER_MAX_T to 32. STRIX_FA_GATHER defaults on. In qwen4exp.cpp lines 855–899 the MTP graph may use dense attention for small batches, with additional IndexShare branches; lines 2139–2200 contain gather, direct-index and masked attention branches. These are source findings, not runtime dispatch or root-cause evidence.

Licensing: upstream NOTICE identifies MIT llama.cpp and ExLlamaV3/kyojin components; Apache-2.0 hipfire and Crucible components. Preserve their original licenses and notices. SDK/runtime component redistribution remains unresolved. No third-party code copied into this repository at initialization.
