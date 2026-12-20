# Contributions to Rulith

20 December 2026 · [Development roadmap](../../docs/ROADMAP.md) · [Flash evidence](../../docs/TEST44_FLASH.md) · [Nano upstream dependencies](../../docs/TEST44_SPARSE.md)

## Target and scope

Qwen4-Rulith holds the Studio integration, benchmarks, build recipes and experimental work. It is an independent repository. To prepare engine contributions, start separate branches in a GitHub fork of [rulith-dev/llama.cpp on rulith](https://github.com/rulith-dev/llama.cpp/tree/rulith). The [distribution project](https://github.com/rulith-dev/rulith-inference#build-from-source) also maintains patches and a manifest. Confirm the preferred submission format with its maintainers before publication. Keep the Studio package and private evidence out of these submissions. No new fork, PR or maintainer message was created in the roadmap update.

## Proposed contributions

1. **Exact text proposals alongside MTP.** Start with one active sequence and a limit of three. Check full token IDs, reject candidates crossing media or control boundaries, discard history on edits and restores, and let the target verify every token. Demonstrate the gain against identical MTP settings on code, repeated passages, tools and free text. Report misses and costs as well as accepted positions.
2. **Single-sequence draft depth.** Compare actual time per output token at fixed 1, 2 and 3, the sampled policy in [Rulith](https://github.com/rulith-dev/llama.cpp/blob/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944/tools/server/server-context.cpp#L5837-L5903) and our adaptive policy. Account for the existing work in [issue 18](https://github.com/rulith-dev/rulith-inference/issues/18). Exclude exact copies from model feedback.
3. **Independent copy limits.** Follow the exact proposal change with measured position 4+ results, explicit capacity checks, zero as a veto, rollback and replay tests. Prove the gain separately from raising the model limit.
4. **Lexicon and phrase candidates.** Split from exact copies and measure incremental benefit. Retain the option to omit a source where search and verification cost more than they save.

Each proposal needs a clean base, focused diff, isolated regression tests, reproducible public inputs, comparison settings, device results and a clear statement of numerical or sampling effects. Credit prior work. Track [#35176](https://github.com/ggml-org/llama.cpp/pull/35176) and [#32741](https://github.com/ggml-org/llama.cpp/pull/32741) as external work. A separate Rulith port or measured improvement to the direct gather would have its own review.

## Two pre-existing independent drafts

On 20 December both drafts below also passed `git apply --check` and the extracted C++ guard replay individually against [Rulith 0.10.0 engine e71cd5c6](https://github.com/rulith-dev/llama.cpp/tree/e71cd5c6621f51f473b5ebb1e2b0bc5daf2a7944). The check used isolated copies of the unchanged target files with verified Git blob IDs. The full 0.10.0 translation units, combined patches, model parity and device timings are NOT_RUN. The CI links in the original result notes cover 0.9.0. In particular, skipping prompt extraction for pure MTP must preserve access to committed tokens for any independent history lookup.

Drafts for [rulith-dev/llama.cpp at a789d30](https://github.com/rulith-dev/llama.cpp/tree/a789d30647934854d4c35743a88fe3278cea4937). Each patch applies to that clean tree on its own. If the maintainers prefer recipe changes, regenerate the distribution patches separately in rulith-inference. Do not mix the two proposals or submit the Studio packaging.

### 1 · Sampler snapshots

[01-sampler-rollback.patch](01-sampler-rollback.patch) · [Results and verification](01-results.md)

### 2 · Prompt history

[02-mtp-history.patch](02-mtp-history.patch) · [Work estimate and verification](02-results.md)

## Reproduce the checks

Set ENGINE to a clean checkout at either specified engine revision and use a separate worktree for each patch. For example, from the project root run

```bash
name=01-sampler-rollback
git -C "$ENGINE" apply --check "$PWD/contrib/rulith/$name.patch"
git -C "$ENGINE" apply "$PWD/contrib/rulith/$name.patch"
python3 contrib/rulith/check.py "$ENGINE" "$name"
```

[CI](../../.github/workflows/test28-upstream.yml) compiles the changed translation units separately with upstream CMake flags. The replay uses stand-ins for context and sampler objects. Neither check exercises device inference.
