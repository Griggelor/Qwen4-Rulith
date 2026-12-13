# Qwen4-Rulith

**Vision MTP timed-cap research (2026-12-13).** [Separate default-OFF candidate](research/vision_adapt/) enables only the existing 1–4 cap selector on exact single-slot embedded Qwen4 Q8 with projector, explicitly requested and greedy-only; automatic profile/history unchanged, sampled .6 excluded, user cap/reset/replay checks preserved. Exact source anchors/reverse verified; admission matrix and stage CI pending. Actual server compile, device parity, speed, package NOT_RUN. Do not combine with margin cap initially.

**Further QSA follow-up (2026-12-13).** [Ranked-reuse and no-cache pooling](research/qsa_ranked_reuse/) adds an exact default-off graph candidate removing four explicit member CONT copies on the narrowly guarded Qwen4 no-cache pool path; sequential ADD, SCALE, norm, RoPE and F16 rounding unchanged. Separate transactional block-identity and canonical IndexShare selection correctness references, not integrated cache/gather changes. Source anchor and reverse proof checked; host/actual ggml CPU parity and graph compile pending. Existing verify bundle [49101264458](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49101264458) Linux host + actual common compile SUCCESS, Windows exact stage SUCCESS, SDK/build still pending at inspection. No second native workflow, no physical proof or new package; Test18 preserved.

**Consolidated verify research (2026-12-13).** Previous [MTP2+R1 direct-scan build 49097390131](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49097390131) both jobs SUCCESS; actual host log confirms 5 tests, 49 exact patches, speculative.cpp `fa2606d9a4764ea047a884237d8ecba4ce349c646e164f078ed1bc096831a0cb`, MMVQ `5d29cf6091d50e5c54169fdc27db359ba5e49b40899b124e4b8044875107bc03`. [Verify bundle](research/verify_bundle/) adds independently qualified R1 late-tail+two roots, R2 GDN+dt, R3 rank expansion, new strict ranked-order fast path and opt-in Pair 5–8 to one staged build. Explicit shared-anchor R1/R2 insertion merge with inverse projections; new QSA source anchors checked against replayed upstream text and reverse proof. All opt-ins remain off; CI host/source/native pending; GPU parity, timing, new portable package NOT_RUN. Ranked block-key cache and IndexShare gather guard intentionally preserved pending exact invalidation/selection proof. Test18 unchanged.

**Physical MTP2 observation (2026-12-13).** [Anonymized evidence](docs/TEST18_MTP2_ECHTSYSTEM_2026-12-13.md): nine real Studio requests, 126–135.5K occupied, 34.32 counted t/s, 29.53–40.02 displayed t/s, 59.65% acceptance, 953 clone skips, zero restore markers. Embedded MTP active despite auto-profile exclusion with mmproj. Target/verify dominates sampled cycle wall. Cold/append execution observed; matched AR/200K/restore/quality/Flash-Next/stability NOT_RUN. [MTP2 cycle research](research/mtp2_cycle/) stages independent default-off hidden-row deferral, first-candidate margin cap, and separately qualified R1 direct-scan; source anchors/reverse and 10 local helper cases PASS; full native CI pending, no new package. Preserve Test18 and prioritize target verification and image-aware QSA correctness.

**Latest complete Windows diagnostic:** [Test18 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48810593582/artifacts/16535602272) — QSA restore fix, explicit embedded MTP, role-aware QSA logging; native and portable CI PASS, physical GPU NOT_RUN. See [Portable](docs/PORTABLE.md) for fingerprints. Test16 and Test17 remain independent references.

Independent native Windows x64 HIP llama.cpp backend for AMD Strix Halo gfx1151 and existing Unsloth Studio.

## Current development — 2026-12-12

**Next step** — [Test18 on Strix Halo in Unsloth Studio](docs/ECHTSYSTEM_TEST.md) with the updated Unsloth model. Check the original restore failure first, then coding quality and decode at matched context depth. Physical validation is pending. See [Strix Halo hardware research and optional tests](docs/HARDWARE_RESEARCH_2026-12-12.md).

[Current handover](docs/START_HERE.md) and [R1–R7 checkpoint](docs/DEVELOPMENT_R1_R7.md): R1/R2 independently full-linked and four-mode version smoke PASS; R3 rank link PASS; R4 link/smoke PASS; R5 linked API PASS; R6/R7 native compile PASS. Research remains separate, default OFF, not in Test18. Actual QSA restore metadata regression 70 cases PASS (24 original underbounds under forced stale flag). [288 client tests PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48967950601). Real GPU/model/200K performance and Flash-Next regression remain NOT_RUN. [Byte-identical inner Test18 reexport](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48967657965/artifacts/16613663548) verified, independent [292-file inventory PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48968246171); no new engine.

- [Download complete Test16 portable ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48635296128/artifacts/16450289031) (byte-identical inner ZIP, expires 2027-01-09 20:03:04 UTC)
- [Test15 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48406419169/artifacts/16336023470)
- [Test14 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48396800340/artifacts/16333030553)
- [Test13 independent fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369541306/artifacts/16317600735)
- [Test12 independent portable fallback](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48369503962/artifacts/16316882973)
- [Current status, exact hashes and provenance](docs/STATUS.md)
- [Current handover](docs/START_HERE.md)

Active branch [test16-topk-ties](https://github.com/Griggelor/Qwen4-Rulith/tree/test16-topk-ties). [Experimental ordered tie scan](docs/TOPK_TIE_SCAN.md), sanitized GPU timeline analysis, independent [INT4 calibration research](docs/INT4_QUANTIZATION_RESEARCH.md). Test16 native/portable CI PASS; 189 benchmark client tests PASS, including cache trajectory A/B comparison, portable runtime identity and Q8 payload analysis; multi-domain research 17 tests PASS (all8 selected under strict synthetic gate). Selective calibration CI PASS and dynamic pack native compile PASS; fixture job PASS: 14 tests and 8 synthetic files (2 raw sidecars and 6 packed fixtures). Preserve previous pins.

Additional isolated [four-arm expert planner research](research/expert_plan/README.md) and [QSA metadata/ordered expansion/combined pipeline research](research/qsa_metadata/README.md): host and pinned Windows compile PASS, physical GPU NOT_RUN; see current STATUS. [Actual host GGML graph study](research/qsa_graph/README.md): broad fusion blocked, narrow chains host-feasible only; actual HIP schedule/parity/timing NOT_RUN. Production Test16 unchanged.

## Scope

- Qwen4-35B-A3B Q8_0 GGUF primary: >=50 output t/s at ~200K occupied in 262144 window, 60–80 desired, not measured.
- Flash-Next standard GGUF, mixed and existing EXL3 regression; no Qwen4 EXL3 release requirement. Native guards on actual shape/type, no requantization/sampling/context change.
- Complete ZIP: extract all, select hip in Unsloth, load model. Sibling .kpack required, mandatory PathFix. No install/scripts/SDK/old runtime/GUI replacement.
- Stable multi-hour coding, QSA/PLE/MoE, compatible MTP/DFlash2 and separately guarded dual/NPU research.
- Immutable Rulith v0.9.0 source lock, exact patched source and CI proof. Host/CI results are not GPU tests. Independent rollback packages; no stable release or private data published.

[Runtime diagnostics](docs/RUNTIME_DIAGNOSTICS.md) · [Portable delivery](docs/PORTABLE.md) · [Development contract](AGENTS.md) · [Benchmark protocol](docs/BENCHMARK_PROTOCOL.md) · [Flash-Next PathFix](docs/FLASH_NEXT_ROCBLAS_REGRESSION.md).
