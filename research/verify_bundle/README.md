# Consolidated verify research — 2026-12-13

From actual Test18 MTP2 Studio evidence (126–135.5K, target decode ~76% of sampled host cycle wall): assemble one reproducible research candidate rather than rebuild each isolated experiment. Preserve Test18 and all production policies. No automatic enabling.

## Implemented code paths and independent switches

| Candidate | Opt-in | Evidence before this composition |
|---|---|---|
| MTP2 hidden row deferral | Q4R_EXPERIMENTAL_MTP2_DEFER_HROW | actual common + Windows full build PASS |
| MTP2 margin cap | Q4R_EXPERIMENTAL_MTP2_MARGIN_CAP | same; uncalibrated hypothesis |
| R1 expert direct-scan | Q4R_EXPERIMENTAL_Q8_DIRECT_SCAN | exact native build PASS, device planner check still needed |
| R1 shared expert late MUL/ADD + two roots | Q4R_EXPERIMENTAL_HC_LATE_TAIL and Q4R_EXPERIMENTAL_HC_LATE_TAIL_DEPS | standalone native full link/smoke PASS |
| R2 GDN alpha epilogue + dt-only dependency | Q4R_EXPERIMENTAL_GDN_ALPHA and Q4R_EXPERIMENTAL_GDN_ALPHA_DT_DEP | standalone native full link/smoke PASS |
| R3 QSA complete-block rank expansion | Q4R_EXPERIMENTAL_QSA_RANK | standalone native full link PASS |
| QSA rank order fast path | Q4R_EXPERIMENTAL_QSA_RANK_ORDER | new source candidate, strict order only, falls back on any tie/inversion |
| QSA pair score 5–8 query rows | Q4R_EXPERIMENTAL_QSA_PAIR_WIDE | new source candidate, original 1–4 unchanged; requires existing pair and Wave32 admission |

The shared dispatcher is reconstructed from separately pinned R1 and R2 exact native source identities. Only the four reviewed insertion sites per candidate are accepted, including three shared sites. Deterministic R1 then R2 insert ordering, exact projection back to both independently qualified source files. This is a source composition proof, not a proof of GPU ownership interaction, allocator parity or performance. R6 allocation observer is deliberately excluded from timing build. The prior MTP2+direct scan exact stage is reused; QSA rank source digest is pinned. New two-source QSA patch requires post-Test18 SHA256, exact anchors and reverse proof.

The rank order bypass affects only the existing single-sequence ranked branch in set_input_qsa. It checks every adjacent key with the existing position/ext comparator; strictly increasing implies unique order. Equal keys (including M-RoPE duplicates), any inversion, and multiple sequences use original sorting. Does not enable the block-key cache for ranked groups, change visibility, metadata or block membership. Its benefit depends on physical layout after append/image/restore.

Wide pair reuses the same arithmetic, visibility, LDS-per-NQ, DPP/shuffle, and reference score check. Maximum LDS for Q rows grows to 16 KiB plus 32 bytes. May reduce query staging overhead at MTP4–7, but can reduce occupancy; measure versus Wave32. Existing pair opt-out still authoritative. For device comparison use existing Q4R_QSA_WAVE32_DECODE_CHECK=1 with GGML_CUDA_DISABLE_GRAPHS=1 (separate check runs). No change to Top-K policy, masks, KV type or sample settings.

## Why ranked block-key reuse is not yet enabled

Pinned qwen4exp.cpp build_qsa_top_k sets kb_dup from memory, admits cache only with scalar ubatch + !kb_dup. set_input_qsa ranks by pos, ext.y, ext.x when duplicates/gaps require it, uses rank/r grouping and rank%r slots, and asserts !ranked for the current cache. Inserting/removing one cell before a block can shift every later group; same physical representative may then refer to different members/rope positions. Simply removing the guard is incorrect. Next design needs exact per-block member/position identity, mutation/rollback/restore invalidation and bounded dirty fallback/full rebuild; parity with no-cache F16-rounded reference. MTP IndexShare reuse similarly bypasses the shared tail_idxs provenance required by gather; verify actual index contents and masks before altering gather admission. No forced dense/sparse switch.

## Qualification

Prior MTP2 build [49097390131](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49097390131) both jobs SUCCESS, source log checked 5 methods and exact 49 patch chain; previous candidate speculative.cpp fa2606d9... and MMVQ 5d29cf60... pinned in stage. New host guard tests (10,085 rank cases and 360 pair guard cases planned), merge negative tests, Linux actual library and pinned Windows full HIP build, source hashes and logs. New CI pending at commit. No device tests, new portable ZIP or proven performance. Test one switch/group at a time; only then test composition. Separate check mode and timed mode. Target same 128K and 200K contexts, fixed2/3/4, greedy token hash and natural coding tests, image/append/edit/restore, Flash-Next and long stability. No operator scripts. A complete independently packaged Test19 is a later qualified delivery, not this developer workflow.
