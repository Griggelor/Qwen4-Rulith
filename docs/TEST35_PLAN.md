# Test35 · Nano prefill and adaptive drafting across turns

19 December 2026 · **Implementation plan only** · [Device analysis](TEST34_AUTO_ANALYSIS.md) · [Test34 rollback and operator guide](TEST34_STUDIO.md) · [Further experiments](TEST35_CANDIDATES.md)

## Product decision

When speculation is requested and a compatible embedded head or sidecar is present, enable adaptive depth by default wherever the execution path is qualified. Preserve the operator's off switch, explicit fixed mode, bounds, seed behavior and model settings. Keep the controller available even when it temporarily issues no proposals. Zero is a reversible action under a permitted minimum of zero. It must not bypass a positive minimum or quietly select another draft model. A cold comparison with speculation explicitly disabled remains separate because keeping a draft context current can itself cost time.

Use one Rulith engine and the existing Studio controls. Nano is the first performance target, Flash-Next is the first source of multi-turn evidence, and Qwen4 Q8_0 is the regression control. Keep optimizations independent of weight file names and quantization, subject to actual tensor guards. No separate Q4 or DeepSeek work. No model training, permanent user vocabulary or disk cache.

## Implementation order

| Order | Isolated change | First evidence needed | Revert independently if |
| --- | --- | --- | --- |
| 35.0 | Pin the verified Test34 package, instrument effective decisions and Nano device time | Reproduce present caps, graph paths and cold/warm measurements | Logging affects normal timing or emits user content |
| 35.1 | Restore adaptive coverage and add a measured zero-proposal option | Real Studio startup matrix, replayed chooser, forced draft rejection and re-entry | Overrides, sampling, cache state or resume differ |
| 35.2 | Carry suitable timing estimates across turns | Fewer repeated probes on short turns and faster time to complete a turn | A stale winner persists after workload changes |
| 35.3 | Add a bounded chat-local continuation index in observation mode, then run a live comparison | More useful matches than Test32 at the same width, with net time saved | A candidate crosses a boundary or added verification outweighs gains |
| 35.4 | Select one Nano prefill optimization from the device trace | Profile the slowest measured component, verify parity and full response time | Output, memory, stability or long-context behavior regresses |
| 35.5 | Integrate the passing parts and qualify one complete experimental Windows ZIP | Test34 control, individual toggles, combined run, import and package audit | A combined gain masks a broken fallback |

Start the Nano work in 35.0 as soon as the baseline is pinned. Its kernel decision depends on device evidence and can proceed independently of 35.2 and 35.3. Keep the existing Test34 candidate and previous version pins immutable. Do not mix all changes into the first measurement.

## 35.0 · Account for the actual decision

Stage checked changes over the pinned Test34 sources. Main touchpoints are the staged tools/server/server-context.cpp, common/speculative.cpp, common/sampling.cpp and the [Test34 delta](../research/test34/nano.patch). Keep a versioned change recipe, independent feature switches and a same-package baseline.

- Once per load, record bounded numeric enums for requested types, normalized types and active implementations, head kind, model family, declared and usable rollback, requested minimum / maximum, table cap, operator cap, sampler compatibility and denial reasons. Distinguish unset values from explicit overrides. Do not log paths or arbitrary environment strings.
- Per request record projector presence, retained media, newly evaluated media, effective cache reuse, source of the timing prior, reset reason, clock until first decision and measured phase costs. Separate prefill, token one, generation, cancellation and idle gaps. Keep counters for plain, neural and copy rounds by **actual width**, including lookups that override a planned probe. Record verification failures, replays, restored prefixes, cooldown and re-entry.
- Extend the local summarizer to handle one-row plain windows and reject generation windows exceeding the effective width plus one. Prefer explicit phase counters to inference from row counts. Separate estimated rates, choice transitions, executed rounds and accepted positions. Avoid treating the older Qwen-specific profile as the Auto28 verdict.
- No raw prompt, continuation, token ID, stable content hash, conversation key or user identity in diagnostics. Use aggregate counters only. Device tracing is opt-in. Repeat ordinary timings without barriers.

## 35.1 · Keep Auto-MTP eligible

### Normalize and bound before choosing

