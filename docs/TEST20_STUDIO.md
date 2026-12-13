# Test20 · Qwen4 Q8_0 · Strix Halo

[Measured starting point](TEST19_STUDIO.md) · [Source and comparison contract](../research/test20_fresh_score/) · [Active status](STATUS.md)

## Studio observations · 2026-12-13

Three operator runs with Q8_0, 42/42 layers offloaded, 126237 cold prompt tokens, nine image batches before the first reply, MTP2, temperature 0.6, top-k 20, top-p 0.95 and presence 1.5 over 64. No seed, identical output, file hash or subsequent trajectory assumed. Aggregate only.

| Profile | Requests | Generated | Verifies | Accepted/proposed | ms/round | Timed tokens/s | Cold prefill s |
|---|---:|---:|---:|---:|---:|---:|---:|
| reference | 15 | 3956 | 1796 | 2145/3592 (59.72%) | 65.77 | 33.36 | 76.57 |
| fresh-score | 7 | 1710 | 820 | 883/1640 (53.84%) | 63.04 | 32.94 | 76.96 |
| fresh-score-check | 11 | 2738 | 1251 | 1476/2502 | diagnostic | excluded | 76.50 |

Final request rows only. For each, gen minus one equals verifies plus accepted. Throughput over total generation time. Both timing profiles used graphs. Check used graphs off. Reference had no fresh markers. Fresh dispatch and the separate bitwise check were observed for target and MTP at 31616 blocks, width three, plus MTP width four at 13952. The process-wide score counter reached 12544 strips, including possible standard routes. No mismatch, truncation or assertion reported. All three reached idle before Studio killed the process. This does not qualify cancel, restore or answer quality.

Pure host windows (passes >=40, rows = 3 × passes, gap <1000 us) cover 1152 and 529 rounds. Reference vs fresh decode 50.04 vs 47.45 ms, draft 11.24 vs 11.06 ms. Total request round latency fell 4.15%, observed throughput fell 1.25%. At reference acceptance, fresh would imply 34.81 tokens/s arithmetically. Trajectories diverged after the start. The last fresh reply alone used 399 of 820 rounds with 45.49% acceptance. No causal inference about acceptance or proven net gain. No promotion. [Test21 follow-up](TEST21_STUDIO.md).

The final cumulative draft-mtp counters show 1267 first and 878 second accepted positions over 1796 reference rounds, versus 543 first and 340 second over 820 fresh rounds. The conditional second-token rates are 69.30% and 62.62%. The sampler profile reports mtp_only=0 on the request list in all three logs. The only initialized implementation logged was draft-mtp. Test21 must gate on initialized implementations and verify both positions at runtime.

## What changes

The image history in Test19 coincided with cache=0 for target and MTP. In that case the baseline converts fresh F16 block keys back to F32, bypassing an existing fused HIP scorer. The new route exposes the same rounded keys via an identity map and holds them alive through visibility. The fused operation can read the fresh F16 keys directly. Persistent ranked reuse stays disabled. Index membership, visibility semantics, context, model quantization and sampling settings are unchanged. Extra input traffic and buffer lifetimes can offset savings. Absence of the launch marker means no demonstrated acceleration path.

At 126240 starting prompt tokens and nine image batches, the Test19 reference achieved 34.99 counted tokens/s with 60.7% acceptance and 63.29 ms/round. The 48.109 ms decode section (862 pure server passes) includes waits. It is not a kernel time. At 2.214 emitted tokens per round, 50 tokens/s would need about 44.29 ms/round, a reduction around 30%. This is the performance target.

## Windows x64 gfx1151 · complete Studio packages

GitHub Actions may require sign-in. If the download contains a second ZIP, extract it as well. Hashes below apply to the inner portable ZIP.

| Download | Purpose | Inner ZIP SHA256 |
|---|---|---|
| [fresh-score-check](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/artifacts/16679443358) | 1 · bit comparison, graphs off | `5d33dbeeef16e0965cbc6229e690d8210cf27db442ed566a05c934ef663ef434` |
| [reference](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/artifacts/16679233934) | 2 · timing control | `e8b8572c08ffe058854bdf67b42fa96617d5fda8ddaa52914f030250ef5c30d0` |
| [fresh-score](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/artifacts/16679418511) | 3 · timing candidate | `141397b7de36a21895e89ad4130a72d525e375970a3b4d48dbc462f417bc2d6a` |
| [reference-graphs-off](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/artifacts/16679742736) | Optional · graphs off control | `1d8faef9c3a37d586ea6f356d127287f335c3d9bcc069fc013421b1a7a80378c` |

## Operator run order

Extract each complete archive into its own folder. Leave hip and .kpack side by side. Select the corresponding hip directory in Unsloth Studio and restart the engine between profiles. Keep the same Unsloth Qwen4-35B-A3B Q8_0 GGUF, embedded MTP2, KV formats and generation settings. Record the seed when available. Do not select an internal engine-only artifact.

