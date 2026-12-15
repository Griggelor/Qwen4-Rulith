# Test25 · Flash-Next and Qwen4 in Studio

[Qwen4-Rulith_Portable_gfx1151_Test25-flash-pool.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523873352/artifacts/16872437652) · Windows x64 HIP gfx1151 · experimental · GPU NOT_RUN. GitHub lists retention through 2027-01-14.

Extract the artifact and its inner ZIP into a new directory. Keep `hip` and `.kpack` side by side. Select `hip` in Unsloth Studio. The launcher selects `flash-pool` automatically. Keep [Test24](TEST24_STUDIO.md) for rollback.

## One device check

Use Flash-Next EXL3 first. Continue a single long chat with more than 32k tokens already in context. Include an image, then generate a normal text reply. Leave the existing MTP settings alone. The regular server log is enough. Q4 GGUF uses the same package.

Test25 keeps the clean-text block cache. The candidate handles the full rebuild of block keys, especially scalar decode following an image. Flash-Next requires the 48-layer shape, EXL3 experts (family 2, checked first) or recognized Q4 experts (family 3), one stream and sequence, 1–4 queries, 8,192–65,536 blocks and the exact native F16 boundary. Qwen4 fresh rows use family 1. No format conversion, forced MTP, loader or sampler changes.

On first eligible use per family, layer and query count, the native output is retained. The candidate must match every F16 bit before reuse. A mismatch disables that tuple. Look for Q4R_POOL25_CHECK with half_diff=0 equal=1 followed by Q4R_POOL25_RUN with fused=1. A cache hit or absent marker cannot establish dispatch.

The angle update compares one position triple per lane, ballots across 32 lanes and recomputes only changed triples. At 31,680 blocks the update launches 248 thread blocks instead of 7,920. This is a work count, not a latency measurement. The first check also skips the old full FP32 diagnostic buffer. The explicit FP32 rounding boundaries remain.

Log intake reports throughput from completed requests. The MTP2 round metric requires two drafted tokens per verify across all requests. A RUN is attributed only after an exact matching CHECK for that model family, layer and query count. Neither marker measures the time saved.

## Evidence

Experimental Windows HIP gfx1151 build. The Test24 reference on Qwen4 Q8_0 MTP2 produced 4,479 generated tokens in 105.149 s across 21 requests and 1,890 verify rounds. That is 42.60 tokens/s and 55.63 ms/round. All 11 first checks matched and dispatched. These are Test24 results only. The 45 ms target remains open.

- [Engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49522951072) PASS at `2a6bf39c42f3a5576696a3c2455a63296bf819e8`. Linux and Windows agreed on the 40-file source manifest `205a397528f63fb60d40834572892f68b7cff255e591a41fd6f300ab4ff51179`. Three files changed from Test24. The inspected HIP object contains four separate square instructions and first additions, a zero-mask branch and bit scan. This was an instruction spot check.
- CPU graph fixtures PASS for Qwen4, Flash-Next EXL3 and Q4. Host simulation PASS for 18,043,008 half outputs over four sizes. [Benchmark tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523548413) 322 PASS.
- [Windows launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523074707), [portable parent](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523818846) and [profile](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49523873352) PASS. Both native header probes passed 50 cases each. PathFix and startup checks passed. The archive contains 23 x64 PE files with 4,268 local imports checked. All 292 parent payload hashes were preserved and all 297 profile payloads verified.
- Outer archive 149791309 bytes, SHA-256 `1756823e1c1c63b80218ec83c3fd61ea3bf51d06849a0eb8e0da2a907175ccc3`.
- Inner archive 149791093 bytes, SHA-256 `5f2699254e97dac9cc4cd74a8f6ef80bc6c1a4efd728d33248cffb374f076e85`.

## Next experiment

[Single-pass row and mask preparation](../research/gather_prepare/) matched both buffers in the pinned [ggml CPU graph](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49524306095) over 96 cases and 552,960 pairs. This separate prototype is outside the ZIP. Device integration, parity and timing remain open.
