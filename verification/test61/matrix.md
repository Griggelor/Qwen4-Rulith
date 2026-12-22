# Test61f/g local paired measurements

Opt-in instruments, not a Test61 acceptance result. The built-in chat, tool and token inputs are synthetic. Do not send private conversations to these endpoints. The only output is aggregate counts, numerical summaries and SHA-256 digests of the synthetic template/token sequences. The raw logits exist only in the probe's pipe and Python process memory; do not run the producer by itself or save its stdout. Run locally, with no public bind, and protect server logs as the server may log requests. No state-changing tool is executed by this harness.

## Offline check

`python verification/test61/matrix.py self-test` checks comparison, tolerance, nonfinite and duplicate-key handling, using only small synthetic arrays. It needs no model, server, GPU, third-party Python package or network. A passing result says nothing about real inference.

## 61f: template and sampler pairs

Launch two local llama-server instances with the same model, tokenizer, chat template, context, tool definitions and desired respective engine settings. The pinned source configures width at server start: use `--spec-draft-n-max N` for draft width (and the applicable speculative type/other options); control copy paths separately with that build's own documented startup options. These controls are not supplied by this script and requested width does not prove actual dispatch. Record the full effective settings separately without sensitive paths. Start with direct decoding, then repeat with separately configured draft/copy variants. Point only to loopback HTTP origins:

```
python verification/test61/matrix.py sample --reference http://127.0.0.1:8080 --candidate http://127.0.0.1:8081 --seeds 1,2,3,4,5 --temperature 1 --top-p 1 --min-p 0.005 --top-k 20 --presence-penalty 1.5 --frequency-penalty 0 --repeat-penalty 1 --repeat-last-n 64
```

The harness posts identical synthetic messages and tool schema to `/apply-template`, compares the rendered prompt and `/tokenize` token sequence, then sends paired `/v1/chat/completions` requests for each seed. It compares parsed, duplicate-key-checked tool names and arguments and counts the exact expected synthetic call. The same seed need not reproduce the same random stream across engines or drafters. The output reports the template and token digests, counts and sampling settings; it does not print prompts or generated text. Check the return and JSON status; server errors do not count as successful trials. `semantic_equal` refers to parsed tool calls, not natural-language response equivalence. A template endpoint mismatch, tool semantics mismatch or unsupported endpoint is evidence to investigate, not proof of a production failure. Effective grammar, thinking flags, active width, image input, tool error recovery and persisted state are **NOT_MEASURED**. Check these independently in an isolated synthetic tool system before making quality or persistence claims. Template and generation paths must be configured equivalently; `/apply-template` does not expose every internal option.

## 61g: fixed-input full-vocabulary logits at batch boundaries

Build `matrix_logits.cpp` against the pinned Test60 llama source in each target build (e.g. append the following to the temporary staged tree's CMake configuration):

```
add_executable(matrix61 matrix_logits.cpp)
target_link_libraries(matrix61 PRIVATE llama)
target_compile_features(matrix61 PRIVATE cxx_std_17)
```

Copy the probe into the corresponding CMake source directory first. Use an existing CPU or HIP build and all its ordinary backend runtime dependencies. The probe loads the model and creates one context; it generates the same synthetic integer IDs from the seed on both sides. Ensure the *same* model file, vocabulary, source/toolchain and quantization or explicitly record differences privately. The script starts each probe in a separate process, captures stderr silently and does not print command paths. Example (replace local paths):

```
python verification/test61/matrix.py logits --reference /local/ref/matrix61 --candidate /local/candidate/matrix61 --model /local/model.gguf --tokens 2048 --batch 2048 --ref-ubatch 32 --ubatch 64 --gpu-layers 999 --seed 1 --atol 0.001 --rtol 0.001
```

For Windows use local `.exe` paths. Reference and candidate may be the same executable with different microbatches. Repeat with `--ubatch 32, 64, 65, 128, 256, 512, 1024, 2048` as separate invocations; each value must be no larger than `--batch`. Fix input and batch while varying microbatch; then fix microbatch while varying batch. For each logical batch it compares the **last token's full vocabulary logits**, not every input position. It reports absolute/relative errors, tolerance failures, NaN/Inf count, top-1 and top-5 set agreement, top-1 margin, and the first differing *sampled batch boundary*. Relative error uses `max(abs(reference), 1e-12)`; acceptance uses `abs(a-b) <= atol + rtol*abs(a)`. Derive tolerances from repeated reference runs before candidate testing; example values are placeholders. Exit 0 means no nonfinite values or tolerance failures, 1 means numerical failure, 2 means execution/configuration failure. A successful numerical comparison does not imply matching top-1 unless checked separately.

Reported `context`, `batch`, and `ubatch` come from the initialized llama context; they do not prove physical per-kernel shapes, actual HC dispatch, FP32 operator equivalence, or that GPU layers ran. Collect those independently from the backend and profiler. This is a fixed synthetic text-token prefill probe, not image/projector, greedy multi-step decoding, HC isolation, performance measurement or a hardware result. Output size and memory scale with vocabulary times number of batch boundaries. Treat load failures, OOM, unsupported models and missing probes as blocked, never as pass. When comparing GPU vs CPU, use the same GPU-layer setting per invocation or run separate deliberately configured executables; inspect settings and backend logs privately.

Use `--ref-batch 2048 --batch 256 --ref-ubatch 64 --ubatch 64` for a logical batch pair. The two processes consume exactly the same ID sequence. `compared_prefix_lengths` lists the intersection of batch endpoints, including the final length. For 2,048 tokens in this example only the final 272 logits of the miniature model are compared. The Windows test requires finite values within the declared tolerance, equal top-1 and top-5 sets and the requested effective batch and microbatch. These acceptance criteria apply to that synthetic model only.

For a separate admission check use `--seeds open,open,open`. Those requests omit the seed, which may be necessary for production copy lookup. A fixed-seed control can prevent that route. Verify actual use from counters. These samples are independent draws, even within a pair. The JSON summary uses `null` to denote an omitted seed.

The expected-call counter requires one named function, a nonempty ID, the full expected object and a `tool_calls` finish. An HTTP 422 with `invalid_tool_call` counts as a rejection and the series continues. Other HTTP failures abort the measurement. Missing, rejected, length-limited and malformed calls cannot count as equal successful calls. Exit 0 means the measurement completed. Check `aggregate` for the outcomes.
