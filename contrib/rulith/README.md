# Two independent Rulith contributions

Drafts for [rulith-dev/llama.cpp at a789d30](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937). Each patch applies to that clean tree on its own. No PR has been sent. If the maintainers prefer recipe changes, regenerate the distribution patches separately in rulith-inference. Do not mix the two proposals or submit the Studio packaging.

## 1 · server — avoid sampler snapshots when speculative rollback can trim in place

[01-sampler-rollback.patch](01-sampler-rollback.patch)

Each verification clones the sampler, but this snapshot has only one reader, the checkpoint restore branch. The verifier retains at least one token even when EOG truncates acceptance, so the rollback cannot exceed the original draft length. Skip the clone for partial removal and for bounded recurrent rollback when the whole draft fits. Keep snapshots on replay, full removal, larger recurrent drafts and unknown backends. Assert the snapshot is present before restoring. This leaves the separate multi-slot sampler copies alone.

Validation so far includes clean application and an extracted C++ guard replay against the actual checkpoint condition. It covers every possible rollback length for drafts 1 through 32 and recurrent capacities 0 through 32, including replay. Before merging, compare seeded outputs and sampler state on actual partial and recurrent contexts, including early EOG and a forced checkpoint replay. Measure clone counts and CPU time per round. No end-to-end speed claim.

AI assistance was used to adapt the downstream optimization and prepare these tests.

## 2 · speculative — avoid rebuilding the text history on every pure MTP draft

[02-mtp-history.patch](02-mtp-history.patch)

The server allocates and filters the whole token history on each draft. The MTP implementation uses its own state and last token. Only skip the copy if the initialized implementation list contains exactly one MTP proposer. Keep a valid empty vector for generic debug logging. The debug history size now reflects the supplied vector and reads zero in this case. All mixed, absent, fallback and other proposers retain the existing copy. Prompt initialization, positions, multimodal inputs and KV state are unchanged.

Validation so far includes clean application and a C++ replay of the actual decision and server branch for null, empty, single and mixed implementation lists. Before merging, run fixed-seed comparisons on long text and image prompts, plus an n-gram fallback. Measure host preparation time at 8k and 128k context separately. No end-to-end speed claim.

AI assistance was used to adapt the downstream optimization and prepare these tests.

## Reproduce the checks

Set ENGINE to a clean checkout at the pinned revision and use a separate worktree for each patch. For example, from the project root run

```bash
name=01-sampler-rollback
git -C "$ENGINE" apply --check "$PWD/contrib/rulith/$name.patch"
git -C "$ENGINE" apply "$PWD/contrib/rulith/$name.patch"
python3 contrib/rulith/check.py "$ENGINE" "$name"
```

[CI](../../.github/workflows/test28-upstream.yml) compiles the changed translation units separately with upstream CMake flags. The replay uses stand-ins for context and sampler objects. Neither check exercises device inference.
