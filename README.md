# Qwen4-Rulith

Independent Windows x64 HIP backend for Unsloth Studio on AMD Strix Halo (gfx1151). Test33 prioritizes Mistral Nano, followed by Flash-Next. Qwen4 Q8_0 remains the regression baseline.

**18 December 2026 · [test33-unified-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test33-unified-hip)**

| What you need | Where to go |
| --- | --- |
| Resume development | [Start here](docs/START_HERE.md) · [Evidence log](docs/STATUS.md) |
| Run Qwen4 or Flash-Next | [Test32 Studio guide and experimental ZIP](docs/TEST32_STUDIO.md) · [Delivery and rollback](docs/PORTABLE.md) |
| Continue Auto-MTP | [Test32 design and checks](docs/TEST32_PLAN.md) · [Test32 observations](docs/TEST32_RESULTS.md) · [Test33 scope](docs/TEST33_PLAN.md) |
| Next model | [Mistral 5 Nano Preview](docs/MISTRAL_NANO.md) is in scope. The unified text port is experimental. See [Test33](docs/TEST33_PLAN.md). DeepSeek development is frozen at [Test31](docs/TEST31_STUDIO.md). |

Keep the installed engine available. Extract the entire portable package in a fresh directory and select `hip` in Studio. Windows packaging passed for Test32. Studio runs cover Q8, Flash-Next EXL3 and Q4_K_XL. Controlled 200K qualification remains open.

[Development contract](AGENTS.md) · [Source lock](source-lock.json) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md) · [Earlier README](https://github.com/Griggelor/Qwen4-Rulith/blob/8e352418fbb0c3d5e8198786d26e3fd285196922/README.md)
