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

## Benchmark and model artifact gate
Gufo model card reviewed on Dec 8: Q4_K_M 240 MB SHA-256 a03cca1d7211e663fd032689fe8c128c7d7e8cb47f19632747875fa75cee0cac; BF16 801 MB f06ee2892f8fb7c7124eb8487c1c36a7739dce41fb295cc6e29f3fe4941b7d5b. Converted from RadixArk revision cb9d9b21871526620506c9a6fb4d3f5ffff1bdc7 with target tokenizer revision 400b9113d44de8dfb8541a690aebbeaf8f597d3b; card explicitly says upstream llama.cpp can read the layout but does not run the drafter with Qwen4. Header checks now validate exact trained feature metadata, vocab strings and merges content digests against target, pinned head bytes (only approved Gufo model-card variants), plus separate MTP and DFlash2 identities in schema 4. DFlash1–7 modes are standalone DFlash2 widths, not DMTP. Required structured mixed feature marker and actual draft counters; greedy same-target/same-corpus comparison. No weights downloaded or redistributed. Engine source commit 9a95e87, build 48110228427, policy CI 48110228439. New benchmark fixtures CI pending.