1. Reproduce the Studio invocation for embedded Nano, embedded Qwen4 and Flash-Next with its external head. [Auto28](../research/test28_auto/policy.inc) accepts maxima 2 and 3. [Test34](TEST34.md) adds a separate 4–5 gate for Nano. Nano showed pure=1 with mtp_only=0, whereas both new Flash-Next sessions normalized two entries to one. Verify the actual enum list. Normalize an inert leading NONE only when the exact remaining type is one explicit MTP owner. Preserve genuine mixed, synthetic, dual, incompatible, disabled and unknown configurations. Confirm one active implementation and correct model/head shape after initialization.
2. Compute the usable maximum from the configured limit, runtime override, sampled or greedy slot table, remaining output and context capacity, rollback or checkpoint safety, and the qualified family limit. Record each constraint separately. Auto admission and the capacity-three observation are independent. If the usable adaptive range ends at three, run the short adaptive controller even if the configured maximum is four or five. If only one proposal is legal, use the fixed control. Never consult a three-position array at a greater depth. Do not bypass an explicit cap to demonstrate a wide result.
3. For Nano, qualify four and five using actual device proposals, rejection at every boundary and correct state restoration. A reserved 16-plane rollback buffer does not prove width five executed. Until wider paths are qualified keep Flash-Next and Qwen4 on the short adaptive range. Preserve the existing head, file format, sampler and independent target/draft KV settings. Protect explicit user minima and deterministic sampled seeds. Preserve the current greedy rules. Multi-slot, incompatible grammar or unproven proposal paths keep their supported fallback.

### Projector and media policy

Separate model compatibility, loaded projector, current prompt media and actual media processing. The existing [Nano guard](../research/test33/q4r33.h) couples model compatibility to projector absence. Refactor it only behind replay and device checks. Keep the adapter present during image processing but exclude image prefill, synchronization and cache restoration from text timing estimates.

| State | Flash-Next / Qwen4 | Nano |
| --- | --- | --- |
| Text, no projector | Adapt when the normal head and sampler guards pass | Maintain embedded MTP path |
| Projector loaded, clean text | Keep adaptive decoding | Admit after text parity with loaded projector and clean state |
| Fresh image or newly processed media | Preserve supported adaptive text generation after encoding. Measure an optional plain control | Default to the proven safe path until media alignment and draft catch-up are verified |
| Text with retained image history | Reuse only compatible estimates. Keep adapting when state is aligned | Require proof of position and cache alignment before resuming |
| Cancellation, replay or uncertain state | Invalidate outstanding proposals. Re-establish a valid prefix before drafting | Same rule including GDP and convolution history |

Use server_tokens::find_next_media_chunk, the retained prefix after cache selection, and actual media processing events. The has_mtmd flag also describes capability. A reprocessed old image is not necessarily a new attachment. Preserve positional metadata and mask visibility. Do not force the block-key cache on invalid image positions. Measure matched workloads before changing Flash-Next's default. No reload should be necessary between safe turns.

### Plain mode as a measured choice

Compare wall time per committed token for widths 0 through the permitted maximum, including drafting, verification, sampling and cache maintenance. Current single-slot code starts at one, so depth zero requires explicit accounting and a valid one-row path. Keep a safe synchronized head when paused or account for rebuilding it before a probe. No stale hidden row, sampler distribution or pending proposal may survive the transition. Verify that resuming never loses the last target token.

Start with a small probe budget, a minimum dwell time, the existing 3% switching margin and periodic rechecks. When uncertainty is high, use a measured stable choice and bounded exploration. A move to zero keeps the optimizer active. If the user set a positive minimum, do not choose zero for throughput. Compare paused operation against a separately loaded plain run. The two can have different overhead.

## 35.2 · Learn across messages without training the model

Keep separate observations for cost and yield. The [existing estimator](../research/test30_rate/rate.inc) combines direct speed and conditional success. Retain the reached-position rule. Delay heavy weighting of the survival estimate until enough observations actually reach late positions. The first snapshots in these runs often had only two to five observations at position three. Shrink sparse estimates toward the compatible baseline. Do not treat an unvisited position as a rejection.

