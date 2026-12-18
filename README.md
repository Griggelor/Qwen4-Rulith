# Qwen4-Rulith

Independent Windows x64 HIP backend for Unsloth Studio on AMD Strix Halo (gfx1151). The primary target is **Unsloth Qwen4-35B-A3B Q8_0 GGUF** for long coding sessions. We aim for at least 50 generated tokens/s with about 200,000 tokens in use in a 262,144-token window. The stretch goal is 60–80.

**18 December 2026 · [test32-adaptive-lookup](https://github.com/Griggelor/Qwen4-Rulith/tree/test32-adaptive-lookup)**

| What you need | Where to go |
| --- | --- |
| Resume development | [Start here](docs/START_HERE.md) · [Evidence log](docs/STATUS.md) |
| Run Qwen4 or Flash-Next | [Test30 Studio guide and experimental ZIP](docs/TEST30_STUDIO.md) · [Delivery and rollback](docs/PORTABLE.md) |
| Continue Auto-MTP | [Test32 design and checks](docs/TEST32_PLAN.md) · [Source replay passed](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50311330463). There is no Test32 engine ZIP. |
| Next model | [Mistral 5 Nano Preview](docs/MISTRAL_NANO.md) is in scope. Engine support is pending. DeepSeek development is frozen at [Test31](docs/TEST31_STUDIO.md). |

Keep the installed engine available. Extract the entire portable package in a fresh directory and select `hip` in Studio. Windows packaging passed for Test30. GPU throughput and Studio validation for that build are still open.

[Development contract](AGENTS.md) · [Source lock](source-lock.json) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md) · [Earlier README](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/README.md)
