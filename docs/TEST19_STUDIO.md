# Test19 · Studio / gfx1151 · 2026-12-13

Next step · [Test20 operator guide and qualification](TEST20_STUDIO.md).

## Observed baseline

[Original four packages](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276674) completed packaging. Four operator logs, single slot, Qwen4-35B-A3B Q8_0, 42/42 offloaded, Q8 target KV, F16 draft KV, embedded MTP fixed 2, temperature 0.6, top-k 20, top-p 0.95, presence 1.5, vision loaded. Same starting chat per operator, 126240 cold prompt tokens and nine image batches each. Seed and installed hashes unverified. Only aggregate observations retained.

| Profile | Requests | Output | Last context | Initial prefill s | Decode t/s | Accepted/drafted | Verifies | ms/round | First request ms/round |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| reference | 8 | 2725 | 132286 | 78.11 | 34.99 | 1490/2454 | 1227 | 63.29 | 63.533 |
| direct-scan | 8 | 2035 | 144691 | 76.19 | 33.37 | 1094/1866 | 933 | 65.10 | 63.532 |
| reference-graphs-off | 13 | 2622 | 135615 | 78.05 | 32.97 | 1402/2414 | 1207 | 65.56 | 64.395 |
| direct-scan-check (original, invalid check) | 10 | 2739 | 132147 | 76.09 | 34.85 | 1528/2402 | 1201 | 65.20 | 64.410 |

39 completed requests, 10121 generated tokens, 4568 rounds. Use final Q4R_REQUEST once per response. Timed tokens = sum(gen−1) = sum(verifies+accepted), throughput = timed tokens / total generation seconds. Never sum cumulative draft counters. Later contexts and tool continuations diverge. First reference and direct-scan cover only 34 and 15 rounds. Direct Scan shows no established benefit. Keep graphs enabled. All four report idle before Studio killed exit 1. No restore marker, no assertion, no answer quality proof.

Reference pure server windows (passes >=40, rows = 3 × passes, gap <1000 us) cover 862 rounds. Weighted 63.227 ms wall, 48.109 decode, 10.481 draft, 1.990 catch-up, 1.833 sample. Host sections include waits. Decode accounts for 76%, already over the entire 44.29 ms budget for 50 t/s at 2.214 tokens per round. At 200K this budget remains a goal. In each log QSA block-key caching switched off with the first image, target gather and masked MTP observed. Prompt reuse continued. Cost attribution requires same-length text control.

## Check failure and decision

