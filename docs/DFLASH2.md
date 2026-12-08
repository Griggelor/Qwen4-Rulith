# Test04 — Qwen4 DFlash2 feature contract (2026-12-08)

Independent branch test04-dflash2 from d183536. Test03 and main unchanged. Source lock unchanged. No model or runtime file downloaded or committed. No GPU evidence.

## Correctness issue and implementation
Gufo converter at 06aea4c and RadixArk checkpoint require dflash.target_feature=hc_mixed, layers 20,24,28,32,36 (+1 convention), block 8, selector top-k 16, causal draft. Pinned Rulith currently captures raw HC stream mean before PLE and attention mix. That is a different feature. The new path uses the exact F32 mixed tensor already produced after PLE and HC gating, without duplicate computation or changing the target attention, weights, sampling, or other output. Context-local bool defaults false, new internal staging API, graph reuse requires same capture mode and layer vector. Missing or stream_mean metadata retains legacy path; unsupported explicit Qwen4 feature rejected. hc_mixed only accepted for Q8_0 qwen4exp 40/2048/16/2, 2048-wide selector drafter, pure draft-dflash, block8/selector16/causal/exact five taps. No automatic DFlash activation, no dual-drafter topology. Log Q4R_DFLASH_FEATURE. No change to Flash-Next mean path, actual regression NOT_RUN. The new path needs native build, real header/loader, greedy parity and sampled correctness at short/long context.

## References
- https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2
- https://huggingface.co/gufo-org/Qwen4-35B-A3B-DFlash2-GGUF
- https://github.com/gufo-org/gufo/blob/06aea4c2a05a199eb053e10a14ec6ee4b858673f/tools/models/qwen4_35b_a3b/convert_dflash2.py
- https://github.com/gufo-org/gufo/blob/06aea4c2a05a199eb053e10a14ec6ee4b858673f/docs/internal/models/qwen4-35b-a3b/README.md

## Evidence gates
Seven touched sources (two extend existing pinned patches, five new), all original hashes verified against immutable upstream manifest and old patched hashes before applying changes. Exact unique anchors; CRLF spec and exact output SHA-256 pinned. Native compile and integration pending. Packaging remains Test03-only until this branch has reviewed build evidence. Do not mix Test03 policy or artifacts with Test04.
