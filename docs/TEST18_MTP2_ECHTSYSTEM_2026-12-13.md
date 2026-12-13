# Test18 physical Studio observation — embedded MTP2, 2026-12-13

Scope: operator-provided private log, independently parsed. Raw log, paths, prompts, identifiers and credentials are deliberately not committed. Log reports Rulith b11825-19ab5a5e6 on Windows AMD64, Radeon 8060S/gfx1151-class Strix Halo; Test18 reported by operator context, exact installed binary and model shard hashes not independently verified. Primary Unsloth Qwen4-35B-A3B Q8_0 (56.38B including PLE), 262144 allocated, 42/42 layers offloaded, target Q8_0 KV, embedded draft F16 KV, n_max=2 n_min=0 p_min=0, backend sampling=1, temp=.6 presence=1.5, projector loaded and actual images. Batch/ubatch 8196, draft ubatch 2048. No matched AR run, no 200K run, no output-quality proof.

| end ctx | cached | prefill tokens | generated | gen ms | reported t/s | accepted / drafted | verify |
|---:|---:|---:|---:|---:|---:|---:|---:|
|126158|0|126078|81|2044.634|39.13|49/62|31|
|126455|126158|92|206|5122.857|40.02|123/164|82|
|130055|126455|3433|168|4705.975|35.49|94/146|73|
|131079|130055|860|165|4575.042|35.85|93/142|71|
|132710|131079|1481|151|4204.811|35.67|85/130|65|
|133608|132710|766|133|3594.890|36.72|76/112|56|
|134300|133608|540|153|4147.121|36.65|87/130|65|
|134990|134300|151|540|15793.639|34.13|293/492|246|
|135515|134990|24|502|16966.494|29.53|237/528|264|

9 final markers, 2099 counted output tokens / 61.155463 s = 34.3224 t/s; displayed rates use one fewer timed token per request (2090 / 61.155463 = 34.1752 t/s). Acceptance 1137/1906 = 59.65%; pos1 .704, pos2 .489 cumulative; mean prefix+bonus ~2.19, last request 1.90 and .572/.326 by position. All 953 verifies skipped sampler clone, zero restore markers. Cold 126078 tokens / 77.014 s, 1637.08 reported pp t/s; eight subsequent prefix continuations, 12 image decodes in entire log. 24 checkpoints 1515.019 MiB and draft state 303.997 MiB saved at shutdown; Studio reports killed exit 1 after save/cancel, not enough to classify crash or restore success.

## Cost and routing evidence
13 SERVER_WINDOW markers selected with passes>=40, rows==3*passes and gap_us<1000; pass-weighted averages: wall 64.155 ms, draft 10.593, decode 48.862, catchup 1.930, sample 1.919, gap .0046. Host wall instrumentation, not isolated GPU timings; small residual/overlap and selection bias possible. Decode is ~76.2% of these windows. At observed mean 2.19 tokens/cycle, 50/60/80 t/s requires ~43.8/36.5/27.4 ms cycle. Last request low acceptance at near-same context is consistent with workload effects, not proof of context-dependent model regression. Compare MTP1/2/3/4 at identical prompts, seeds and actual occupied context, no forced sampling/quant changes.

- Startup Q4R_PROFILE eligible=0 mmproj=1 adapt=0 history=0; Q4R_PERF_AUTO mtp=0 is automatic-profile admission, not actual MTP activity. Runtime draft-mtp init and positive draft/accept counters establish actual internal speculation. Embedded-head constructor against target path observed, exact shard revision not established.
- Target selected gather (2051 cells, width3, Q8 KV); MTP selected masked (2115, width1, F16 KV, gather_ok=0) and dense observed. F16 alone does not explain refusal: pinned graph guard requires legacy heads or tail_idxs and appropriate shape; do not remove guard.
- Before first image target SCORE_GRAPH cache=1 compact=1 and score matcher idx_score observed; after image cache=0 compact=0/1 and declines, e.g. 32768 blocks/3 queries/12 query rows for target and MTP. Pair wave32+DPP native marker observed for MTP at 8256 blocks/4 queries. Bounded markers not a dispatch census; do not infer fallback for missing marker. Multimodal positional gaps warnings are evidence to investigate, not proof of corruption. Image u-batch bounded down to 768 as context grew.
- Lazy direct PLE enabled (20752 MiB, 160003584 rows x136 bytes); pool/scratch paths observed, no per-stage I/O timing. Do not equate 20 GiB table with per-token traffic.

## Decision and next gates
Physical execution of cold MTP2 and prefix append: OBSERVED; exact restore reproduction, matched AR/1/2/3/4, 200K, model quality, multimodal positional parity, Flash-Next and long stability NOT_RUN. Preserve frozen Test18. Prioritize target verify costs (R1 direct scan/late-tail, R2 GDN, R3 QSA rank) and exact image-aware index-cache admission with device parity, then draft depth adaptation and draft masked/gather equivalence. R1–R7 native/host qualification is not device evidence. No automatic policy relaxation, no private log in Git, no unqualified release. New experimental code must remain default OFF and use exact Test18 replay, source/host/native/device evidence separately.