1. **fresh-score-check** first. Start from the saved image chat, then generate a short stretch of ordinary text. Graphs are disabled and verification copies results back to the CPU. Ignore speed. Require Q4R_TEST20_PROFILE selected=fresh-score-check, graphs_off=1 and Q4R_FRESH_SCORE role=target queries=3 checked=1 with no comparison failure. Check all observed roles and widths. On a mismatch, a crash or a missing target verification sample, stop and retain the log. A graph marker alone cannot establish dispatch.
2. **reference** and **fresh-score** are the timing pair, both graphs enabled. In fresh-score require target queries=3 checked=0 and the matching graph marker. In reference require no fresh markers. Use the same starting state and one long, plain response without tools. Prefer at least 512 generated tokens per trial. Rewind to the same point each time. Alternate order over at least three independent pairs. If Studio generates a short reply followed by tools, retain the first request separately and label later requests as diverged. Do not merge cold prefill into decode.
3. **reference-graphs-off** is optional diagnosis for the comparison process. It is excluded from the timing pair. The earlier Direct Scan check concerned a different kernel. No need to rerun all five Test19b packages.
4. Before promotion, compare greedy output and logits against the established reference separately from sampled MTP2 timings. Repeat on a length-matched text-only control and around 200K occupied, with image append, rollback, restore, edits and cancel/restart. Check Flash-Next regression and blinded task quality. A score bit check covers neither full-model parity nor response quality.

## Reading the result

- Use final Q4R_REQUEST rows once. Count gen minus one, validate against verifies plus accepted. Within a matched run use sums for the ratios. Report tokens/s, accepted/drafted, tokens/round, ms/round and initial prefill separately. Compare the paired changes, spread and median across repeats. A throughput gain explained by different token acceptance alone is weak evidence for the kernel.
- The [intake](../benchmarks/test20_evidence.py) expects one process per log. TARGET_WIDTH3_CHECK_OBSERVED and TARGET_WIDTH3_DISPATCH_OBSERVED are first observations per role and width. They cannot establish all-layer coverage or wall-clock gain. Missing or mixed evidence requires review.
- Keep the reference on a tie, regression or unresolved correctness issue. Separate the [proposal experiment](../research/mtp_presence/) from these binaries. It has no impact on the Test20 samples.

## Historical pre-device build evidence

| Area | Result |
|---|---|
| [Source and CPU graphs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429/job/151094781300) | PASS · 35 staged files, eight bitwise F32 comparisons following F16 rounding, including rewritten inputs |
| [Structural matcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119836176/job/151098372756) | PASS · 40 fresh graphs matched, 40 original and 40 extra-reader controls declined, no scheduler or GPU |
| [Windows launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118874006) and [client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119168957) | PASS · native process checks and 299 client tests |
| [Separate MTP proposal](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49120254765/job/151099694760) | PASS · 600000 synthetic draws and actual CPU common/server compile. Not shipped. Model performance unknown |
| Studio and physical GPU | NOT_RUN · parity, dispatch, sustained speed, answer quality and regression require hardware |
| [Native Windows HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429/job/151096054374) | PASS · full Windows HIP build, runtime audit, no-model startup and scoped internal export |

### Portable qualification

The [canonical ZIP workflow](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119169059) passed 47 fixtures, policy checks and Windows startup. Its [audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119169059/artifacts/16679583773) shows 292 manifest files, 22 x64 PE files, 4267 local imports and 50 simulated header cases. Parent artifact 16679692462, 149617119 bytes, SHA256 `7220f242ddae91e10cc3cd86c50e60e1af4a6eb102be96abcced6c6d92f866dc`. New options OFF in this parent.

[All four profiles](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/job/151108032484) PASS. The downloaded [profile audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/artifacts/16679483284) matches GitHub SHA256 `7da81fed7087ccd1fc817c1ddeeb47f6152c451a013417f6bf2a051f77e4d23c`. Checked each parent archive identity and parent manifest digest against the canonical audit. All four report 23 x64 PE files, 4267 local import symbols, startup, hostile-directory handling, profile selection and 50 simulated header cases. Of 297 file entries, 295 agree across every profile. Only START_HIER.txt and hip/q4r-profile.txt differ. Full ZIP read-back was performed by the Windows workflow. Independent checks here used its downloaded audit records.

### Build identity

The downloaded [native metadata](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429/artifacts/16679098958) SHA256 matched GitHub. Its 35-file source manifest and the final post-build record agree. Source SHA256 `80f78851c1d344f3d3d99bc787267e616722793bd77919f46ec5ffcff4c18a3b`. Relative to the Test19 build audit, only ggml-cuda.cu and qwen4exp.cpp changed and q4r_fresh_score.hpp was added. Source lock identical, no missing entries. Internal Windows artifact 16679677593, 41085180 bytes, SHA256 `4d4a798b35d1f4911f6a73866f2015581ba73199c86bbef443e142a767c12bc6`.

The separate [Test19b profile audit](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16677887190) had identical entries across all five profiles for 295 out of 297 manifest paths. The two differences were START_HIER.txt and hip/q4r-profile.txt. Windows recorded 23 x64 PE files, 4267 local import symbols, startup and 50 simulated header cases per package. This review compared manifests. It did not rerun Studio.