Original direct-scan-check is **INVALID for parity**. Six distinct launch geometries and zero paired planner/output markers, no observed mismatch. Original launcher used two marker names as variables. The [frozen engine](https://github.com/Griggelor/Qwen4-Rulith/blob/260facc7f5271e2abfcf2984981c7c609af989d3/instrumentation/q8_expert_reuse.json) gates [both checks](https://github.com/Griggelor/Qwen4-Rulith/blob/260facc7f5271e2abfcf2984981c7c609af989d3/research/expert_plan_integration/stage.py#L101-L137) on Q4R_Q8_EXPERT_REUSE_CHECK=1 with graphs disabled. Corrected launcher reserves both obsolete names for conflict rejection, sets the real key only in direct-scan-check. A passing run requires schema 3 pass=1 planner=1 output=1 for every observed geometry. Never time a diagnostic run.

## Chronology

- 2026-12-13 · Local C++ policy PASS, including literal name checks, native fixture Python syntax PASS. Added independent Windows child read and inherited conflict tests. Corrected launcher Windows and package qualification pending. Test18, canonical Test19 engine and previous archives preserved. Studio GPU verification of corrected check, matched repeated timing, 200K occupancy, restore, quality and Flash-Next regression NOT_RUN. [Protocol](TEST19_PHYSICAL_QUALIFICATION.md).
- 2026-12-13 · [Corrected launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49117936507) Linux policy and Windows child fixtures PASS. Test19b uses this exact wrapper and the original Test19 payload. Priority is qsa-pool-views against reference after images. Compare vision-history, late-tail and gdn-alpha individually. Corrected direct-scan-check is diagnostic only. Local packaging fixtures PASS. Native packaging pending, device parity and timings NOT_RUN.
- 2026-12-13 · [Test19b](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727) five Windows package gates PASS. New [Test20 fresh score](../research/test20_fresh_score/) opt-in targets the post-image QSA score chain without persistent ranked reuse. Host shape/identity and exact model replay PASS. Cross-platform source, GGML CPU and Windows HIP checks pending. GPU parity, timing and quality NOT_RUN.

## Test19b portable packages

Use the existing [Test19 reference](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49110276674/artifacts/16675189037) as control. Each variant is a complete portable ZIP with the unchanged Test19 engine. Initial priority is QSA pooling. The existing backend may already fuse the contiguous chain, so a regression is possible. Keep the existing reference on a tie.

- [Test19b qsa-pool-views](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16678335669)
- [Test19b vision-history](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16678365535)
- [Test19b late-tail](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16677229591)
- [Test19b gdn-alpha](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16678365553)
- [Test19b direct-scan-check](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118084727/artifacts/16677538177) · diagnostic only

## Test20 chronology

- 2026-12-13 · [Test20 native](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429) exact source stage passed. Separate four-profile launcher for reference, reference-graphs-off, fresh-score-check and fresh-score. Only the diagnostic process requests STRIX_IDX_SCORE_DEC=2 and disables graphs. Local policy PASS. Windows process and GPU checks pending.
- 2026-12-13 · [Test20 source job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429/job/151094781300) PASS, 35 files, SHA256 `80f78851c1d344f3d3d99bc787267e616722793bd77919f46ec5ffcff4c18a3b`, actual server-context compiled, eight CPU GGML comparisons bitwise equal. [Four-profile launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118874006) policy and native process fixtures PASS. Test20 portable requires that exact successful HIP export and verified artifact identity. Local portable subset 31 tests and 11 marker tests PASS. New diagnostic intake rejects incorrect graph/check combinations, distinguishes target width 3 from MTP observations. Native export and device performance pending.
- 2026-12-13 · [299/299 Windows client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119168957) and [Test20 portable fixtures](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119169059) PASS. Test20 derivative workflow requires successful exact native and portable ancestors and validated artifact identities. Six local derivative fixtures PASS. Physical score equivalence and performance NOT_RUN.
- 2026-12-13 · [Test20 profile fixtures](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494/job/151096506889) PASS. Added [GGML matcher probe](../research/test20_matcher) for five sizes, four widths and two roles. Compiles expressions from the exact staged model and backend. Original cast and extra-reader controls should both decline. Local extraction and C++ syntax PASS, structural execution pending. The probe excludes the scheduler and GPU.
- 2026-12-13 · [First structural job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119750581) source validation PASS, probe extraction FAIL before execution. The direct-prefill patch replaces an upstream comment. Extract by real matcher signature and function boundary. Local replay including direct-prefill patch and syntax PASS. Engine unchanged.
- 2026-12-13 · [Staged structural probe](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119836176/job/151098372756) PASS, 40 matched fresh graphs and 80 negative controls. Added independent [MTP proposal experiment](../research/mtp_presence) on CPU only. Local guard, eviction, tie and 600000 synthetic verifier draws PASS. No MTP proposal change in Test20. Model acceptance and efficacy unknown.
- 2026-12-13 · [Windows HIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49118689429), [canonical portable](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119169059) and [all four Test20 profile ZIPs](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49119244494) PASS. Downloaded native, parent and derivative audits agree. Start with fresh-score-check, then reference and fresh-score. [Separate proposal CPU compile](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49120254765) and synthetic tests PASS. Proposal changes excluded from packages. Actual GPU dispatch, parity, quality, speed, restore and Studio lifecycle NOT_RUN.
