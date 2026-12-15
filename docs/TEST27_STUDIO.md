# Test27 · Studio and DeepSeek 4.1

Work on `test27-deepseek41` from Test26 `c51a8329432e025e2ed7e415eb929dab64542740`. Experimental. No device claim.
Keep the Qwen4 and Flash-Next EXL3/Q4 engine intact. Dispatch local DeepSeek 4.1 GGUF separately to [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/08c00f2becc85024ef5cb4d705e402bf9a65b0a0) with native Engram, mapped experts, GPU cache and draft-dspark. Share the reviewed gfx1151 runtime. The SDK and build recipe remain pinned by source-lock.json.

Consider Unsloth 1214 UD-Q2_K_XL first and UD-IQ2_XXS for throughput. The operating target of 25–30 decoded tokens/s requires device evidence. Gufo [#2053](https://github.com/gufo-org/gufo/pull/2053) measured 24.1 on 192 GB with DSpark and a 144.7 GiB cache. That cache exceeds a 128 GB machine's physical memory. The [Gufo reference](https://github.com/gufo-org/gufo/tree/ad5b57065ac0c43632667019003a5886254d047d) is for comparison only.
