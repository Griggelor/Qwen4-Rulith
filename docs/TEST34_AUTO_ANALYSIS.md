# Test34 · Auto-MTP, media and prompt reuse

19 December 2026 · [Measurement history](TEST34_RESULTS.md) · [Test35 implementation plan](TEST35_PLAN.md) · [Device protocol](BENCHMARK_PROTOCOL.md)

## Decision

Keep the Auto-MTP controller eligible whenever a compatible MTP configuration is available and the operator allows it. A loaded projector alone is a poor proxy for the cost of a reply. Flash-Next already adapted with images. Nano still needs a separate compatibility change and validation. Prioritize Nano cold prefill, continuity of the controller across turns and the quality of lookup candidates. Raising the draft maximum alone does not address these findings.

## Scope and evidence quality

Three new operator-supplied Test34 Studio sessions on the Radeon 8060S produced 29 completed, untruncated requests. No logged ROCm exception, no request-level restores. The final process termination occurred after the requests. Binary and weight hashes, power state, exact prompt parity and output quality were not independently verified. These are exploratory observations, not a paired benchmark. All rates below use total timed tokens divided by total time unless identified as medians. Prompts, token IDs, conversation identifiers, file paths and raw logs stay outside Git.

## 1. Nano · prefill is still the primary gap

Same 25,274 cold input tokens by length. MXFP4_MOE, one slot, text only, 262,144 configured context, Q8_0 KV, Flash Attention, 42/42 layers offloaded, logical batch 2,048, MTP off. First two rows from the [previous measurements](TEST34_RESULTS.md). The separate 1,024 / 512 run restored 18,432 tokens and is excluded.

| Physical batch | Cold seconds | Prefill tok/s | Decode tok/s, first reply | Initial ROCm0 / host compute buffer MiB |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 95.442 | 264.81 | 27.72 | 739.94 / 569.33 |
| 1,024 | 89.110 | 283.63 | 27.66 | 795.62 / 1,122.11 |
| 2,048 | 86.404 | 292.51 | 27.64 | 907.00 / 2,227.68 |

The new reply generated 2,450 tokens, 2,449 timed in 88.616 s. The first doubling saved 6.33 s, the second 2.71 s. Combined gain +10.46% in prompt throughput, 9.04 s saved. Reserved host compute memory nearly quadrupled. These are scheduler reservations, not measured peak use. One observation per size. The observed 603.12 tok/s [stock Vulkan](MISTRAL_NANO.md) used 21,225 input tokens and 8,192 / 8,192. The current result is 48.5% of that rate, but the ratio cannot isolate the backend or batch effect.

**What the graph rules out.** 35 sampled graphs, no monitored CPU or other placements. The largest sampled score tensor was 192 MiB, below the [256 MiB budget](../research/test34/nano34.h). Even 2,048 queries against 25,600 cells give 200 MiB. The [strip planner](../research/test34/nano.patch) has no reason to split at these shapes. Q8_0 target attention used its native path. No speculative round ran. Neither speculative overhead nor the new compact F16 draft path can explain this plain-generation gap.

**Where to measure next.** Full 2,048-row prefill windows with one pass each span 6.49–7.36 s. The score matrix grows substantially across the prompt, while the full-pass wall time moves much less. This is a reason to measure per-token work in GDP, expert routing and MXFP4 projections alongside the indexer, top-k and attention. It does not identify a kernel. The server submits work asynchronously. A host wait can include prior GPU work. Probe 4,096 separately with the projector off and MTP off. It can cross the strip threshold after 16,384 cells. Verify actual split counts, memory and logits before moving toward the [Test33 Sgemm failure case](TEST33_RESULTS.md). Avoid a global batch increase.

## 2. Flash-Next · actual controller behavior

EXL3 4.05 bpw, external matching MTP head, one slot, 262,144 configured context, batch and physical batch 8,192, draft physical batch 2,048, Q8_0 target and F16 draft KV. Temperature 0.6, top-k 20, top-p 0.95 and presence penalty 1.5. Both new sessions used minimum 0 and maximum 3. The earlier no-projector control was configured at 4 and executed three proposals per verification.

