# Test25 · Flash-Next and Qwen4 in Studio

Experimental Windows HIP gfx1151 build. The Test24 reference on Qwen4 Q8_0 MTP2 produced 4,479 generated tokens in 105.149 s across 21 requests and 1,890 verify rounds. That is 42.60 tokens/s and 55.63 ms/round. All 11 first checks matched and dispatched. These are Test24 results only. The 45 ms target remains open.

Test25 keeps the clean-text block cache. The candidate handles the full rebuild of block keys, especially scalar decode following an image. Flash-Next requires the 48-layer shape, EXL3 experts (family 2, checked first) or recognized Q4 experts (family 3), one stream and sequence, 1–4 queries, 8,192–65,536 blocks and the exact native F16 boundary. Qwen4 fresh rows use family 1. No format conversion, forced MTP, loader or sampler changes.

On first eligible use per family, layer and query count, the native output is retained. The candidate must match every F16 bit before reuse. A mismatch disables that tuple. Look for Q4R_POOL25_CHECK with half_diff=0 equal=1 followed by Q4R_POOL25_RUN with fused=1. A cache hit or absent marker cannot establish dispatch.

The angle update compares one position triple per lane, ballots across 32 lanes and recomputes only changed triples. At 31,680 blocks the update launches 248 thread blocks instead of 7,920. This is a work count, not a latency measurement. The first check also skips the old full FP32 diagnostic buffer. The explicit FP32 rounding boundaries remain.

First device check should use Flash-Next EXL3, a single long chat above 32k context with an image, then normal text generation. Q4 GGUF can use the same profile. Device results for Test25 are NOT_RUN.

Test25 engine input `2a6bf39c42f3a5576696a3c2455a63296bf819e8`. Host launcher policy PASS for one profile and 30 switches. Native transport fixtures pending. GPU NOT_RUN.

Log intake reports throughput from completed requests. The MTP2 round metric requires two drafted tokens per verify across all requests. A RUN is attributed only after an exact matching CHECK for that model family, layer and query count. Neither marker measures the time saved.

[Engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49522951072) Linux server build PASS. Real ggml fixture matched both Flash routes and Qwen4 with invalid shapes and closure checks rejected. Manifest SHA-256 `205a397528f63fb60d40834572892f68b7cff255e591a41fd6f300ab4ff51179`. [Benchmark tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523548413) 322 PASS. Portable local tests 46 PASS. Packaging requires a successful native export and real artifact digest.

Local profile tests 6 PASS. The single preselected profile requires the exact [launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523074707) and the fully qualified [portable parent](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523818846). The Studio guide prioritizes one long EXL3 image chat with ordinary text continuation.

The separate gather preparation prototype does not ship in this ZIP.
