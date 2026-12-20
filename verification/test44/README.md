# Test44 developer verification

[Operator notes](../../docs/TEST44.md) · [Roadmap](../../docs/ROADMAP.md) · [Source pin](../../research/test44/source-lock.json)

The Windows workflow starts with the original immutable lock and replays Test26 through Test43. It archives the unchanged 0.9.0 engine, loads the pinned 0.10.0 distribution and verifies its stock engine before applying the three-way resolutions. The add/add case for NemoChonk starts with the new implementation. The resolution patches in [research/test44/patches](../../research/test44/patches) apply **after** composition. A different merge result, extra file or digest mismatch stops staging. The ledger contains 96 paths including five resolved to unmodified upstream bytes.

On a clean Windows checkout run `./verification/test44/prepare.ps1` for the staged source only. The following developer checks use the path to that engine. Run the Bash operator check on Linux with GNU C++, and the sparse reference models with NumPy. They never require the operator to assemble an engine.

```sh
src=work/rulith/src/llama.cpp
python verification/test44/dictionary.py "$src" g++
python verification/test44/experts_merge.py "$src"
python verification/test44/sparse.py
python verification/test44/test_device.py
bash verification/test44/mask44_cpu.sh "$src"
python verification/test43/copy43.py "$src" clang++
```

[Native Windows job](../../.github/workflows/test44.yml) uses the pinned ROCm SDK, Release flags and gfx1151. All eight engine DLLs are built together, including the HIP backend. The internal artifact contains no usable Studio installation. [CPU controls](../../.github/workflows/test44-cpu.yml) build a separate server for synthetic requests. Only this disposable job substitutes the small DFlash metadata contract. Its files are never used by the exporter.

The export independently reconstructs the source, checks it against the native source inventory and rejects test-only DLLs. It replaces the eight DLLs in a hash-pinned Test43 runtime, preserving the Studio launcher and both kernel packs. Archive inventory, PE imports and exports, source, notices and checksums are verified before and after the Windows smoke. No generated model or local prompt belongs in a public artifact.

## Device evidence

Pass a single-process log on standard input to `python verification/test44/device.py`. Use the separate [Test43 accounting check](../analysis43/evidence43.py) for detailed balanced single-slot text logs. The new parser accepts incomplete diagnostic runs when a build stamp is present. It omits arbitrary names, raw output, paths and prompts. It reports marker counts, not a count of all kernel executions. Graph replay can suppress host dispatch logging. An unfinished step may also reflect log truncation. Decode uses generated tokens after the first. Server time sums prompt and generation intervals. Measure end-to-end latency at the client. A clean parser flag does not certify comparable settings. Reject diagnostic, mixed-input and unlike-context runs for performance claims.

[Compact mask test details](mask44.md) · [External sparse algorithm review](../../docs/TEST44_SPARSE.md)
