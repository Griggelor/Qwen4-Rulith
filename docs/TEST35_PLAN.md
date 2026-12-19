# Test35 · Nano and Muse Glimmer 1.5

19 December 2026 · [First Windows candidate](TEST35.md) · [Studio guide](TEST35_STUDIO.md) · [HIP source review](HIP_ENGINE_REVIEW.md) · [Experiment register](TEST35_CANDIDATES.md) · [Test34 evidence](TEST34_AUTO_ANALYSIS.md) · [Rollback](TEST34_STUDIO.md)

**Device update** · [Test35 observations](TEST35_RESULTS.md) identified a Muse vocabulary failure and a difference between the Nano short controller and lookup gates. Follow the [Test36 plan](TEST36_PLAN.md) for current priorities. This document retains the original Test35 sequence.

## Implementation checkpoint

The first [portable](TEST35_STUDIO.md) contains part of 35.1, the short-controller correction in 35.2, two guarded final-block experiments and a guarded Muse assistant read path. It combines separately switchable changes in one experimental build. Windows packaging and small CPU comparisons passed. The baseline comparisons on the actual device in 35.0 are still needed. The later gates below remain in force. See [verified scope](TEST35.md) for what has run.

Before implementation, consult the [post-build source audit](TEST35_ARCHITECTURE_AUDIT.md). It refines N1/N2 and M2/M3 with checked dispatch predicates, a current device-row implementation and a quantitative screen. The first experiment after the device checks should isolate an observed cost. No new package is implied.

## Product decision

The two performance targets are **Mistral 5 Nano Preview** and **Muse Glimmer 1.5 30B**. Keep the existing Windows x64 gfx1151 Rulith engine, GGUFs and Unsloth Studio workflow. The first deliverable should tell us where time goes on both models and make safe Auto-MTP admission reliable. It should also establish whether the current binary can already run Muse text and DFlash-2. The second deliverable depends on those results.

