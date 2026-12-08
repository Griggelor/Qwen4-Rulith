# Direct server benchmark (P1 diagnostic, not final acceptance)

Use a separate local llama-server instance, one slot, 262144 context, same Q8_0 GGUF shards and known loader flags. Keep the existing Unsloth setup untouched. Run a public/non-private code and prose corpus long enough to supply 200000 real tokens. No repeated filler. The script tokenizes once, constructs exact token-ID prompts, and compares server-reported prompt length and cold prefill counters. It fails on cache reuse, truncation or incomplete generation. Each measured request uses a fixed 512-token greedy continuation, explicit ignore_eos and no cache reuse. Warmup is excluded from summary. This is diagnostic only; not a chat/template or sampling quality test.

Example after starting a dedicated server on loopback:
```powershell
python benchmarks/direct_bench.py --corpus corpus.txt --out local-evidence/q8-off.json --label baseline --model-identity Q8-shard-hash-manifest --engine-identity engine-hash --mtp off
```
Create local-evidence first; use actual hash identifiers, not placeholders. Repeat with separately restarted server and explicitly verified MTP modes, same corpus/settings. Never run against a productive Unsloth slot. Compare prompt hashes, model identity, effective server settings, and output hashes for greedy equivalence. MTP mode and identities are declared by operator, not inferred; verify against startup logs. Do not publish private corpus or raw logs. Script does not persist prompt or response text, but hashes and declared labels may still be sensitive. No TTFT or fine-grained GPU profiling yet. Timeout is per HTTP request/socket operation, not a hard total runtime. If API contract differs, fail rather than assume.

Unit tests: `python -m unittest discover -s benchmarks -p "test_*.py" -v`. These validate the client-side measurement contract only, not the actual server.

Primary model repository: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/Q8_0 ; Q8 sidecar: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/MTP . Model files and head revisions/hashes must be independently pinned; existence of sidecar does not prove compatibility or active use.

## Active MTP evidence (schema 2)

Pinned server-common.cpp server_slot_stats::to_json emits draft_n and draft_n_accepted only when draft tokens were generated. The client now validates these counters: MTP-on without both counters fails, declared off with counters fails, accepted must be within generated. Reports weighted acceptance (total accepted / total drafted, excluding warmup), aggregate net decode t/s and median/spread. Absence of counters in an MTP-off run means no draft counters reported, not proof about an arbitrary older engine's implementation. A draft count alone cannot identify the head, confirm fixed cap, or prove adaptive scheduling. Check startup and effective configuration. For a first existing-engine baseline, use --contexts 8192 200000 --mtp off, then restart a dedicated instance with fixed1 and fixed2 after checking the actual supported flags. Same Q8 shards, corpus, cache and loader settings; 262144 window and one slot. Never use productive Unsloth server.

## Dedicated local Q8 matrix runner

Python 3.11+, no compiler/SDK; existing pinned-compatible server and explicitly verified local Q8 GGUF shards and MTP sidecar. Stop the productive model/server first to avoid sharing UMA/VRAM; this script never stops another process. Run on a free loopback port. Existing binaries and model files remain untouched. The example uses native Windows paths as placeholders, not actual user paths:

    python benchmarks/run_matrix.py --server "C:\backend\llama-server.exe" --model "C:\models\Qwen4-Q8_0-00001-of-00002.gguf" --head "C:\models\compatible-mtp.gguf" --corpus "C:\test\corpus.txt" --out local-evidence/baseline

The pinned CLI contract explicitly sets one slot, 262144 window, all GPU layers, Q8 target KV, F16 draft KV, flash attention, none/on-direct loader, no context shift, no web UI, 2048/2048 default batch/ubatch (override explicitly if appropriate), greedy raw-completion requests. MTP cap 1 or 2, min 0 and probability threshold 0, not guaranteed fixed realized length; verifies draft counters. Schema 2 launch profile restores all 24 HIP and 14 QSA launcher gates from pinned Rulith v0.9.0 (MTP-only gates omitted with MTP off), explicitly disables decode Q6K twins, sets QSA strip 512, threads 16, polling 0, fit off and checkpoint/cache defaults. Clears inherited LLAMA_/GGML_/STRIX_/Q4R_TRACE_ overrides before restoring the declared profile. This is a controlled raw-completion profile, not a reconstruction of the user's productive settings; review actual startup logs, GPU assignment and offloading. Older installed revisions may reject the pinned flags. No silent fallback. It hashes all nine engine files, GGUF shards, head and corpus, starts separate server for each mode, waits for health, runs the benchmark, records partial matrix state and terminates only its child process. Raw *.private.log files stay local. The port check cannot prevent another process binding in the short interval before server startup; reserve the port and do not start other instances during the run. No automatic Unsloth changes.

