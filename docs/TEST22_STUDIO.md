# Test22 · Sampled MTP2 on Qwen4 Q8_0

[Download the single Windows x64 gfx1151 profile](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49258389206/artifacts/16738240814) · GitHub sign-in may be required. Scheduled expiry is 13 January 2027.

Extract the entire download into a separate folder. If it contains an inner ZIP, extract that too. Keep `hip` alongside `.kpack`. Select the new `hip` directory in Unsloth Studio and reload the model. Keep the previous installation separate.

## What changed

Test21 combined reported a ROCm launch failure at synchronization shortly after an incremental rank update. This does not identify a faulty kernel. The second run used no drafts. The separate mtp-presence run generated 2,402 tokens in 68.771 seconds at 34.93 tokens/s with 1,293 accepted out of 2,202 proposals. The eight requests are an observational baseline. No adjustment was logged.

The server supplies a ceiling derived from remaining context, output budget and slot limits. With a ceiling above two, the two-token implementation still drafts two. Both Test21 gates tested the ceiling for equality. Test22 requires exactly one initialized MTP implementation with depth two and capacity of at least two at both checks. A final short step still uses the original proposal. The existing model, sampler and history checks apply. The verified target distribution and recorded proposal remain coupled through the original rejection sampler. Individual seeded sequences can change.

The candidate stages the locked Test20 source and adds the sampled proposal code. It omits the entire Test21 rank cache. The portable experiment selects fresh-score and mtp-presence only. No change to model precision, context, vision or loader settings.

## One device check

Use one normal run of the same long image chat with embedded MTP depth 2, one slot and unchanged sampling. Look for Q4R_MTP_ADMISSION with initialized_mtp=1 depth2=1 snapshot=1, Q4R_MTP_LIMIT showing the actual capacity, and Q4R_MTP_PRESENCE adjusted=1 for positions 1 and 2. A snapshot only shows eligibility. Compare completed requests by total generated tokens divided by total generation seconds. Keep prompt evaluation separate. No claim of a speedup or stability qualification.

## Evidence

Local host tests pass for exact capture and draw snippets with synthetic slot data, both positions, capacities 1, 2, 3 and 10000, mixed and longer implementations, stale history, multiple slots and 600,000 synthetic verifier draws. The fixture supplies a synthetic history. The actual Linux server compile and eight CPU graph comparisons passed. Windows HIP compilation and native start checks passed. Studio, on-device dispatch, quality, stability and speed remain unmeasured.

[Build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49253589980) · [Launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49252851568) · [309 client tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49253256069) · [Portable base](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49258329624) · [Profile](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49258389206)

The derivative passed 50 synthetic header probes, local catalog override, version smoke and PE checks across 23 executables and libraries. The final audit records 297 files plus the manifest. All 292 original payload hashes were preserved. The attested engine source contains no Test21 rank cache.

| Item | SHA-256 |
| --- | --- |
| Source manifest | `1378d2bee94d020ac9c206f655ecf1c7567b8fe0a10f47f5c81959b7fbcb8677` |
| GitHub download | `84d3e9bc28d6fc2d23f80066ed2b76be7bd86d6ce7cd0b5511c907bc33f5cd1c` |
| Inner portable ZIP | `7b7ed970c3427bdbb3f01aab8cf45d49d8ec3fbf9ea9de875c4cec0d91e36b0b` |