| Configuration | Replies | End context | Cold input | Cold tok/s | Timed tokens / seconds | Decode tok/s | Median reply tok/s |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Earlier fixed 3, no projector | 9 | 145–152K | 145,452 | 1,308.33 | 2,922 / 75.164 | 38.87 | 42.92 |
| Auto 1–3, no projector | 10 | 145–157K | 145,454 | 1,312.72 | 2,697 / 68.364 | 39.45 | 40.35 |
| Auto 1–3, projector and image history | 18 | 128–142K | 128,243 | 1,063.88 | 5,132 / 140.500 | 36.53 | 37.37 |

| Configuration | Accepted / drafted | Acceptance | Verifications | Proposals / round | Emitted / round | ms / round |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier fixed 3 | 1,797 / 3,375 | 53.24% | 1,125 | 3.00 | 2.60 | 66.81 |
| Auto, no projector | 1,346 / 2,089 | 64.43% | 1,351 | 1.55 | 2.00 | 50.60 |
| Auto, image history | 2,851 / 4,459 | 63.94% | 2,281 | 1.95 | 2.25 | 61.60 |

The text aggregate improved 1.48% over the earlier run. Mean verification time fell 24.3%, accompanied by 23.1% fewer emitted tokens per round. The per-reply median moves the opposite way. Dropping each session's final reply gives 40.48 versus 40.67 tok/s. This sensitivity check demonstrates that a small change in workload can reverse the ordering. The comparison also changes lookup, sampler-clone handling, history shortcuts and proposal adjustment. There is no isolated Auto-MTP speedup estimate here. The earlier 47.8% comparison mixed images, draft modes and builds and should not be used as the cost of a projector.

### Image input and retained history

All 28 Auto requests logged permission and the rate estimator. Each of the four requests processing images had adaptive probes. Three recorded a measured choice. The cold request processed nine image batches and the other three processed one each. The 12 image decode messages sum to 29.572 s, including 19.983 s on the cold prompt. The cold wall interval was 120.542 s. Treat those image intervals as part of prompt work, never add them again to response time. Dense batches were reduced from 8,192 down to 768 during image processing.

| Within the projector session | Requests | Timed tokens | Decode tok/s | ms / round | Emitted / round |
| --- | ---: | ---: | ---: | ---: | ---: |
| At least one new image decode batch | 4 | 1,058 | 34.66 | 58.60 | 2.03 |
| No new image decode batch | 14 | 4,074 | 37.05 | 62.48 | 2.31 |

The first group took less time per verification, yet emitted fewer tokens per round. Media processing can include replayed history. The second group still had images in the retained prefix. A projector-loaded session with a fresh text-only conversation remains missing. Do not disable drafting on all image replies based on this evidence.

### Dispatch and timing

Use only windows with at least ten passes, more than one and at most four rows per pass on average and less than 10 ms aggregate gap. The maximum here is three proposals plus one target row. This is stricter than the generic Test34 parser's six-row limit. Mixed windows can survive the filter. Times below are accumulated host intervals divided by passes, not kernel timings.

| Session | Passes | Rows / pass | Wall ms | Target ms | Draft ms | Catch-up ms | Sample ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| No projector | 848 | 2.33 | 48.01 | 40.41 | 3.35 | 1.78 | 1.76 |
| With images | 1,447 | 2.90 | 60.78 | 51.68 | 4.37 | 2.07 | 1.87 |

The target interval accounts for about 11.26 of 12.77 ms difference. More rows are being verified in the image run. In the first rate snapshots per request, median measured costs at depths 1 / 2 / 3 were 46.35 / 57.64 / 66.85 ms without the projector and 53.53 / 60.83 / 67.67 with images. These are eight versus fifteen early snapshots, not matched samples. They suggest a larger difference at small depth.

Both sessions logged gather graphs. Selected QSA dispatch samples show legacy scoring without the projector and Wave32 pair, fused pooling and scoring with images. In the pinned Qwen4 graph, repeated or ranked positions can preclude block-key cache reuse after an image. Plain follow-up text can still qualify for compact visibility. Instrument cache eligibility, invalidation, rebuild, actual stream and row shape, then time matched depths. Do not force reuse over ranked image positions or infer that one kernel is inherently faster.

## 3. What the optimizer learns today