First smoke: --modes off --contexts 8192 --repeats 1 --output-tokens 64 (new output directory). Then baseline 8K/200K off/fixed1/fixed2 with default 512 tokens and 3 measured repeats. Profiling run separately with --profile --contexts 200000 (or 8192). The warmup also appears in the logs. Client success is not a GPU correctness or release PASS. Review engine log, model/head hashes and actual effective flags.

Optional explicit experiments, after baseline and correctness review:
- --phase no-gather : disable Decode-Gather only, against baseline.
- --phase no-mtp-qsa --modes fixed1 fixed2 : disable MTP QSA and its dependent IndexShare, against baseline.
- --phase no-indexshare --modes fixed1 fixed2 : disable IndexShare only, against baseline.
- --phase mtp-min1-no-share --modes fixed1 fixed2 : compare against no-indexshare, changing only MTP QSA threshold 128 to 1.
Use distinct output dirs and same configuration/inputs. IndexShare uses approximate draft selection; target verification and greedy equivalence still required. Do not combine experiments until independent evidence. These switches exist in pinned source; no claim that any are faster, effective in older binaries, or correctness-approved. Do not compare profile t/s with unprofiled throughput.

Fixture tests exercise command generation, env isolation, shard identity and profiling controls; no real server execution in CI.

## Compare completed matrices

    python benchmarks/compare_matrix.py --a local-evidence/baseline --b local-evidence/no-gather --mode-a fixed1 --mode-b fixed1 --out local-evidence/no-gather-vs-base.json

Same tool compares baseline off/fixed1/fixed2 within one matrix (set a and b to the same directory). Rejects incomplete runs, profiling, changed input/report hashes, context/output/sampling differences and unexpected engine changes (explicit --allow-engine-change only for an intentional engine A/B). Requires identical head identity even in off runs; supply the same head path for comparable runs. Reports median/min/max t/s, prefill, request time, weighted draft acceptance and output hash agreement, not a release decision. A greedy mismatch flags review, not proof of a specific bug. Check effective settings in private logs and thermal/load drift separately. Never compare a profile run to an ordinary benchmark.

## Cache correctness smoke (dedicated server)

Run after basic cold generation, with the same verified single-slot server settings. It sends six sequential raw-completion requests to slot 0, testing identical prompt, append, and an interior token edit, each compared with a cold reference. Use a disposable loopback test server; the test changes its in-memory slot state. Do not use productive Unsloth or another live conversation. It does not launch a server or write model/backend files.

    python benchmarks/cache_smoke.py --dedicated-server --url http://127.0.0.1:19081 --corpus "C:\test\corpus.txt" --context 8192 --mtp off --engine-identity ENGINE_ID --model-identity MODEL_ID --out local-evidence/cache-8k-off.json

Repeat at 200000 tokens, then fixed1/fixed2 with explicitly configured compatible MTP. Use new output paths. Requests set n_cache_reuse=0 (no shifted matching chunks) and alternate cache_prompt. The pinned server may restore a checkpoint earlier than the unchanged prefix or fully reprocess it; that is not stale reuse. The client rejects cached counts beyond the known unchanged prefix (including any matching previously generated output for append), truncated/incorrect token counts and invalid timings. It reports token hashes and observed cached/processed counts only. Matching greedy output is limited evidence; legitimate fallback is flagged separately. Exit 2 on output divergence with report, invalid responses raise an error. This does not establish exact logits, KV tensors, MTP rollback equivalence, Unsloth compaction behavior, or multi-hour stability. No raw tokens or prompts are saved.

## Launcher provenance and schema change

Source: [pinned Rulith manager.py](https://github.com/rulith-dev/rulith-inference/blob/d878c07985f02e554767f16305b27e32f7e2035a/tools/manager.py#L38-L78), profile defaults at lines 882–898, runtime_environment and argv at 1728–1860. Earlier schema-1 matrix omitted most launch gates; do not compare it as an equivalent baseline. The schema-2 comparator checks profile identifier and declared controls against the expected phase. This still does not prove that the loaded engine honors every gate. The original Rulith manager is MIT; this runner only mirrors configuration values and does not import it. No change to model precision or model/engine files. The official upstream short-context measurements use Q4_K_M, not our Q8_0 and not 200K. They are not our benchmark evidence.
