# Test34 · Nano HIP

18 December 2026 · [Start here](START_HERE.md) · [Test34](TEST34.md) · [Test33 evidence](https://github.com/Griggelor/Qwen4-Rulith/blob/423bfa644a71e11652aa4a755cb398dfd55cb162/docs/STATUS.md)

Windows export pending. Keep [Test33](TEST33_STUDIO.md) available. Test34 is experimental. GPU, real weights, long context and Studio NOT_RUN.

## 18 December · Initial Nano changes

Add a cache-only graph for the single NextN layer, strip the prompt index and attention work by query, and gather selected cache rows with their original per-query mask. Add opt-in fused gather, skip unused draft hidden-row reads, preserve the replay guard on sampler clones, and measure complete rounds for explicit caps four and five. Add Nano graph submission counters and optional synchronized graph timing. Host graph syntax, strict patch application, strip sizing, cap, rollback arithmetic and controller tests PASS.
