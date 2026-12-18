# Test34 · Nano HIP

19 December 2026 · [Studio guide](TEST34_STUDIO.md) · [Evidence and chronology](STATUS.md) · [Source delta](../research/test34/nano.patch) · [Next experiments](TEST35_CANDIDATES.md)

## Objective

Reduce prompt and speculative decoding costs for Mistral 5 Nano Preview (NemoChonk 95B-A7B) on a Windows Radeon 8060S. Keep the existing model, tokenizer, target sampler, configured context and cache types. Keep Flash-Next and Qwen4 Q8_0 as controls in the same engine. No separate Q4 optimization track. The DeepSeek payload remains frozen.

The [Test33 baseline](TEST33_STUDIO.md) established a synthetic CPU check. The observed 29.30 tok/s generation and 603.12 tok/s cold prefill at 21,225 tokens were from [stock Vulkan](MISTRAL_NANO.md) with no generated drafts in those server logs. There is no matched Test33 HIP timing in this evidence. Compare both builds at the same occupied context before attributing a speedup.

## Design decisions

| Reference | What changed here | Boundaries |
| --- | --- | --- |
| [Project Maya v1.2.24](https://github.com/mw00/project-maya/releases/tag/v1.2.24) addresses draft catch-up and measures the cost of increasing draft length | For zero-output embedded NextN batches, populate attention K/V and normalized index keys. Skip the query, scoring, attention read, routed and shared FFNs. Preserve hidden state carry and the empty output contract. | Rulith already has a similar cache-only path in Qwen4. This implementation uses Nano's projections and rotations. Draft steps that request logits still execute the head. |
| [Crucible Nano design](https://github.com/jaedync/crucible-strix-halo/blob/main/docs/NEMOCHONK_DESIGN.md) retains selected positions, rollback state and bounded draft windows | Keep the exact top-k indices, gather each query's original causal mask and selected F16 K/V cells for small batches. Extend Nano single-slot rollback capacity to five tokens. | Linear drafting. No branching, lossy repacking, alternate sampler or external weights. |
| [Rulith Qwen4 graph](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/src/models/qwen4exp.cpp) separates small and large attention calls | Split Nano index scoring and attention along the prompt query axis. Keep the matrix projections and cache writes full-width. Merge completed blocks in input order. | Do not shorten context or reuse a selection across positions. |
| [Rulith HIP GDN](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/ggml/src/ggml-cuda/gated_delta_net.cu) already has chunked WY and snapshot kernels | Retain those binaries. Record graph placement, draft processing times and round rates. | Graph admission does not prove execution of a specific kernel. Inspect backend markers and, when available, device traces. |

No Crucible or Project Maya source, binaries or weights have been copied. The design references inform independent changes in the pinned Rulith engine. Existing notices, including the Test33 llama.cpp graph attribution, stay in the archive.

## Large prompts

For a single sequence with an indexer selection, plan about 64 million float scores per strip with at most 32 strips. The planner uses actual cache cells, including padding. For 8,192 query rows and 131,072 cache cells an unsplit F32 score tensor is 4 GiB. One 512-row strip is 256 MiB. This calculation describes a single tensor. Peak allocation also includes the base attention mask, projections, intermediates, cache and allocator behavior. The 32-strip limit can exceed the nominal budget. At 8,192 by 8,192 the operation stays whole. The separate Test33 physical batch limiter remains opt-in.

## Decode and verification

For one to six queries and Flash Attention, use compact attention when K and V are F16, there is one KV head, and the cache covers at least twice the selected width and at least one width per query. Retain the query's actual visibility even if top-k includes masked rows. Materialized gathers use standard GGML operations. The optional direct HIP gather requires a supported device, offloaded attention, 256-wide heads and a selection aligned to 256. Leave this experimental path off until GPU parity is established.

**Q8_0 KV keeps native attention.** In [the first paired run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408351470) the Q8_0 continuation differed. The [isolation run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408483761) matched the reference with strips alone and diverged when gathering was enabled, both with and without strips. The initial gather materialized selected rows through F32 and the generic attention path could cast them to F16. The exact numerical cause remains unconfirmed. Both compact variants now require F16 caches. This restriction is on KV storage, independent of the model's weight quantization. No automatic KV conversion occurs. Check each graph independently. A Q8_0 target can coexist with an F16 NextN head. The draft K and V defaults are both F16 and have their own options (-ctkd and -ctvd). Prefill strips, catch-up and rollback remain available with Q8_0.

## Adaptive depth

- Maximum 1 stays a fixed control. Maximum 2 or 3 uses the Test33 adaptive path, including the existing sampled lookup and proposal guards.
- Maximum 4 or 5 opts into a separate single-slot Nano decision using the existing server timer. It requires the recognized target, embedded head, MTP alone, GPU placement requested, active profile, no projector or synthetic mode, minimum 0 or 1, and direct rollback covering the maximum. The controller respects remaining space, table and user caps. An explicit sampled seed prevents timing-based changes. Explicitly disabled adaptation stays disabled.
- A round starts before drafting and ends after verification. Learn from complete generation-only rounds with the expected number of rows. Exclude warm-up after changes of shape, replay and stalls. Compare emitted tokens per measured time. Require two samples per width, use the existing stale-probe schedule and switch a measured winner only for more than 3% gain. Reset on a new task, context band or sampling mode. The wide controller never indexes the three-position lookup, sampler fitting or reach tables. Comparing caps 3 and 5 changes more than depth.
- Nano has three recurrent updates per token. The live state plus up to five rollback boundaries require 16 physical planes at maximum 5, compared with 10 at maximum 3. Expect higher memory use. Disabling rollback, using multiple slots or requesting more than five falls back to checkpoints. Skip redundant sampler copies only under the existing partial-rollback and replay checks. Fetch the draft hidden row only for a continuing step.
- Tree verification would require retaining independent GDP, convolution, index and token histories. See the [Test35 plan](TEST35_CANDIDATES.md).

## Reproducibility

The [native workflow](../.github/workflows/test34.yml) uses the [source lock](../source-lock.json). It stages Test33 and verifies its recorded input hash set, applies the Test34 delta to five sources and adds two copies of one header. It checks both SHA-256 values of the parent ZIP, all 586 parent payloads, imports, launcher behavior and the new inventory. It reuses the four Test33 GGML DLLs. The rebuilt model, common and server libraries plus the guide are required to change. The rebuilt mtmd library may change. Test33's manifest and Test34's source record are added. Keep both inner and outer artifacts while available. A rebuild requires access to the pinned upstream SDK and parent artifact.

The packaged [CPU tests](../verification/test34/verify.py) use deterministic generated F32 weights. They deliberately reduce the score budget for small graphs. The [controller replay](../verification/test34/replay.py) compiles the timer and chooser from the actual staged server against simulated costs. [First 8060S runs](TEST34_RESULTS.md) confirmed adaptation at maximum 2. At 4 and 5 the active implementation was pure MTP, but the configuration check rejected wide admission. Quality and throughput qualification remain open.

In the [revised Windows export](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012) the static HIP audit covered 23 x64 PE files and 4,269 local import symbols. Dynamic loading was only partially tested. Validate driver-dependent paths on the 8060S. See the [package hashes](TEST34_STUDIO.md) and [paired results](STATUS.md).
