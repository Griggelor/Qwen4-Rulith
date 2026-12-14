# Test22 · Sampled MTP2 on Qwen4 Q8_0

## What changed

Test21 combined reported a ROCm launch failure at synchronization shortly after an incremental rank update. This does not identify a faulty kernel. The second run used no drafts. The separate mtp-presence run generated 2,402 tokens in 68.771 seconds at 34.93 tokens/s with 1,293 accepted out of 2,202 proposals. The eight requests are an observational baseline. No adjustment was logged.

The server supplies a ceiling derived from remaining context, output budget and slot limits. With a ceiling above two, the two-token implementation still drafts two. Both Test21 gates tested the ceiling for equality. Test22 requires exactly one initialized MTP implementation with depth two and capacity of at least two at both checks. A final short step still uses the original proposal. The existing model, sampler and history checks apply. The verified target distribution and recorded proposal remain coupled through the original rejection sampler. Individual seeded sequences can change.

The candidate stages the locked Test20 source and adds the sampled proposal code. It omits the entire Test21 rank cache. The portable experiment selects fresh-score and mtp-presence only. No change to model precision, context, vision or loader settings.

## One device check

Use one normal run of the same long image chat with embedded MTP depth 2, one slot and unchanged sampling. Look for Q4R_MTP_ADMISSION with initialized_mtp=1 depth2=1 snapshot=1, Q4R_MTP_LIMIT showing the actual capacity, and Q4R_MTP_PRESENCE adjusted=1 for positions 1 and 2. A snapshot only shows eligibility. Compare completed requests by total generated tokens divided by total generation seconds. Keep prompt evaluation separate. No claim of a speedup or stability qualification.

## Evidence

Local host tests pass for exact capture and draw snippets with synthetic slot data, both positions, capacities 1, 2, 3 and 10000, mixed and longer implementations, stale history, multiple slots and 600,000 synthetic verifier draws. The fixture supplies a synthetic history. Windows HIP, Studio and GPU performance are pending.
