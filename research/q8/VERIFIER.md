# R7 lossless Q8 multi-token verifier

Reuses existing tile format (raw/palette4/high3, escape offsets, alignment, no quantization), shared validated fixture loader, and original lane decoder. Extend synthetic geometry to K256/K8192; old lane probe still built. Host fixture checks all decoded code/scale bits with partial tiles and raw/packed modes. Native probe uses actual signed dot and DPP helpers, independent finite synthetic Q8_1 activation blocks (second half ignored by Q8_0 dot), width 1/2/4/8, three arms: raw register reuse, compressed per-column decode, compressed explicit register reuse. Compiler may already hoist per-column decode. Full device code/scale parity and all output bytes vs raw across four mutations, six rotated event rounds, 12 cells per fixture. Packed size includes offset table. No encoding/activation quantizer timing, actual model ratio or real inference dispatch, no global decompression, no NPU dependency, no runtime changes. Native compile is not physical execution. Use only explicit developer synthetic mode; not operator test steps. Separate existing offline model sampling gate (>=10% net saving) remains mandatory before considering real model adaptation, no model files accessed here.

## Offline feasibility follow-up (2026-12-11, CI pending)

- R7 offline exact codec feasibility hardened: declared GGUF split-set completeness and tensor count, duplicate physical file/tensor rejection, same-family metadata and file-stat guards; equal-size full-tile sampling plus exact tail, per-tensor size-weighted estimate, sample + weighted 10% dual research gate. No real model files accessed, no compression/speed claim, no production change. New synthetic tests and existing codec/native CI pending.

Schema 2 keeps raw sample statistics, adds estimated packed bytes weighted by actual full tile count in each tensor, and records exhaustive exact bytes only when all tiles sampled. Partial tail read once in addition to full-tile budget. Estimates are deterministic point estimates, not statistical confidence bounds, and exclude non-Q8/runtime metadata. Split completeness is declared metadata coverage, not model authenticity. Both sampled and weighted estimate must reach 10% before considering further research; neither alone activates a runtime path.

- R7 pinned split writer correction: [gguf-split](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/tools/gguf-split/gguf-split.cpp#L235-L245) copies full metadata to first shard only; later shards legitimately contain only split fields. Merged output sets split.count=0; first metadata-only shard may contain zero tensors. Offline directory reader now recognizes these cases, validates primary header and any repeated secondary model fields, keeps ordinary header-only behavior unchanged. Added pinned-form tests. No actual model accessed; CI pending.

## CI checkpoint — 2026-12-11

- R7 [48861180092](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48861180092) PASS at 80b01dc: actual arithmetic job 150252195627 nine Python tests (incl pinned first-only/split/merged metadata and weighted/partial tail), four synthetic C++ fixtures (raw/packed 35088/30744, 147968/91752, 280704/282272, 280704/268000 bytes). Actual Windows job 150252195188 native compile PASS. Artifact 16564010584, 90298 bytes SHA256 `5b736fc0d251fef474df7120ef50b7b9449ba65a1446ad87f030da504958ccb5`, expiry 2026-12-18T19:45:25Z. Client 205 PASS 48861180254, policy PASS 48861180125. No actual model ratio or device execution.

## Float parity follow-up (2026-12-11)

- R7 Q8 float verifier hardening: independent scalar lane-order oracle on three sampled rows/all columns for synthetic lossless verifier, poison-before-each-arm and full output finite/write checks, i8 full output-write checks, positive finite event timing and finite weight-scale admission in both float probes. Arbitrary scale-bit codec tests remain unchanged. Both native builds pending; device NOT_RUN.

- Hardened probe CI [48864322611](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48864322611): host/native PASS, GPU NOT_RUN; see STATUS for artifact identity.
