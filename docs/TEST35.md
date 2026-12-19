# Test35 · Nano and Muse Glimmer 1.5 on Windows HIP

19 December 2026 · [Studio guide in German](TEST35_STUDIO.md) · [Experimental ZIP](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796) · [Build job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260) · [Plan and acceptance criteria](TEST35_PLAN.md) · [Status](STATUS.md)

This is the first device candidate. The engine includes two guarded final-block changes, an admission fix for short Auto-MTP, a Muse assistant check and diagnostics. The baseline, kernels and fallback routes stay available. See the [first 8060S results](TEST35_RESULTS.md) and [Test36 plan](TEST36_PLAN.md). Original Muse INT4 currently fails during vocabulary loading.

## Identity and reproduction

| Item | Exact value |
| --- | --- |
| Build source | [456b36115764ab6e5eb2b3d5f440772d4a496752](https://github.com/Griggelor/Qwen4-Rulith/commit/456b36115764ab6e5eb2b3d5f440772d4a496752) |
| GitHub artifact | [Test35-Studio-gfx1151.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50502375260/artifacts/17315602796), 259913702 bytes, expires 2027-01-18T15:13:06Z |
| Outer SHA-256 | `790b66ff60165b3b0875f7ea8355ae787f35e14f4f9ff337df8a85dc9c1dde32` |
| Inner archive | `Qwen4-Rulith_Portable_gfx1151_Test35-Studio.zip`, 259913494 bytes |
| Inner SHA-256 | `a5cdd9d7990b00ff256af1e8162e03886b9f4bf54443feb74ccc9ab8a2d7e617` |
| Input | Revised Test34, artifact [17277195672](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50408655012/artifacts/17277195672), inner SHA-256 `119a4cf1d1c07ab4e0e66aee0376a08956c04095c0d756a4afe4481825360533` |

The [workflow](../.github/workflows/test35.yml) checks out the [pinned Rulith engine and recipe](../source-lock.json), recreates earlier stages and applies the [nine-file Test35 change](../research/test35/stage.py). It hashes all prior attested sources plus the previously untouched Muse graph. Both Test34 ZIP digests and each of 588 prior payloads must match. The [builder](../research/test35/build.py) rebuilds the native server and model support, checks embedded markers and the portable dependencies, and reopens the ZIP to check all 590 payloads against the manifest. The new records are `licenses/test34-manifest.json` and `licenses/test35-source.json`. An independent download check verified the two archive hashes, all 590 payload hashes and all nine staged source hashes. The changed existing payloads are the server implementation, llama, llama-common, mtmd and START_HIER.txt. This keeps the GGML DLLs, kernel packages, launcher, frozen DeepSeek payload and notices intact. Reproduction requires the pinned inputs, including the time-limited parent artifact. No model files are included.

## What changes in the engine

| Path | Change in the [checked patch](../research/test35/engine.patch) | Critical limit |
| --- | --- | --- |
| Nano | Preserve attention, recurrent updates and cache writes. Gather only requested rows of the last block's residual streams, updates and normalized shortcut before its remaining row-wise mix and expert work. | Test34 Nano path, single sequence and slot, inference, at least 32 input rows, partial positive output set, and only if NextN allows early selection. Preserve the full trunk if the draft consumes every row. |
| Muse target | Gather attention result, gate input and residual together after the final attention and before projection. Preserve earlier hidden-state taps and all KV writes. | Single slot, inference with a positive partial output set. Only the tail of the final layer can benefit. No acceleration of all 52 layers is implied. |
| Muse assistant | Check the known 1.5 DFlash-2 layout, then retrieve the five target inputs through one batched getter on contiguous single-sequence text. Keep the existing chunked interleaving and injection. | The batched path requires token inputs, no embedding payload, sequence zero, one target sequence and a distinct draft context. The fallback reads layers individually. Loading and generation on the real pair are open. |
| Auto-MTP | Accept one initialized MTP owner for either `[MTP]` or `[NONE, MTP]`. The leading inactive default is allowed only in this form. Use the existing short controller by default for matched targets, subject to overrides. | The [short ceiling](../research/test35/auto35.h) is the minimum of 3, configured, initialized, runtime, slot table and remaining budget. Zero or one leaves nothing to adapt. Preserve the separate wide Nano admission path. |

Auto-MTP still needs a compatible target and head, GPU configuration, one slot, minimum 0 or 1 and no synthetic or dual route. Time-based decisions respect the request seed and sampler. The model check does not use a weight quantization label. Kernel eligibility and type checks remain in force. Qwen4 and Flash-Next already permit a compatible head with a loaded projector. This build leaves image handling and the existing per-request checks intact. No automatic suspension or recovery after image input is claimed. Nano retains its embedded-head and no-projector requirement.

The [Muse contract](../research/test35/muse35.h) targets a 52-layer, 6656-wide, 32/2-head model and a five-layer 6656-wide, 32/8-head assistant. It checks a noncausal 16-row block, selector top 16, mask ID 201818, taps 2/14/26/38/50 and 202048 tokens. Runtime also checks the anchor convention, convolution 2/16, rank 256, token text, attributes, BOS/EOS and end markers. These checks cover the identified Muse DFlash-2 path. They do not authenticate a particular file or identify every model revision. Use the [same pair as stock](HIP_ENGINE_REVIEW.md). If a real pair fails, capture the failing metadata and compare the pinned loader before changing the contract. The 16-row assistant block and the target verification cap are separate. No learned DFlash budget or change to the bidirectional block is active.

## Using the diagnostics

- `Q4R_GRAPH35` samples the first submissions per family, draft status and row range, then every 128th. Counts refer to marked graph nodes and their scheduled placement. The clocks measure host graph preparation, inputs and submission. A shape count on either side of eight rows does not identify a launched HIP kernel. `Q4R_CROP35` is a graph construction marker.
- `Q4R_PHASE35=1` is an optional developer probe on the first eligible target prefill per family and thread. It installs a temporary [scheduler callback](../research/test35/phase35.h) only when no external callback is active. Each fenced host interval includes intervening work through its terminating marker. Synchronization and fusion change during observation. Exclude these runs from throughput comparisons. Use a device timeline before selecting a HIP kernel.
- `Q4R_MUSE35` reports cumulative row, round and selection counts, plus host microseconds for fetch, gather, injection, draft and selection. Fetch timing covers the batched getter. On fallback the layer reads are part of gather. Compare their sum. Asynchronous work can shift between intervals. Snapshots appear early, every 64 rounds and on normal teardown. Offered tokens can be truncated downstream. Use served requests for acceptance and timing.
- The [local log reader](../verification/test35/summarize.py) accepts one server process per file. It emits allowlisted numeric summaries, separates new and reused prompts, weights decode by total timed tokens and seconds, counts malformed records and retains the last cumulative Muse snapshot. Sampled Auto histograms have bins 0–15 and an overflow bin. They cannot reconstruct a full session. DFlash block and selection histograms come from the normal teardown lines and can be empty after forced termination. The reader is for analysis only. Studio needs no scripts.
- For developer isolation set `Q4R_NANO_CROP35=0`, `Q4R_MUSE_CROP35=0` or `Q4R_MUSE35_FEATURE_BATCH=0` independently before startup. `Q4R_GRAPH35=0` and `Q4R_MUSE35_TRACE=0` disable the respective probes. `Q4R_EXPERIMENTAL_AUTO26=0` disables the timed policy. Use the previous binary for a clean historical reference.

## Evidence and open gates

| Check | Result | Coverage |
| --- | --- | --- |
| Stage and host replay | PASS | Exact local byte comparison of nine files, drift rejection, Windows staging, short bounds and admission, Muse shape checks and prior timer replay. Extended local policy and timer tests passed with AddressSanitizer and UndefinedBehaviorSanitizer, leak detection unavailable in this sandbox. |
| Windows package | PASS | Pinned toolchain, complete ZIP, changed-file allowlist, dependency checks and inventory verification. |
| Nano CPU HTTP | PASS | [Embedded-head smoke](../verification/test33/smoke.py) and [19 server configurations](../verification/test34/verify.py). Greedy output, cache continuation, rollback and mixed acceptance, including F16 and Q8_0 KV variants. The 19 runs comprise 17 standard configurations and two with the mixed-acceptance fixture. |
| Muse CPU HTTP | PASS | [Tiny synthetic F32 target](../verification/test35/muse_smoke.py), two 16-token greedy outputs per configuration with changed suffix, physical batches 128 and 32. The crop marker is required for enabled runs. Includes a diagnostic-on run. No assistant weights. Phase timing accuracy and Nano crop dispatch are outside these assertions. |
| Log analysis | PASS | Local regression tests and 29 historical Test34 requests reproduce [prior aggregate observations](TEST34_AUTO_ANALYSIS.md). No private data is included. |
| Nano Studio text on gfx1151 | PASS | Four completed responses, including two using short Auto-MTP. [Rates and limits](TEST35_RESULTS.md). |
| Muse INT4 target | FAIL | Unknown pre-tokenizer `inkling2` before tensor execution. The CPU fixture uses `llama`. |
| Muse DFlash-2 | BLOCKED | No valid G0 yet. |
| Controlled qualification | NOT_RUN | Paired timing, actual kernel selection, quantized parity, power, long-context rollback, image history and 200K qualification remain open. |

The initial ZIP combines independently switchable experiments to avoid extra Studio installations. The unchanged Muse device baseline and profiling-only comparison from the [plan](TEST35_PLAN.md) remain open. Obtain paired controls before attributing a speed change. Match model files, prompt reuse, output cap, sampling, cache type, occupied depth and power state. Compare at least three alternating pairs and check content and continuation. Resolve the target tokenizer and check token parity before testing assistant loading and metadata. If Nano remains prefill-bound, rank recurrent, expert and sparse-attention cost from measured time. The shared GGML rebuild and adaptive DFlash verification are conditional follow-ups. No new quantization, cross-chat storage or additional backend is required.
