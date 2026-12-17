# Two independent Rulith contributions

Drafts for [rulith-dev/llama.cpp at a789d30](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937). Each patch applies to that clean tree on its own. If the maintainers prefer recipe changes, regenerate the distribution patches separately in rulith-inference. Do not mix the two proposals or submit the Studio packaging.

## 1 · Sampler snapshots

[01-sampler-rollback.patch](01-sampler-rollback.patch) · [Results and verification](01-results.md)

## 2 · Prompt history

[02-mtp-history.patch](02-mtp-history.patch) · [Work estimate and verification](02-results.md)

## Reproduce the checks

Set ENGINE to a clean checkout at the pinned revision and use a separate worktree for each patch. For example, from the project root run

```bash
name=01-sampler-rollback
git -C "$ENGINE" apply --check "$PWD/contrib/rulith/$name.patch"
git -C "$ENGINE" apply "$PWD/contrib/rulith/$name.patch"
python3 contrib/rulith/check.py "$ENGINE" "$name"
```

[CI](../../.github/workflows/test28-upstream.yml) compiles the changed translation units separately with upstream CMake flags. The replay uses stand-ins for context and sampler objects. Neither check exercises device inference.