- Split the current reset into transient request state and bounded reusable priors. Always clear stale proposals, RNG references, task-local samples, timers and pending verification. Never reuse a previous user's vocabulary or learned acceptance across unrelated chats.
- Key cost estimates by process/model generation, head, backend, target/draft KV, context band, batch, slot count, sampler mode and media/cache route. Keep per-chat yield, match class and recent acceptance separate. Reset on incompatible changes. Decay old measurements and quickly re-probe if recent wall cost or acceptance changes. A recently good depth is a starting point, never a permanent winner.
- With validated continuity, start from a discounted prior and one short confirmation block. A proposed initial tuning point is four effective prior samples and a four-round confirmation. Compare against the current cold 2→3→1 schedule. Count real neural measurements only. If copy overrides a probe, neither train neural timing on it nor mark the neural probe complete. Keep an exploration budget for long replies, including the plain control where allowed.
- Replace a single fit flag with separate reasons for timing, lookup, grammar, sampler fitting, unsupported distributions, explicit scale and seed. [Test30](TEST32_PLAN.md) already contains optional proposal calibration. Keep it independent and disabled on unsupported paths. For a qualified path, test alternative proposal scales in observation mode before enabling changes. The verifier must receive the actual proposal law. Never tune target temperature or penalties implicitly.

## 35.3 · Temporary dictionary for one chat

**Useful unit:** an exact token sequence and one or more previously verified continuations. For example, after repeated occurrences of a project-specific identifier and parameter list, a matching prefix may predict the next subword or punctuation. A frequent word alone does not determine the next token. No change to tokenizer vocabulary or weights is needed.

### Ownership and lifetime

All 28 new Flash-Next requests had an empty conversation ID. A single slot can serve unrelated conversations. Start with a dictionary built from the full confirmed prompt visible to the current request, including previous messages. This works even without a stable ID. A shared prefix is evidence of content, not authority to access another session.

- First version can reconstruct the index per request. Existing measured searches are cheap. Reuse an incrementally extended index or chat-specific timing priors only with verified ownership, compatible model and exact committed prefix continuity. Require a trusted conversation/session binding for state beyond the submitted history. If unavailable, rebuild from the currently authorized prefix, keep only request-local personal observations and use conservative non-content defaults. Never key by slot alone.
- With a trusted binding, invalidate divergent suffixes on edits, re-generation, branch, context shift and restore. Rebuild if uncertain. Validate boundaries without persisting user data. On cancellation retain only the agreed visible prefix. Clear on chat end, model/head/tokenizer change, idle expiry or eviction. A provisional limit is 4 MiB per active chat with a 15-minute idle lifetime and a process budget. Keep it in RAM only. Do not serialize it into slot checkpoints, files or telemetry.
- Index committed text spans only. Never index rejected drafts, hidden state, speculative candidates or removed history. Do not create matches across media placeholders, special tokens, role boundaries or masked spans. Restrict shorter patterns to trustworthy text regions. If a boundary cannot be identified safely, fall back to the existing protected matcher or abstain.

### Candidate selection and verification

1. Preserve [Lookup32](../research/test32_adaptive/lookup.inc) as the baseline. Add a bounded shortlist of up to four continuations per confirmed prefix. First try exact contexts of 12 and 6 tokens, then test a three-token fallback only with repeated, consistent evidence. Check the original token span on every hit. Hash equality alone is insufficient. Prefer longer context, recent repeated completions and agreement between occurrences. Abstain on ambiguous short matches.
2. Retain the one-to-three-token copy limit at first. Clip at operator bounds, end-of-generation, media and the remaining budget. Rank by expected committed tokens divided by complete measured cost against neural MTP and plain. Track cost by width and confidence class. Penalize repeated rejection and apply cooldown. High acceptance alone is insufficient.
3. Select exactly one source before a draw. Reuse the native target draw-and-match path for deterministic copies, the normal verified neural path for MTP and the ordinary sampler for plain. Preserve grammar and penalties. No concatenated external n-gram proposer. Do not promote a candidate merely because it was in the dictionary.
4. In observation mode keep RNG and execution unchanged. Compare predictions against subsequently committed tokens without using future tokens at selection. Count new opportunities beyond Lookup32, conflicts, misses, memory, CPU time and coverage. Counterfactual matches cannot measure GPU savings. Run live, randomized paired trials only after verification. Expand width or prototype a tree only if simpler changes have positive measured value.

