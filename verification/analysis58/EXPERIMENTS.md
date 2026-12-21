# Test58 private device measurements

These are optional developer tools. Studio only needs the portable archive. Do not copy prompts, token streams, images, local paths or server logs into the repository. No model files are included.

## Reproduce the offline controls

```text
python verification/analysis58/report.py --test
python verification/analysis58/experiments.py --self-test
```

The first command verifies the log parser with synthetic records. The second runs a temporary loopback HTTP fixture, checks redaction, admission evidence and counters, and requires no engine. To inspect an existing private Studio log use `report.py` with that local file as its argument. Only whitelisted numeric counters and known decisions are retained. The parser covers single-slot runs, keeps process starts separate, replaces cumulative Muse snapshots by size class and separates cancellations, repetition limits and incomplete requests.

## Run a private comparison

The runner takes a command after `--` and starts a fresh local server for each variant and repetition. It supplies a new loopback port per process and disables proxies and redirects. Omit host and port arguments. Inherited engine tuning variables are cleared. Use the same explicit model and launch settings in every comparison. The following example illustrates the command format.

```text
python verification/analysis58/experiments.py --family nano --requests cases.json --repeats 3 -- llama-server.exe -m model.gguf -np 1 -c 262144 -b 2048 -ub 2048 -lv 4
```

Use a local JSON array of complete, non-streaming OpenAI chat requests. Supply all preceding messages and tool results for each request. The runner does not append responses. For image cases use a local data URL in the supported image message format. To exercise the normal sampled path leave the seed unset. The default fixture is a single short text request at temperature 0.6. A minimal input is shown below.

```json
[
  {"model":"local","messages":[{"role":"user","content":"List five tree species."}],"temperature":0.6,"max_tokens":256}
]
```

| Family | Variants | What to keep fixed |
| --- | --- | --- |
| nano | `default`, `lookup_off`, `target`, `guard_shadow` | Omit explicit draft model and speculative type. The runner appends `--spec-type none` for the target. For a direct lookup comparison verify that the default actually used lookup and that the off run still used MTP. |
| flash | `default`, `rollback`, `vision_off`, `width_off`, `budget_off`, `width0`, `width1`, `width2`, `width3` | Keep the projector and both locally available heads for automatic selection. Isolate single MTP with an explicit single head for a width-only comparison. Width zero requires observed direct steps without MTP or DFlash proposals. Fixed width applies to MTP, subject to runtime caps. Exact copies retain their independent limits. |
| muse | `default`, `rollback`, `width2`, `width3`, `pause_off`, `trace_off`, `fence` | Use the same DFlash2, sampler and history. Fencing adds synchronization and must be kept separate. |

Use repeated `--variant` arguments before `--` to restrict the matrix. Order reverses on alternate repetitions. All server output is drained through the allowlist parser in memory. The runner prints sanitized measurements and discards the original lines. It neither writes a transcript nor modifies an installation. The parent shell still controls command-line history.

## Interpret results

`cold` and `warm` label the first and second pass through the sequence within the same process. Only the first request of the first pass starts with a fresh process. For an A/B test of one specific prefix, use one complete request per input file and check `cached` or `cache_n`. For a tool follow-up test, include the two full requests in order and compare the second with the same full request alone in a new process. Verify actual image count, retained prefix, engine owner and draft rounds. Compare wall-clock median and range, fresh prefill, time per output token, and response quality. Wall time from a non-streaming request is not TTFT. The separate `device.py` harness measures streamed first output and Windows process memory.

The runner flags missing build markers, incomplete requests, inconsistent route counts, absent fixed-width observations, and several unmet overrides. Only groups with `route_check=complete` enter the wall-time summary. This is a minimum evidence check. Review the selected model, budget, actual sources and cache use before attributing a timing change. Fixed-seed, temperature-zero requests also compare the complete assistant message and finish reason in memory. Equality is a text-level check. Distinguish it from token or logit parity. Keep sampled repetitions separate. Use the synthetic HTTP probes for known exact token expectations. No device claim follows from these offline controls.
