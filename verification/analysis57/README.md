# Reproducing Test57

[Engine overlay](../../research/test57/engine.patch) · [Status](../../docs/STATUS.md) · [Test protocol](../../docs/BENCHMARK_PROTOCOL.md) · [Studio notes](../../docs/BUILD57.md)

## What runs where

| Scope | Procedure | Evidence boundary |
| --- | --- | --- |
| Source | [Windows stage and Linux replay](../../.github/workflows/test57-host.yml) reconstruct the pinned engine through Test56, verify the upstream tokenizer and MTMD files, apply the overlay and check 130 entries. The replay verifies the exported patch digest. | Host checks include the original dual controller, CPU GDN kernel fragment, tokenizer, sampling, row offsets and Muse copy loop. |
| Windows CPU | [Regression](../../.github/workflows/test57-cpu.yml), [field cases](../../.github/workflows/test57-field.yml), [ONNX](../../.github/workflows/test57-runtime.yml) | Generated weights, real header and loader checks where explicitly identified. No real-model text or image quality measurement. |
| HTTP | [Isolated server](../../.github/workflows/test57-tiny.yml) | A disposable source copy admits tiny shapes and a generated DFlash2 digest, with a diagnostic Windows exception handler. Normal sampler, GDN, projector, slot, KV and drafter code run in that copy. Never ship this build. |
| Full text prefills | [Windows CPU](../../.github/workflows/test57-prefill.yml) | Same generated Nano layout with its test-only context metadata set to 131,072. Require the exact cold token count, 12 generated IDs, no truncation and actual MTP drafts where requested. No images or hardware-performance claims. |
| Distribution | [Native HIP](../../.github/workflows/test57.yml) and [independent audit](../../.github/workflows/test57-audit.yml) | Original Studio runtime plus eight freshly built DLLs. Re-download by ID, verify both ZIP digests, member list, DLL record, PE imports, licenses, source inventory and embedded build ID. |
| Package regression | [Nine original builds](../../.github/workflows/test57-packages.yml) | Exact archives checked against their own outer and inner SHA-256 values. Compare direct Muse, Nano F16/Q8 direct and MTP, and the separate F32 control per FA setting. Run tokenizer and shorter prefills in the shipped server. |
| Private device | [device.py](device.py) and [report.py](report.py) | The device program uses a separate loopback server and generated token IDs. It cannot replace the Studio chat or reproduce its pictures. |

## Local controls for maintainers

Run from the repository root with the fully staged engine under `engine`. The host workflow shows the exact compilers, flags and order. The tokenizer reference forces the previous regex path only on short safe inputs. The long test checks lossless splitting. The Windows test sends longer strings through the actual BPE tokenizer and verifies returned IDs with a synthetic vocabulary. Its context remains 512 for the short completion probes.

```sh
bash verification/analysis57/tekken57.sh engine
python3 verification/analysis57/gdn57.py engine
python3 verification/analysis57/muse_gather_equivalence.py
python3 verification/analysis57/report.py --test
python3 verification/analysis57/replay.py engine
```

With a local log, pass its filename to `report.py`. The output contains counters and known decisions. It does not echo the original lines. A new process resets the effective owner. The image prefix is a candidate at request admission. Use final cached-token counts and actual image decode events to identify reuse. Time reports include host overhead. A missing end marker remains incomplete. The raw count of regex errors is independent of request count.

## Profile controls

The `prior` setting in the device probe changes only `Q4R_TEST57=0`. It retains the stable tokenizer, CPU memory fixes and Muse gather implementation. `legacy` disables the automatic Test56 pair. For a strict previous-build comparison use an archived package with its exact build ID. Record the selected route and actual proposals, because a discovered sidecar can stay idle. Keep a fixed model, cache, workload and sampling policy when comparing speeds.
