# Verify Test43

Use a checkout of the [development branch](../../docs/START_HERE.md). The package works directly in Studio. These checks are for developers.

## Studio logs

Feed one complete single-slot server process to [evidence43.py](evidence43.py) via standard input.

```sh
python -B verification/analysis43/evidence43.py < session.log
python -B -m unittest discover -s verification/analysis43
```

The report only retains allowlisted counters and categories. Keep input logs and prompts private. Run each comparison with the same model, workload, context, sampling, cache choice and offload. Record the initial prompt separately from edit and continuation requests. Compare Test42 with Test43 at matched batch sizes before testing larger requested inputs. For historical logs the Test43-specific fields can be absent.

| Question | Evidence |
| --- | --- |
| What did the server allocate? | Compare `memory` with `cache` and `ready`. Each allocation is an event. Adding allocation sizes would count replacements twice. |
| What changed during prefill? | `prefill_delta` subtracts the prompt snapshot from the first-token snapshot. `reply_delta` covers the remaining response. Sizes and cumulative I/O use bytes. Read both snapshots for the checkpoint inventory. |
| Did the model draft less often? | Compare `pause.offered`, `pause.first`, `pause.skipped` and `pause.probes` with `model_rounds`, `model_first` and `target_rounds`. First-position acceptance uses rounds. Overall acceptance uses `model_kept / model_offered` for a positive denominator. |
| Was the lookup longer? | `reserve` shows space at initialization. `limit` reports the highest admitted depth in a request. `copy.wide` counts verified offers of at least four tokens. `copy.wide_keep` counts tokens accepted from these offers, including their first three positions. `copy.hit` gives accepted positions four through seven. |
| How long did it take? | Inspect `pp`, `cached`, `pp_ms`, `gen`, `gen_ms` and `decode_tps`. Count the first token once. Read [prefill phases](../../docs/TEST43_PREFILL.md) as host timings. |

Use balanced requests for the source comparison. `exclude_timing` marks synchronized runs and replay. Incomplete or inconsistent marker groups fail validation. The older Test42 progress estimator assumes that every step drafts and cannot attribute intervals containing model pauses. Windows process I/O also counts activity unrelated to the SSD. Consult the Windows definitions for [memory](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex) and [I/O](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-io_counters).

## Download audit

Run [portable.py](portable.py) under Python with assertions enabled. Supply both original GitHub downloads, the source directory produced independently by [stage.py](../../research/test43/stage.py) using the exact Windows Test42 source inventory, the SHA-256 from the workflow artifact metadata and the build commit from [Test43](../../docs/TEST43.md).

```sh
python -B verification/analysis43/portable.py "$OUTER43" "$OUTER42" "$STAGE" "$SHA256" "$COMMIT"
```

The verifier reads both ZIP levels, checks manifests, entry hashes, inherited runtime and notices, checks the seven source changes and compares the entire source inventory byte for byte. It reads PE import and export directories independently and checks local named imports against the distributed DLLs. Launcher results come from the Windows run. The audit never starts a Windows executable.
