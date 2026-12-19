# Test35 experiment register

19 December 2026 · [Sequence and gates](TEST35_PLAN.md) · [HIP and model review](HIP_ENGINE_REVIEW.md) · [Current package](TEST35_STUDIO.md)

The [first build](TEST35.md) passed Windows packaging and synthetic target checks. Host tests cover short Auto-MTP admission and Muse shape checks. It also includes optional phase diagnostics, early row selection in the two final blocks and batched Muse feature reads. The [first Test35 device logs](TEST35_RESULTS.md) show real Nano generation and an early Muse tokenizer failure. Controlled comparisons below remain open. Follow the [Test36 sequence](TEST36_PLAN.md) before resuming the original register. The earlier [candidate list](https://github.com/Griggelor/Qwen4-Rulith/blob/6afa19a75dd94277122df3cdc10af7eb31386973/docs/TEST35_CANDIDATES.md) and [adaptive design](https://github.com/Griggelor/Qwen4-Rulith/blob/6afa19a75dd94277122df3cdc10af7eb31386973/docs/TEST35_PLAN.md) remain available for provenance.

## Findings after the first build

Read the [source audit and screening method](TEST35_ARCHITECTURE_AUDIT.md) before selecting a kernel. The historical 25,274-token Nano run already entered WY. Its first twelve full batches could not use the positive-output final-layer crop. For Muse, confirm that a rejected assistant has not left a target-only run. Check slot rollback near the first actual KV overwrite. Separately reproduce the optional Nano F16 compact plus sliced query corner before broadening that path.

## Original Test35 decisions per model

| Priority | Start with | What decides the next change |
| --- | --- | --- |
| 0 · Nano | Reproduce 25,274 cold input tokens at logical and physical 2,048. Record GPU time and queue gaps separately. | Select one of N1–N4 by measured potential seconds saved. Any repeat of the 8,192 launch failure takes precedence over tuning that batch. |
| 0 · Muse | Identify the installed 1.5 target and DFlash-2 files. Confirm unchanged HIP text and full-block operation. Match stock Vulkan plain and drafted Studio runs. | If text fails, use step G1 in the plan before touching DFlash. If only drafting fails, use steps G2–G4 in the plan. Otherwise compare prefill with and without tap extraction and injection. |
| 0 · Auto | Compare requested method list with active owners, caps, overrides and actual proposals. | Correct admission only where the bound is safe. Flash-Next and Qwen4 stop after Auto and the inexpensive media test. |
| 1 · Windows | Look for a measured shared stall or poor residency in the two priority models. | Select W1 or W2 only when a repeatable wait, paging or bandwidth penalty is visible. |

A large microbenchmark gain matters only to the extent that the affected operation contributes to response time. Record an attributable phase, a matched control, a predicted wall-time range and the measured result for each candidate. Keep wins on one family independently switchable.

## Single-change comparisons

| ID | Isolate | Candidate | Keep the reference if |
| --- | --- | --- | --- |
| N1 | GDP at 3 steps per token, 64-value lanes padded to 128, convolution state traffic | First remove a measured materialization or fix an unnecessary dispatch fallback. Only then consider a native rectangular state kernel with explicit snapshot mapping. | First divergent recurrent state, lost decay/readout order, unsafe checkpoint or a smaller kernel offset by more copies. |
| N2 | Selected rows per expert and MXFP4 up/down projections, shared FFN separately | Group rows for the same expert and reuse activation tiles, decoded codes and scales in LDS. Measure sort, gather and scatter too. | Routing or scale reconstruction changes, small batches lose, or temporary memory consumes the long-context margin. |
| N3 | Scoring, exact top-k, mask writes, attention after 2K, then 8K and 64K keys | GPU mask fill, graph reuse for stable windows, then one specialized index or radix path. Validate ties, masked cells and ragged tails. | Reuse requires stale pointers, ranking changes or padded keys become visible. Keep native Q8_0 and the compact F16 guard. |
| N4 | Fixed 1/2/3 versus bounded Auto, low and high acceptance | Include target-only rounds with measured catch-up and re-probing. Test 4/5 only after real state qualification. | Re-entry loses state, late positions are miscounted, a cap is bypassed or total time grows. |
| N5 | Actual MXFP4 tile selection, active tiles and early exits per expert | Compare the rectangular grid with a list of occupied tiles at the same width, including list construction and output scatter. | The traced route differs, savings disappear after setup or row order differs. |
| N6 | Convolution, norms, padding and the three-step GDP layout | Match the real three-update layout, then evaluate a 128 × 64 state if state time dominates. | State or rejection replay differs, or the full prompt does not improve. |
| N7 | Three-stream residual writes and simultaneous reads | Fuse writes with the same operation order before testing shared reads. | Existing fusion already covers it, or measured traffic does not matter. |
| M1 | Plain Muse 2K at depth 0, 16K and 32K | Profile dense FFN, gate, QKV and global/local attention. Try last-layer row selection, shared-input projection dispatch or adjusted matrix tile stages individually. | Missing requested rows, changed scale or layout, lost width-one performance or no measurable TTFT improvement. |
| M2 | Target taps off, taps on, interleaving, injection, final assistant context | Batch layer extraction, then direct resident transfer. Consider bounded assistant context only after complete wrap and restore parity. | Layer input index differs by one, transfer time moves to another wait, or draft context differs. Global target history stays intact. |
| M3 | Fixed 16-position proposal calculation and target-only verification rows 1–16 | Compare physical 8 vs 9, then legal chunked and single-launch shapes per matrix. Reuse shared inputs and test a narrow HIP kernel only for hot shapes. | Better wide passes harm plain decode, ordinary prompts, parity, startup or peak use. |
| M4 | Realized draft acceptance and total verified cycle time | Choose a legal verification prefix after selection. Compare plain, best fixed on development fixtures, and adaptive on different fixtures. | The sampler changes, adaptation depends on future outcomes, or repeated probes lose more than the chosen width saves. |
| M5 | Feature transfers and CPU interleaving | Adapt upstream device rows with the same five inputs and original batch ordering. | The producer and consumer cannot share the buffer safely or the full run regresses. |
| M6 | Full bidirectional assistant block with a smaller, known verification cap | Prune only the output projection after the last cross-position operation. Compare a compact selector separately. | The policy requires all scores, row semantics change or savings are lost at a kernel boundary. |
| W1 | Host idle before a required wait, copy-engine handoffs and rollback recapture | Submit work before waiting. Test recorded restore by kept length, then small in-stream copies separately. | Extra CPU cost, timeout, lost error propagation, inconsistent restore, invalid capture or no improvement with instrumentation off. |
| W2 | WDDM usage, allocation latency, cold upload and hot projection bandwidth | Profile placement under the unchanged loader. Consider ordering frequently used buffers earlier. | Direct-read behavior changes, loading regresses excessively, or residency and steady-state time do not improve together. |

## Minimum evidence for a decision

Use this compact record in the evidence log once a run exists. Include the build and fixture identity with each row. Split cold/warm, target/drafted, greedy/sampled and model pairs across rows.

| Case | Measurements | Acceptance evidence |
| --- | --- | --- |
| Cold prompt | Fresh and reused tokens, prompt seconds, actual batch, first token, first visible answer, peak MiB | Matched control, no CPU diversion, no recovery retry |
| Generation | Timed outputs and seconds, wall time, achieved widths, accepted / attempted, committed per round, draft / verify / restore time | Reference continuation, correct stop and response, no context loss |
| Interrupted or restored | Retained rows, state checks, replay count, first token after resume | Same continuation as a clean execution of the confirmed history |
| Packaging | Engine, GGML and runtime identities, source and manifest, export status and full ZIP smoke | Clean Studio launch, actual targeted HIP dispatch and selectable rollback |

## Retained backlog

A persistent chat dictionary is not on the critical path. Lookup32 accepted 507 of 738 offers in the latest Flash-Next sample. Search totaled about 12 ms over 28 requests. Their conversation IDs were empty. Keep the existing request-local behavior. Revisit only when measuring additional useful proposals and saved response time with verified ownership, expiry, edit handling and cross-chat isolation. Keep tree speculation, alternate quantized heads, KV compression and new vision support outside the current experiment set.
