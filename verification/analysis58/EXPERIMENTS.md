# Test58 · private device experiments

`experiments.py` starts a **new local server for each variant and repetition**, sends a request sequence twice to that process, and prints JSON lines containing only aggregate counters and timings. Server stdout and stderr are discarded. Requests, responses, tool arguments, image data, paths, command lines and response fingerprints are never printed or saved by this runner. Keep the request file private. The runner does not upload data, modify weights or the installed engine. It does not contain model weights.

Run the offline fixture first:

```text
python experiments.py --self-test
```

On the device, use an extracted Test58 server and your existing model, draft and projector options. The command following `--` must configure the server to listen at the same loopback origin as `--url`, use one slot, and provide appropriate model, context, batch, cache and draft settings. Example only; replace paths and options with those supported by your build:

```text
python experiments.py --family nano --url http://127.0.0.1:8080 --requests private.json --repeats 3 -- C:\engine\llama-server.exe -m C:\models\nano.gguf --host 127.0.0.1 --port 8080 -np 1
```

For Flash and Muse use `--family flash` or `--family muse` and the matching target, draft and projector configuration. Start with a free port; do not attach to an existing server. A single slot is necessary for interpreting prefix reuse. The runner strips inherited `Q4R_`, `STRIX_`, `LLAMA_`, `GGML_` and `NEMO_` variables, then sets the listed variant variables, so explicitly required settings from those families must be supplied through server arguments or a controlled wrapper. Do not put private content in the command line. The runner does not verify the build ID or actual route: privately check the build and effective dispatch independently. Explicit user options and server support govern whether a variant actually takes effect.

| Family | Separate fresh processes per repetition |
| --- | --- |
| Nano | default; `Q4R_LOOKUP32=0`; target-only with `--spec-type none` appended. Omit `--spec-type` from the common command. |
| Flash | default; `Q4R_TEST58=0`; `Q4R_WIDTH58_FIXED=1`, `2`, `3`. Include image history in a separate request sequence to test the media rollback path. |
| Muse | default; `Q4R_TEST58=0`; `Q4R_MUSE58_FIXED=2`, `3`; `Q4R_PAUSE43=0`; `Q4R_MUSE57_TRACE=1`; trace plus `Q4R_MUSE57_FENCE=1`. |

Trace and especially fence alter measurement conditions. Their server output is deliberately discarded here; use a separate private, appropriately protected diagnostic run to inspect actual trace and dispatch evidence. Do not mix fence timings with normal throughput. Reverse ordering on alternate repetitions reduces order bias; at least three device repetitions are recommended. Each process receives the full sequence once as `cold`, then again as `warm`. These labels describe process/request order, **not proof** of cold OS caches, model state or prefix reuse. Server cache counters, if supplied, are reported; verify the actual state. The first request of a cold sequence is the only one necessarily first after startup. For image cold/warm handling include an image in a user-supplied sequence and compare server counters or private diagnostics. The bundled fixture is text-only; it does not demonstrate image handling.

The request file is a JSON array of complete OpenAI-compatible `/v1/chat/completions` request objects, sent in order unchanged. Include explicit message history, including assistant tool calls and tool results, if required; the runner does not append previous replies. Images may be included in the server's supported `image_url` content format, such as a local data URL. Use only inputs you are authorized to process. Each object must have nonempty `messages`, non-streaming mode, and a valid nonnegative temperature. Example:

```json
[
  {"model":"local", "messages":[{"role":"user","content":"Count to five."}], "temperature":0, "seed":1937, "max_tokens":64}
]
```

Reports include wall time, process startup time, available prompt/completion usage and server `timings` counters, median and range by variant/phase/request. Non-streaming wall time is **not** time to first token; no GPU memory, energy, image decode count or kernel dispatch is measured. A missing counter is absent, not zero. Available counts must be nonnegative and finite; total usage must add up and accepted drafts cannot exceed proposed drafts. A failed check stops the run without printing the server error body.

For each request, complete assistant message and finish reason are compared in memory against the first observed result only if the request explicitly has temperature zero and an integer seed. `reference`, `equal`, `different`, and `not_eligible` describe this check; different does not automatically abort the matrix. Seed and greedy settings do not guarantee determinism or prove token/logit equivalence. Requests without explicit zero temperature and seed are ineligible, even if a server default happens to be deterministic. Sampling distributions, exact token IDs, first divergent token, numerical logits, route selection, vision rollback, abort/recovery and output quality require separate checks. No device performance or parity claim follows from the offline fixture.