- [Auto26](../research/test26_auto/policy.inc) probes depths 2, 3 and 1 while eligible samples are scarce. [Auto28](../research/test28_auto/policy.inc) keeps the incumbent within a 3% margin. The server holds probe selections for up to nine calls and regular selections for up to 32. The first timing after a shape change is excluded. Widths can be revisited after 256 steps. These selections can be interrupted by lookup, capacity or task boundaries.
- [Rate30](../research/test30_rate/rate.inc) estimates the conditional probability of acceptance at each position reached. Expected output at depth three is 1 + p1 + p1×p2 + p1×p2×p3. It blends 75% of this estimate divided by measured round time with 25% of observed throughput. Width costs are tracked separately. A rejection at position one provides no evidence about position two.
- The [sampler fitting path](TEST32_PLAN.md) would evaluate proposal temperature scales. All 28 requests logged rate=1, lookup=1, fit=0 and sampler_fit=0. No fit update was observed. The gate can exclude grammar or backend sampling. The logs do not disambiguate the specific predicate. The optimizer learns timings and conditional yield here, without training model weights.
- In the staged server, q4r_single_reset clears the single-slot timing and survival estimates when the task, context band or sampling mode changes. The request launcher replaces lookup32 and fit30. Every one of these 28 requests reset the controller. 23 reached a logged non-probe choice, five ended with no such choice. Median time from reset to first choice was 2.14 s without the projector and 2.30 s with it. These are productive generation seconds, not recoverable downtime. At first choice the third position had a median of only 3.5 and 4 reached observations. This motivates conservative reuse of prior observations.

## 4. A chat dictionary already has a starting point

The [Test32 index](../research/test32_adaptive/lookup.inc) rebuilds from committed token history available to the request. That history can already contain earlier messages. It retains the latest continuation position per six-token hash bucket, checks exact suffixes up to 16 tokens, separates matches at length 12 and proposes up to three tokens. Media placeholders break matching. A chosen copy bypasses neural drafting for that round. The existing target draw-and-match path verifies the proposal. Copy results stay out of MTP timing estimates. Lookup learns by match class and width within the request, with a cooldown after zero acceptance.

| Session | Searches | Matches | Verified copy rounds | Accepted / proposed | Copy acceptance | Other proposal acceptance | Search time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Auto, no projector | 1,351 | 132 | 102 | 144 / 227 | 63.44% | 64.55% | 4.390 ms |
| Auto, image history | 2,281 | 341 | 234 | 363 / 511 | 71.04% | 63.02% | 7.638 ms |
| Combined | 3,632 | 473 | 336 | 507 / 738 | 68.70% | 63.51% | 12.028 ms |

- Lookup covered 9.25% of rounds. Its 507 accepted proposals account for 6.48% of 7,829 timed output tokens. These are verified matches, not extra tokens or measured savings. Copy and neural proposals are selected in different circumstances.
- First-position hits were 267/336. At positions two and three the conditional hits were 174/212 and 66/81 respectively. Only 81 third positions were reached. Longer blind copies can raise verification cost even when later conditional acceptance looks high.
- The two replies exceeding 1,000 generated tokens had only 9/39 accepted copy proposals across 18 of 1,135 rounds. The other 26 replies had 498/699 across 318 of 2,497 rounds. Both long replies came last in their sessions. Treat this as a signal to measure change of subject and repetition, not a length-based disable rule.
- Recorded search time is about 3.31 microseconds per search and 0.006% of aggregate generation time. Reusing the index alone cannot explain a large speedup. More valuable candidates are repeated identifiers, paths, phrases and code spans where a single last occurrence is ambiguous. A vocabulary hit without a reliable continuation is weak evidence.
- All 28 Flash-Next requests logged an empty conversation ID. A slot number, shared system prompt or model name cannot identify the chat. Start from the exact visible history and prove continuity before reusing mutable state. See the [isolation and evaluation design](https://github.com/Griggelor/Qwen4-Rulith/blob/6afa19a75dd94277122df3cdc10af7eb31386973/docs/TEST35_PLAN.md).

## Reproduction notes

Run the [offline summarizer](../verification/test34/summarize.py) separately on each private process log. For each completed request use generation count minus one and sum durations before dividing. In these Flash-Next records that count equals accepted plus verifications. Sum RESULT32 counters per session, check searches against verifications, subtract its proposed and accepted counts from REQUEST for the residual neural rates. Associate image decode messages and choices with the following completed request in the same one-slot process. Exclude image warm-up. Measure the first logged choice after each reset from the monotonic log timestamps. A choice event is not a token count. The tighter four-row window filter and conditional groupings above are additional analyses. No estimate here uses hidden prompt text.
