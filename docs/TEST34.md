# Test34 · Nano HIP

Keep the same portable Windows HIP engine. Scope is Nano text and embedded NextN. No model conversion. The [build](../.github/workflows/test34.yml) stages [the changes](../research/test34) over the verified Test33 tree and reuses the parent GGML binaries. See [current evidence](STATUS.md).

## First check

Use one slot, stock sampling and the existing MXFP4_MOE pair. Compare Test33 and Test34 without speculation, then MTP alone at maximum 3. Use maximum 5 separately to evaluate a wider, time-based window without lookup. Keep Flash-Next and Qwen4 Q8_0 as regression controls. DeepSeek stays frozen.
