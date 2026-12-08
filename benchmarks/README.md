# Direct server benchmark (P1 diagnostic, not final acceptance)

Use a separate local llama-server instance, one slot, 262144 context, same Q8_0 GGUF shards and known loader flags. Keep the existing Unsloth setup untouched. Run a public/non-private code and prose corpus long enough to supply 200000 real tokens. No repeated filler. The script tokenizes once, constructs exact token-ID prompts, and compares server-reported prompt length and cold prefill counters. It fails on cache reuse, truncation or incomplete generation. Each measured request uses a fixed 512-token greedy continuation, explicit ignore_eos and no cache reuse. Warmup is excluded from summary. This is diagnostic only; not a chat/template or sampling quality test.

Example after starting a dedicated server on loopback:
```powershell
python benchmarks/direct_bench.py --corpus corpus.txt --out local-evidence/q8-off.json --label baseline --model-identity Q8-shard-hash-manifest --engine-identity engine-hash --mtp off
```
Create local-evidence first; use actual hash identifiers, not placeholders. Repeat with separately restarted server and explicitly verified MTP modes, same corpus/settings. Never run against a productive Unsloth slot. Compare prompt hashes, model identity, effective server settings, and output hashes for greedy equivalence. MTP mode and identities are declared by operator, not inferred; verify against startup logs. Do not publish private corpus or raw logs. Script does not persist prompt or response text, but hashes and declared labels may still be sensitive. No TTFT or fine-grained GPU profiling yet. Timeout is per HTTP request/socket operation, not a hard total runtime. If API contract differs, fail rather than assume.

Unit tests: `python -m unittest discover -s benchmarks -p "test_*.py" -v`. These validate the client-side measurement contract only, not the actual server.

Primary model repository: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/Q8_0 ; Q8 sidecar: https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/MTP . Model files and head revisions/hashes must be independently pinned; existence of sidecar does not prove compatibility or active use.
