# Qwen4-Rulith

**19 December 2026 · [Active development on test37-muse-nano-hip](https://github.com/Griggelor/Qwen4-Rulith/tree/test37-muse-nano-hip)**

[Start here](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/docs/START_HERE.md) · [Current evidence](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/docs/STATUS.md) · [Portable packages](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/docs/PORTABLE.md) · [Contributor instructions](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/AGENTS.md)

[**Test37 · Compact Muse DFlash-2 and Nano chat drafts**](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/docs/TEST37.md) · [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269/artifacts/17326865356) · [Studio guide](https://github.com/Griggelor/Qwen4-Rulith/blob/test37-muse-nano-hip/docs/TEST37_STUDIO.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50528975269). Windows packaging and synthetic CPU checks passed. Original-model qualification on the Radeon 8060S remains open.

[**Test36 · Muse Glimmer 1.5 with DFlash-2 and Nano Auto-MTP**](https://github.com/Griggelor/Qwen4-Rulith/blob/test36-nano-muse-hip/docs/TEST36.md) · [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891/artifacts/17321593680) · [Studio guide](https://github.com/Griggelor/Qwen4-Rulith/blob/test36-nano-muse-hip/docs/TEST36_STUDIO.md) · [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50518349891) · [Device test plan](https://github.com/Griggelor/Qwen4-Rulith/blob/test36-nano-muse-hip/docs/TEST36_PLAN.md). Windows packaging and synthetic CPU checks passed. Qualification with the original models on the Radeon 8060S remains open.

[**Test35 · Nano fallback**](https://github.com/Griggelor/Qwen4-Rulith/blob/test35-nano-muse-hip/docs/TEST35_STUDIO.md) · [Device results](https://github.com/Griggelor/Qwen4-Rulith/blob/test36-nano-muse-hip/docs/TEST35_RESULTS.md) · [Gufo and Windows HIP review](https://github.com/Griggelor/Qwen4-Rulith/blob/test36-nano-muse-hip/docs/HIP_ENGINE_REVIEW.md). Muse INT4 failed on the Test35 tokenizer. Keep stock available for Muse. Qwen4 Q8_0 and Flash-Next remain regression targets. Shared optimizations stay independent of file quantization. DeepSeek is frozen at Test31. The engine baseline on main stays pinned.

[**Test34 Studio guide**](https://github.com/Griggelor/Qwen4-Rulith/blob/test34-nano-hip/docs/TEST34_STUDIO.md) · [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672) · [Paired CPU checks](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50410181765) · [Test35 candidates](https://github.com/Griggelor/Qwen4-Rulith/blob/test34-nano-hip/docs/TEST35_CANDIDATES.md). Keep this revised build for Nano rollback. Compact attention is limited to F16 KV. Q8_0 KV keeps native attention. Windows packaging and synthetic CPU comparisons passed. [First Nano Studio results](https://github.com/Griggelor/Qwen4-Rulith/blob/test34-nano-hip/docs/TEST34_RESULTS.md) on the 8060S show successful text generation at batch 2,048 and physical batch 512. The adaptive controller ran at maximum 2. Maxima 4 and 5 remained limited to three proposals.

[**Test33 fallback guide**](https://github.com/Griggelor/Qwen4-Rulith/blob/test33-unified-hip/docs/TEST33_STUDIO.md) · [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) · [Nano CPU verification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360912859). Windows packaging and synthetic CPU checks passed. [Test33 device observations](https://github.com/Griggelor/Qwen4-Rulith/blob/test34-nano-hip/docs/TEST33_RESULTS.md) include Nano prefill failures. Keep stock available for Nano.

[**Test32 Studio fallback**](https://github.com/Griggelor/Qwen4-Rulith/blob/test32-adaptive-lookup/docs/TEST32_STUDIO.md) · [Experimental Windows ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50328877831/artifacts/17241880654) · [Test32 measurements](https://github.com/Griggelor/Qwen4-Rulith/blob/test32-adaptive-lookup/docs/TEST32_RESULTS.md). Test32 combines adaptive MTP depth with bounded prompt lookup for Qwen4 and Flash-Next. Windows export and package checks passed. Studio observations now cover Qwen4 Q8, Flash-Next and Qwen4 UD-Q4_K_XL. Controlled 200K qualification remains open.

<details>
<summary>Earlier handover snapshots, superseded</summary>

**2026-12-13 · [Active development on test16-topk-ties](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties)**

[Test21 downloads and operator guide](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/TEST21_STUDIO.md) · [Test20 results](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/TEST20_STUDIO.md) · [Current status](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/STATUS.md)

Test20 reached 33.36 tokens/s with the reference and 32.94 with fresh-score on the long image history. Test21 separates incremental target key reuse from MTP proposal adjustment. All six Windows profiles passed packaging checks. Start with **rank-cache-check** on the saved chat and confirm checked incremental reuse before timing. Keep the existing reference until Strix Halo performance and Studio quality are measured.

> **2026-12-13 Test19 current checkpoint:** [Native Test19](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) all predecessors passed, Windows HIP build running. [Canonical portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698707) 44 fixtures PASS, export gate running. [Script-free profiles](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties/research/test19_profiles) 21 fixed profiles/22 flags, [corrected native launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49109958307) process fixtures PASS; [four initial complete profile derivatives](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276674) five package fixtures PASS, exact canonical ZIP required. [295 benchmark client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110512386) PASS, including new Test19 marker intake. Ranked shadow successor host/model compile PASS, actual key reuse open. No Test19 ZIP, physical GPU, performance, quality or Studio launch/cancel proof yet; Test18 preserved. See [current status](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/STATUS.md).

> **2026-12-13 Test19 current checkpoint:** [Active status](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/STATUS.md). [Corrected follow-up full HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106080177) PASS, [Gather source/graph](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106633698) PASS. [Exact Test19 native/export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49106884807) host/server PASS, gated on predecessor; [portable qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49108698707) 44 fixtures PASS, actual export/package pending. [Physical qualification matrix](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/TEST19_PHYSICAL_QUALIFICATION.md). Separate [ranked-cache lifecycle shadow](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties/research/ranked_cache_shadow) host fixture PASS, graph compile pending, no actual cache reuse. New opt-ins OFF; no GPU or throughput claim, no new portable artifact yet. Test18 preserved.

> **2026-12-13 latest verify follow-up:** [Active branch](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties/research/verify_followup) adds tiled long-context masks, conservative scalar cache rearm after removing problematic cells, native reference-mask check and pure embedded MTP vision-history copy elimination. [Mask/rearm host and actual memory compilation](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103119783) PASS; [latest consolidated build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49103403993) source stage PASS, CPU server compile running at inspection, native gated on predecessor. All new code default OFF. No physical GPU parity, measured throughput or new portable package; Test18 preserved.

> **2026-12-13 consolidated verify research:** [Active branch full staging](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties/research/verify_full) combines MTP2, expert/GDN and QSA candidates plus the new no-cache pool views and greedy vision cap. [Prior MTP2 native PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49097390131); [verify bundle](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101264458) host PASS, Windows native running at inspection; [pool CPU and graph](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101883575) PASS; [vision source/host](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49102118067) PASS. [Full qualification](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49102301312) queued, gated on predecessor. All new code default OFF, no GPU performance/parity claim, no new portable package. Test18 unchanged.

> **2026-12-13 physical MTP2 observation:** [Anonymized real Studio results](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/TEST18_MTP2_ECHTSYSTEM_2026-12-13.md), 126–135.5K occupied, 34.32 counted t/s, 59.65% acceptance. [Independent default-off MTP2/R1 candidates](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties/research/mtp2_cycle), [native qualification run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49097390131). Cold/append execution observed; full 200K/AR/restore/quality/Flash-Next acceptance remains open. Test18 ZIP unchanged.

> **Current development (2026-12-11):** [Test18 review remediation and R1–R7 research](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties). Native/portable CI PASS. [Current status](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/STATUS.md).

**Latest complete portable diagnostic:** [Test18 ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272) with QSA restore fix, explicit embedded MTP and role-aware ordinary-log diagnostics. Native and portable CI PASS; Test17 remains independently available. [Setup and verification](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/PORTABLE.md). Full physical qualification incomplete; first MTP2 Studio observation documented above. [Test16 performance reference](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031).

</details>

Independent Rulith-based llama.cpp HIP backend for native Unsloth Studio compatibility.

## Scope

Build an independently distributable native Windows x64 HIP engine for AMD Strix Halo (gfx1151), initially focused on Qwen4-35B-A3B. Keep Unsloth Studio as the existing harness and preserve the original engine as an independently selectable fallback. No new GUI, model manager, training pipeline or agent platform.

## Targets (not achieved benchmarks)

- At least 50 output tokens/s, ideally 60–80, at approximately 200,000 actually occupied context tokens in a 262144-token window.
- Correct sparse QSA/indexer execution, updated compatible MTP head and adaptive draft scheduling.
- Primary model and acceptance target: Unsloth Qwen4-35B-A3B Q8_0 GGUF, without requantization. EXL3 is deferred and not a release requirement.
- Portable Windows ZIP containing complete hip/ and sibling .kpack/ runtime. Extract and select hip in Unsloth; no installation, scripts, compiler, SDK or reuse of old backend files.
- Stable multi-hour coding workloads and no functional regression of the existing Flash-Next path.

## Historical Test02 baseline status (not current)

P1 — graph and HIP backend instrumentation implemented and compiled; baseline packaging and fixture tests pass. Engine-only Test01 is not a suitable operator delivery (missing hipblas.dll when selected directly). Portable Test02 packaging is running independently of engine compilation. Real GPU measurements, Unsloth integration and performance acceptance remain open. No performance claims.

Candidate engine source: [Rulith llama.cpp](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937), pinned by the [Rulith v0.9.0 patch manifest](https://github.com/rulith-dev/rulith-inference/blob/v0.9.0/bootstrap/UPSTREAM.json). This is a candidate reproducible baseline, not a verified match to an existing installation.

## Independence and licensing

This is an independent project, not an official Rulith or Unsloth product. Upstream code and third-party components retain their respective licenses and notices. No model weights or private production logs are distributed. Runtime redistribution and dependency licensing must be verified before binary releases.

First engine-only diagnostic artifact verified: [CI 48080044176](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176), [artifact 16178029759](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176/artifacts/16178029759). Historical artifact only; do not select it in Unsloth. See [portable delivery](https://github.com/Griggelor/Qwen4-Rulith/blob/test32-adaptive-lookup/docs/PORTABLE.md) and [CI 48092081636](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48092081636).

Earlier research progress · [R1–R7 implementation and verified evidence](https://github.com/Griggelor/Qwen4-Rulith/blob/test16-topk-ties/docs/DEVELOPMENT_R1_R7.md). Production Test16 unchanged.