- **Nano** needs lower uncached prompt latency and a profitable embedded MTP path. Preserve the current MXFP4 expert layout, dense tensors and Q8_0 target cache. No automatic changes to precision.
- **Muse** starts with text, a matching 1.5 GGUF assistant and plain target control. Its DFlash-2 is a separate speculative method with a bidirectional block. It has no dependency on Nano's recurrent rollback policy.
- **Flash-Next and Qwen4** receive only the Auto-MTP correction, regression checks and a small projector eligibility correction if the necessary media state is already available. No new QSA, EXL3, model, image or draft kernel work for either. Qwen4 Q8_0 remains the regression baseline. Preserve the 200K protocol.
- **Deferred** are chat dictionary expansion, persistence across turns, new image pipelines, tree speculation, alternate weight formats, additional backends and Qwen4 Q4 tuning. DeepSeek is frozen at Test31. The [earlier detailed design](https://github.com/Griggelor/Qwen4-Rulith/blob/6afa19a75dd94277122df3cdc10af7eb31386973/docs/TEST35_PLAN.md) retains the learning and dictionary experiments, including isolation tests. This document replaces its priorities.

## Delivery sequence

Each row is independently reviewable. The identifiers describe planned changes, without reserving artifact IDs or promising a date.

| Slice | Depends on | Output and decision | Relative effort |
| --- | --- | --- | --- |
| 35.0 | Revised Test34 | Identify both workloads and run a no-change Muse compatibility check. Collect matched stock controls. | Small if both pairs are available |
| 35.1 | 35.0 | One diagnostic build with phase counters and effective widths. All optimizations disabled for parity. | Medium |
| 35.2 | 35.1 | Fix short Auto-MTP admission. Include only the bounded media check below. | Small to medium |
| 35.N | 35.1 | Trace Nano at stable batches. Select one measured prompt bottleneck, validate the change alone, then evaluate MTP. | Medium for graph work, high for new HIP kernels |
| 35.G | 35.0 and 35.1 | Qualify Muse text, then the full DFlash-2 block. Resolve the first incompatible interface if any. | Small for simple routing, higher for graph or sampler changes |
| 35.V | 35.G | Separate draft and verification budgets, measure fixed widths, then validate adaptive prefix choice. | Medium |
| 35.K | Timelines from 35.N or 35.G | One HIP specialization for the highest remaining wall-time cost. Rebuild and remeasure all affected paths. | High and conditional |
| 35.R | Passing subsets | Combine passing changes, repeat matched checks, audit the complete portable and retain rollback. | Medium |

Start 35.N and 35.G independently once their prerequisites pass. A missing Muse fixture must not hold up the Nano baseline. Keep 35.K separate from controller changes. A successful 35.R can leave a failed experiment disabled with its baseline still available. Describe support separately for target-only, fixed drafting, adaptive drafting and media.

## What would count as progress?

| Workload | First decision | Stretch question |
| --- | --- | --- |
| Nano long input | Beat the repeated Test34 cold prompt time while preserving output and memory headroom. Then compare with matched stock. | Can a 25,274-token cold prompt get below 51 seconds, about 500 tok/s, without changing the model? |
| Muse long input | Match the current GGUF and effective context on HIP and Vulkan. Compare at 2K and 8K fresh and at depth. | Can the actual GGUF path reach 500 tok/s at 8K fresh with drafting enabled and stable first-answer latency? |
| Muse and Nano generation | Beat the matched plain path where drafting is profitable. On low-yield prose measure any loss to probing. | Can adaptive verification approach the best fixed choice on held-out code and prose while reducing total wall time on mixed chats? |
| Auto-MTP for secondary models | Demonstrate actual safe adaptive choices and re-entry without a model reload where supported. | Stop after the eligibility and regression checks. |

The stretch figures are planning examples. Use matched controls for acceptance. In particular, keep the user's 30 tok/s Muse observation attached to its original task until the output type and settings are known.

## 35.0 · Establish the reference before touching the model graph

1. Reproduce the [revised Test34 identity](TEST34_STUDIO.md) and [source chain](../research/test34/stage.py). Record the real Studio executable and backend, embedded or external draft selection, engine and model identities, target and draft KV, occupied context, batch, physical batch, number of slots and sampling. Keep the original engine selectable. No user-side build or scripts.
2. Keep the two Vulkan controls separate. Match Studio's actual Muse target and assistant against the [pair inventory](HIP_ENGINE_REVIEW.md). Compare stock plain and DFlash-2 on the same pair. Record the effective block and draft source. The reported 380/30 tok/s is a reference point until a matched run exists. For Nano, repeat stock and revised Test34 on identical prompt IDs at the same depth and settings.
3. Try the unchanged HIP path in ascending order for Muse. Load target only without projector, compare tokenization and a short greedy answer, then load the identified companion with a single text slot. Inspect the resolved method, selector, target taps and real proposals. Distinguish parse, unsupported option, load, allocation, first forward, template, draft injection, selector and verify failures. A successful load alone does not qualify drafting.
4. Save aggregate test facts only. Keep prompt fixtures synthetic and reproducible. If the installed pair or matching device evidence is missing, mark that cell BLOCKED or NOT_RUN. Do not silently substitute a different profile.

## 35.1 · Trace the critical path

Extend the checked stage over Test34. Attest every input and output, including any previously untouched model, GGML or server file. Reuse existing request, graph and timer records when they answer the question. New numeric fields should form a versioned, bounded diagnostic record. No prompts, token streams, local paths or unredacted identifiers.

| Boundary | Record | Diagnostic purpose |
| --- | --- | --- |
| Start and eligibility | Model family, actual tensor types, head, resolved method list before and after normalization, owner count, explicit switches, capabilities, effective sampler and reason codes | Separate eligibility from actual use and incompatible combinations. |
| Prompt | Requested, evaluated, reused and media rows, prefix depth, maximum allocation, cold/warm status, batch sizes, target-only kernels, draft context injection and first visible answer | Separate real prompt speed from cache hits, media encoding and template changes. |
| Round | Requested max/min, table, remaining tokens and context, state cap, proposed, selected, executed and accepted counts, anchor, committed outputs, replay, stop reason | Explain every cap and partial round. Count physical rows independently of useful proposals. |
| Device | GPU timestamps around sampled non-overlapping phases, kernel and backend, shape, dtype, graph capture/hits, host copy bytes, stream waits, clocks, power mode, WDDM budget and peak | Identify work, launch gaps, memory pressure and fallbacks. Attribute overlapping intervals only once. |
| End | Request wall time, first stream and visible token times, reasoning/answer counts, timeouts, resets, fallback and resume | Compare complete tasks at equal quality. |

Use buffered HIP events or a development trace with sampling off by default. Correlate with host intervals. A wait can charge earlier queued work. Do not add a synchronization to every layer. Measure tracing overhead against an uninstrumented control. Re-run every candidate with tracing off. Keep a no-feature build and the revised Test34 archive as independent controls.

## 35.2 · Auto-MTP and the projector limit

**Fix eligibility before performance tuning.** Test34 observed Nano with a single active MTP implementation and a stricter configuration check returning false. At requested four and five the effective capacity was three. These are separate questions. The earlier Flash-Next sample at maximum four also missed the short controller. Determine the actual enum list and the origin of each limit.

1. In the server admission path and [Auto28 policy](../research/test28_auto/policy.inc), resolve the real owner. Remove only a proven inert leading NONE followed by a single requested MTP type. Require a matching initialized head. Preserve off, explicit fixed mode, incompatible choices, real mixtures, unknown modes, grammar, sampler and fixed-seed behavior.
2. Intersect the configured maximum, runtime override, slot table, remaining output and context, state capacity and family qualification. Keep a positive minimum. If the range is empty, explain the supported fallback. At one depth use a fixed path. At two or three use short Auto even when the requested ceiling is larger and the effective ceiling is three. Never index a short table with a larger value. Log eligibility, chosen depth and actual execution separately.
3. For Nano, keep four and five experimental until the sampler, table, direct rollback, shape and rejection tests pass on device. State capacity alone cannot establish execution. At depth three expect ten physical GDP planes, at five expect sixteen. Verify actual proposals and each retained length. Never raise an explicit limit.
4. Test embedded Qwen4 and Nano, plus the matching external Flash-Next MTP head. Preserve Auto when requested wherever safe. **No unconditional disable for a loaded projector.** Flash-Next already allowed adaptation in 28/28 measured requests including four processing images. The 39.45 and 36.53 tok/s sessions differed in history and work. A projector penalty has not been isolated.
5. For the two secondary models use the existing media indicators, retained prefix and actual chunk evaluation. If clean text is rejected only because a projector is loaded, split a local eligibility check and test it. Keep working image behavior. If a new image or replay leaves draft state uncertain, suppress proposals only while necessary, invalidate pending rows and resume after verified alignment. Test text → image → text, cache restore, cancellation and clean chat. Stop if this requires a new cache, projector implementation or image graph. Keep the safe existing path and record the reason.

No change to the actual media encoder is needed for this scope. The Nano projector guard and Muse 1.5 vision format require separate proof. Neither blocks text qualification.

## 35.N · Nano prefill, then useful speculation

**First baseline.** Repeat 2,048 / 2,048 with MTP off, Q8_0 target KV and no projector. Compare 2,048 / 512 and 2,048 / 1,024 to isolate batch effects. After a stable baseline, change logical batch to 4,096 while holding physical at 2,048, then try 4,096 / 4,096. Record peak memory, launch parameters and actual graph dispatch. Stop escalating on error. Keep the two [Test33 Sgemm failures](TEST33_RESULTS.md) at physical 8,192 as a separate guarded diagnostic. Capture the first failing call, dimensions, leading dimensions, offsets, types and backend. Keep the smaller verified path available.

Profile short prompts and 2,048 new rows at multiple depths, then reproduce the 25,274-token cold case. Select the first change from the [ranked experiments](TEST35_CANDIDATES.md). Prefer a local fix in `build_gdp`, `build_moe` or `build_mqa` when possible. Keep the [compact F16 guard](TEST34.md) and test the previously divergent Q8_0 continuation. Do not relax masks, reorder top-k ties or silently shorten context.

Measure plain, fixed 1/2/3 and short Auto on identical tasks. The observed 26.51 tok/s at max two and 27.64 plain occurred on different runs. Neither establishes the value of MTP. Measure draft catch-up, verification, rollback, output transfer and synchronization on both predictable and low-acceptance replies. Test widths four and five only after 35.2. Preserve convolution history and all three GDP steps at each commit boundary.

## 35.G · Muse compatibility ladder

| Step | Evidence before progressing | Failure response |
| --- | --- | --- |
| G1 · Target | Actual GPU execution, template and special IDs match the reference, normalized Q/K, local/global masks, local RoPE, gate, final scaling and stop markers pass. | Reduce to the first mismatching layer or request. Patch only the confirmed gap in the pinned fork. |
| G2 · Assistant | Exact pair identities, compatible vocabulary, mask, raw embedding, output head, five layer inputs, complete selector tensors and block metadata. Negative tests for wrong 1.0, family, dimensions and missing file. | Refuse incompatible explicit drafting with a clear reason. Leave the plain mode available. |
| G3 · Reference block | Single slot, greedy, full 16 positions when legal. Compare taps, injected K/V, positions, convolution boundaries, scores, top-16 candidates and selected chain. No adaptive truncation. | Fix the first divergent state. Keep target-only as the oracle. |
| G4 · Verification | Force rejection at every prefix, full accept, EOS, short output, cancel, restart, restore and partial cache reuse. Check local and global target KV, draft ring, anchor and sampler. | Drop speculative suffixes from every affected buffer. Restore or recompute from the last confirmed state. |
| G5 · Studio | Plain vs fixed DFlash-2 at matched sampling, assistant off/on, multi-turn, tool schema, reasoning modes and visible answer. Log whether Studio forwards the usable type and sidecar. | Keep unqualified modes explicit. Do not change the sampler to obtain acceptance. |

Test at 2,047 / 2,048 / 2,049 positions, a full block across the boundary, a second wrap, an empty prefix and partial final microbatches. Fill unused and rejected cells with distinct synthetic values. Confirm that they do not influence visible logits. Verify restore with a suffix different from the one originally rejected. Ensure the text-only profile rejects unsupported image requests before consuming image markers.

For prefill, compare target alone, target with feature extraction, full assistant context injection, and normal decoding. These internal controls determine whether to prioritize dense matrix kernels, copy reduction or draft state work. They must never expose an uninitialized assistant to a real request.

## 35.V · Adaptive verification for Muse

Use the [GGUF prefix policy](https://github.com/mecattaf/muse-glimmer-gufo-extension/blob/0d2c869a340f5b42c1cb808a8da3defaa659b69a/src/muse_glimmer/draft/verification.hpp) as a testable starting point and the [measured change in forward costs](https://github.com/franzmoca/muse-glimmer-gufo-extension/blob/ba4ba6727473771e0e7956dd0dfa69ec6d1c5caf/docs/models/muse-glimmer-1.5-30b/EXPERIMENTS.md) as a warning against hard-coded timings. Reuse the [rate estimator](../research/test30_rate/rate.inc) concept from Auto-MTP. Keep model-specific state, legal actions and verification contracts separate.

### Measure two different sweeps

- With the assistant input budget fixed at 15 proposals plus anchor, force target prefix lengths from 1 through 15 on a replay fixture. Include plain target and a single target row. Profile the actual physical launch including padding. Repeat for 2K and 32K occupied depth, then the representative long context. Concentrate repeats around 7, 8, 9 and 10 physical rows.
- Separately measure user-configured draft budgets 3, 4, 6, 7, 8, 11 and 15 with their own full blocks and a target-only control. Compare on matched inputs. These are different assistant computations. Never use a short draft as a substitute for an equivalently short verification prefix. Include short tails where context or budget limits the call.

### Decide before drafting and after selection

For a nonterminal linear round let `p_i` be the conditional probability of acceptance at position i given that it was reached. Estimate survival as the product through i. When one anchor is guaranteed, expected committed tokens for a prefix k are `1 + sum(survival_i, i=1..k)`. Use observed counts for terminal cases. Correct for censoring. An unvisited position is unknown.

- **Before drafting**, compare expected time per committed token with plain target time. Include draft, host transfer, verification, sampling, restore and next-round catch-up without double counting. Keep a plain option where the minimum allows it and state can be resumed. Re-probe after a bounded pause or changed conditions.
- **After selection**, use the observed selector confidence to predict prefix survival, calibrated against actually reached positions. The top-16 softmax needs calibration against accepted prefixes. For a first estimate of the marginal decision, minimize `future_cost_ms(k) − baseline_ms_per_token × expected_commits(k)` over legal prefixes. The cost already paid for this draft cancels in that comparison. Validate choices against total elapsed time including drafting. Test remaining-budget and EOS tails separately. Preserve the target sampler and verified output.
- **Learn cautiously.** Start in observation mode. Record the counterfactual choice, then evaluate it live in a separate run. Keep timing by backend, graph revision, pair, width, context band, KV layout and sampler. Keep acceptance history request-local initially. Discount sparse observations, make a small number of probes and require a margin over noise before switching. Invalidate costs on driver, kernel or layout changes. Never train on replay or borrow a copy lookup as a neural success.

For scale, the packed reference reports 66.9 ms for one target row at depth 2K, 70.4 ms for sixteen and 11.4 ms for drafting. Ignoring all other costs, that implies a break-even near 1.22 committed tokens per round. It does **not** set a Rulith threshold. At a hypothetical 100 ms whole round, beating 30 tok/s requires more than three committed tokens on average. A wider prefix can improve acceptance yet lose wall time. Compare best fixed, plain and adaptive on held-out tasks.

## 35.K and 35.R · Shipping gates

- Rank work by measured contribution to the user's wall time. For a fraction f of the interval accelerated by a factor s, the upper estimate is `1 / (1 - f + f / s)`. A 2× improvement in a 10% phase yields only about 5.3% overall. Do not combine independent benchmark peaks.
- Preserve the [benchmark protocol](BENCHMARK_PROTOCOL.md). Use one slot, identical model and head, driver, KV, prompt IDs, sampling, reasoning, context, effective batch and output cap. Separate a warm model with a fresh prompt from a cold process and a reused prefix. Warm up, alternate A/B and B/A, repeat key cells at least three times and report median, range and matched differences. Repeat noisy results before promotion.
- Test short prose, explanation, code, JSON/tools, faithful edits and long-document retrieval. Run normal sampling separately from greedy and fixed-seed controls. Check the last requested fact and output correctness. Report EOS, errors, truncation and answer length. Explicitly separate timing of reasoning and visible tokens. Use 512 / 2K / 8K new rows, 16K / 32K occupied depth, the Nano 25K cold case, then 64K / 128K and the existing 200K protocol where supported. Do not equate configured context with occupied depth.
- Follow the same timing convention within a result set. Report fresh rows / prompt seconds, `(generated − 1) / timed decode seconds` for compatible Studio records, TTFT, time to first visible answer, total wall time, actual width distributions, accepted/attempted, committed tokens per round, memory and failure counts. Aggregate by summing counts and durations. Keep engine probes separate from served results.
- For control-only and state changes require identical greedy output against the same target path and exact continuation after rollback. For new numerical kernels check per-layer differences, logits, near ties, KL/perplexity and held-out task quality against the unchanged path. Establish tolerances from the reference and document them before enabling a candidate. Preserve seeded determinism where promised. For stochastic paths test the target distribution, grammar and RNG restore. No unexplained divergence, invalid state, hidden CPU fallback or new launch error is acceptable.
- Promote a speed change only if its matched gain exceeds observed variation on the intended workload and total time or first-answer latency improves without unexplained regression on controls. Reliability and eligibility fixes may pass independently of a throughput gain. Leave conditional kernels off when evidence is insufficient.
- Test34 reused four GGML DLLs. A GGML/HIP kernel change requires a new matching native backend build and manifest. Check that the actual binary contains and dispatches the change. Verify imports, runtime dependency closure, DLL and kernel package identity, source attestations and notices. No mixing ABI-incompatible payloads. Validate one complete ZIP with `hip/` and sibling `.kpack/`, fresh extraction, Studio selection and rollback. No extra setup for the operator.

Record evidence separately for source, host replay, packaged CPU, Windows export, real GPU dispatch, Studio compatibility, quality and speed in [STATUS](STATUS.md). Use the current [build evidence](TEST35.md) to distinguish synthetic checks from open device measurements.