## 35.4 · Nano and Flash-Next device work

**Nano first.** Keep Q8_0 KV as a supported baseline. Compare the stable 2,048 / 2,048 result with repeated 4,096 / 2,048 and 4,096 / 4,096 runs, one change at a time. Record actual physical batch, reserved buffers, peak use, score strips, selected rows, launch failures and cold wall time. Hold prompt, output budget and power state constant. Stop escalating on failure. Identify the first failing call and its matrix dimensions, strides and types before changing launch policy. The 8,192 case remains a separate diagnostic.

- If GDP dominates, check actual WY path eligibility, update count, strides, temporary memory and snapshot load at each width. Compare state after forced rejection and restore.
- If projection or expert work dominates, measure grouped MXFP4 and shared projections, weight traffic and routing. Do not change weight precision or silently fall back to the CPU.
- If attention dominates, profile index scoring, top-k and mask materialization separately. Preserve causal visibility and per-query selection. Keep [native Q8_0 fallback](TEST34.md) until a new path passes the previously divergent Q8_0 continuation as well as forced rejection and real-device parity.
- If synchronization dominates, time GPU operations and the embedding handoff separately. Never add waits to the normal path. Report the NextN wait as a host observation unless device attribution is available.

**Flash-Next second.** Compare projector unloaded, loaded with clean text, image input, and cached image history on the same build. Match context length, slot, sampling and output budget. Instrument the QSA block-key cache, repeated positions, invalidations, rebuilds and actual kernel route. Compare fixed verified widths as well as Auto. Investigate reuse only when position and visibility semantics are preserved. Keep dense image handling and EXL3 loading intact.

## 35.5 · Acceptance and delivery

| Gate | Cases | Required evidence |
| --- | --- | --- |
| Policy replay | Maxima 1–5, positive minimum, runtime and table caps, invalid head, conflicting methods, fixed sampled seed, off, short tail | Actual width never exceeds legal bounds. Cold and warm starts converge under simulated changing costs. No input-order bias or unbounded probing. |
| Verifier and state | Zero proposals, width changes, copy → MTP → plain → MTP, every accepted prefix, all rejected, EOS, grammar, rollback and cancellation | Greedy reference tokens, sampled proposal accounting and distribution checks, correct RNG behavior where specified, no unverified output, valid GDP, convolution, index and draft state. |
| Isolation | Empty IDs, same slot reused, identical system prefix with two users, branch edit, truncation, expiry, checkpoint restore, tokenizer switch | No out-of-scope candidate, retained identifier or cross-chat statistic. Rebuild on uncertainty. Synthetic canary tokens never reappear in another history. |
| Media | Clean text → new image → text, cached image prefix, old image replay, clean new chat, aborted image | No match across media. Correct timing class, image quality, cancellation and safe automatic re-entry. No unconditional projector penalty. |
| Device | Nano at 25K and longer, Flash-Next EXL3 at 128–157K, Qwen4 Q8_0 control including the existing 200K protocol | Actual GPU dispatch and no silent changes to KV, context, sampling or backend. Preserve separate smoke and qualification labels. |
| Performance | Short and long replies, new prose, repeated identifiers, faithful edits, unrelated topic, image history | Alternate order, warm up, repeat at least three times per case and report median and spread. Separate cold prefill, time to first token, timed decode, total wall time, memory, first decision and completed work. |

Compare Test34, Test35 with features disabled, admission only, prior reuse only, dictionary baseline and extension, plus the combination. For the dictionary include explicit lookup-off, Test32 lookup and new lookup arms with the same depth policy. Use matched cold and reused prompts, short multi-turn sequences and at least one long response. For statistical comparisons avoid fixed sampled seeds that disable adaptation. Use deterministic mode separately for parity. A proposed promotion threshold is a repeatable gain beyond observed run-to-run variation with no unexplained regression on control workloads. A faster hit counter alone cannot pass.

Record PASS, FAIL, BLOCKED and NOT_RUN independently in [STATUS](STATUS.md). Host replay, paired packaged CPU, native Windows export and real 8060S testing are separate gates. Retain the component switches and verified rollback package. Keep private logs out of the repository. No Test35 engine work, build or validation has been performed by this planning update.
