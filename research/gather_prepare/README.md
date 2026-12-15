# Single-pass preparation for sparse attention

This experiment is separate from the Test25 portable runtime. The Test24 target graph reported a single stream, 126,720 cells, three queries and 2,051 selected entries per query. The MTP masked route with 2,115 entries is out of scope.

The pinned qwen4exp_gather_attn graph casts each selection to float, shifts by one, pads to 2,304 entries and branches into row indices and a log mask. For valid inputs up to 262,144 cells both integer shifts are representable exactly. Selected cell zero has row zero and mask +0. The -1 sentinel and padded entries have row zero and mask -infinity (F16 bits 0xfc00). Order, duplicates and gaps must survive.

The candidate maps one output offset to both values directly. On a three-query strip this covers 6,912 pairs. No KV, ranking or attention math changes. The test replays six input patterns per shape, including maximal cells and all-invalid rows. CI extracts the original graph fragment by exact hash and compares both entire buffers using ggml CPU.

Before integration, prove contiguous inputs, exact graph closure for two outputs, allocation lifetimes and valid producer bounds. Check both device outputs against the original before enabling reuse. Actual launch count, latency, GPU parity and end-to-end speedup are unmeasured.
