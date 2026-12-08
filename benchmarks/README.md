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
