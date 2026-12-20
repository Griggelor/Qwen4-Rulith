# Test48: offline two-prefix reference experiment

This experiment tests a reference selection rule using a tiny generated Nano GGUF and the real CPU target behind `llama-server`. It does not modify the engine, exercise tree attention, share KV state between branches, run an actual dictionary or drafter, or establish acceleration. Proposals are constructed from a separately generated greedy reference solely to force specific cases. Each proposed token is checked with a separate cold `/completion` request on the original prompt plus that branch's already matching tokens. The selected branch is the one with the longest matching prefix, with branch 0 winning ties. If there is budget left and no stop token was emitted, a further cold request supplies one target correction token. This reference algorithm deliberately repeats work; it does not measure a production branched verifier.

On Windows, from the repository root, with the existing reference server and its runtime dependencies available:

```text
python -u verification/test38/fixture.py verification/test48/branches.py work/reference/hip/llama-server.exe
```

The fixture generates all weights and token prompts in a temporary directory, forces CPU execution, disables speculation and prompt caching, and removes the temporary files. It uses greedy sampling with server EOS ignored, so the optional stop token is enforced by the reference verifier. It checks cold-cache reporting, completion lengths, exact partial hits on each branch, ties, empty and invalid branches, budget truncation, stop and zero budget, and full continuation equality across multiple rounds. Invalid branches are rejected before target work. Target-generated candidates are artificial test inputs, not evidence of proposer quality.

The `WORK` lines report HTTP calls, total input prompt tokens submitted, and output tokens requested, separately for the one-shot greedy baseline and all subsequent experimental checks. The latter aggregates multiple independent cases plus the multi-round continuation; it is **not** a like-for-like benchmark. These are client-side submitted work counts, not measured GPU operations, latency, throughput, or shared-KV work. The server may perform additional internal work.

Verification in this workspace: Python syntax and isolated deterministic reference-logic checks **PASS**; native Windows server execution **NOT RUN** (the specified executable is unavailable here). No GPU or performance claim is made. A Windows run must pass the command above before asserting real-target parity.
