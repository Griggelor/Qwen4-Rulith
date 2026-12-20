# Offline checks for Test41

Run these commands from the repository root with Python 3.11 or newer. These are developer checks. The Studio package requires none of them. The C++ checks take a staged Test41 llama.cpp directory as their first argument, as produced by the [Windows recipe](../../.github/workflows/test41.yml). Keep Python and C++ assertions enabled.

```sh
python3 -m unittest discover -s verification/analysis39 -p 'test*.py'
python3 -m unittest discover -s verification/analysis40 -p 'test*.py'
python3 -m unittest discover -s verification/analysis41 -p 'test*.py'
python3 verification/analysis41/budget41.py
python3 verification/analysis41/compression41.py
python3 verification/analysis41/routes41.py
python3 verification/test41/check.py "$STAGED" g++
python3 verification/analysis41/integration41.py "$STAGED" g++ -D_GLIBCXX_ASSERTIONS -fsanitize=undefined -fno-sanitize-recover=all
```

The first C++ check exercises the actual lookup tables and bounded histories. The second extracts the production expressions for family gating, options, choice and copying into the MTP sample. The upstream eligibility result, clock, vocabulary and slots are simulated. No target model, image encoder, sampler or GPU runs here. See [the implementation review](../../docs/TEST41_ARCHITEKTUR.md) for what the CPU arithmetic, scheduling and scale coding experiments establish.

## Independent archive audit

Use the original GitHub downloads without extracting the outer ZIP files. The [Test39](../../docs/TEST39.md) and [Test40](../../docs/TEST40.md) inputs are checked against pinned digests. The [Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50633160230) checks dependencies and runs native probes. The offline audit compares the download with both inventories, the staged source bytes and the marker strings in the executable files.

```sh
python3 verification/analysis41/portable.py "$TEST41_ZIP" "$TEST39_ZIP" "$STAGED" 401c36eb93ea763b15c6aa52a259c82bcd9dde7529a91706f4f9666385ba79fa 093efc196d55d38b3aee491c78c05cc14fd66b0f "$TEST40_ZIP"
```

## Private local evaluation

```sh
python3 verification/analysis41/evidence41.py --expect-flash "$PRIVATE_FLASH_LOG"
python3 verification/analysis41/windows41.py "$PRIVATE_RUN_A" "$PRIVATE_RUN_B"
```

Use one complete single-slot process per input. The first command fails with a nonzero exit code for missing Flash markers, truncated reports, diagnostic traces or inconsistent accounting. Inspect the active and shadow fields to distinguish normal, disabled and observation runs. Omit the option for historical runs. The windows tool is a narrower analysis for comparable, complete speculative sessions of the same family with no restores and a cold first prompt. It uses first-answer CPU windows and session-wide round bins. Missing width bins on older Flash runs are left empty. The fourth-position cost limits are hypothetical, relative to the measured first three positions. Never commit input logs or raw private outputs.
