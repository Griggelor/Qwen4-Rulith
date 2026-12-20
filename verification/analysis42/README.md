# Reproducing the Test42 checks

The Studio package needs none of these developer tools. Keep Python and C++ assertions enabled. Use a staged Test41 source tree as the input to the [pinned recipe](../../.github/workflows/test42.yml). Keep an untouched copy for the Muse host tests. The stage script checks the 84-file Test41 inventory before applying the Test42 changes. Use a separate working directory for each run.

## Host verification

```sh
python3 -m unittest discover -s verification/analysis39 -p 'test*.py'
python3 -m unittest discover -s verification/analysis40 -p 'test*.py'
python3 -m unittest discover -s verification/analysis41 -p 'test*.py'
python3 -m unittest discover -s verification/analysis42 -p 'test*.py'
python3 verification/test42/check.py "$STAGED42" g++
python3 verification/analysis42/integration42.py "$STAGED42" g++ -D_GLIBCXX_ASSERTIONS -fsanitize=undefined -fno-sanitize-recover=all
python3 verification/analysis42/verify42.py "$STAGED42" g++ -D_GLIBCXX_ASSERTIONS -fsanitize=undefined -fno-sanitize-recover=all
g++ -std=c++17 -O2 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I"$STAGED42/tools/server" verification/analysis42/transition42.cpp -o transition42
./transition42
MUSE42_UBSAN=1 python3 verification/test42/muse_test.py "$STAGED41"
MUSE42_UBSAN=1 python3 verification/analysis42/panel42_host.py "$STAGED41"
```

The panel wrapper prepares the two MMQ files as they stand just before panel42.stage in [stage.py](../../research/test42/stage.py), using a temporary copy. HIP arithmetic, GPU memory, graph replay, full grammar behavior and trained models are outside these CPU tests.

The [transition test](transition42.cpp) uses the Test40 time and hit aggregates for each width and pairs the old and new policies on 2,000 deterministic sequences per scenario. The final stream seeds start at 910000. The modeled rates are synthetic. See [the assumptions and limitations](../../docs/TEST42_DRAFT.md).

## Log analysis

```sh
python3 verification/analysis42/evidence42.py "$MUSE_LOG" --expect-copy
python3 verification/analysis42/evidence42.py "$FLASH_LOG" --expect-copy --expect-flash
python3 verification/analysis42/windows42.py "$MUSE_LOG" "$OTHER_MUSE_LOG"
python3 verification/analysis42/progress42.py < "$MUSE_LOG"
```

Use one complete single-slot server session per input. The first analyzer accepts older sessions without the expectation flags. It checks dictionary admission and wide position counters against actual source bins. The optional Test41 parser parameter only allows the wider bounds when Test42 declares an extended request. The last reported launch count is a sparse host sample. It cannot certify GPU completion or count all graph replays. A diagnostic check, capture fallback, malformed counter or incomplete request excludes timing. Exit code 2 with JSON means the evidence must be inspected. For comparison group equivalent runs of the same model, cache regime and controls. The first token is charged to prefill. The width table uses elapsed time through acceptance. Total decode uses all server generation time. Older Flash logs lack per-source bins.

[Progress intervals](progress42.py) accept one server log on stdin and export numeric windows in first-observed request order. They require balanced speculative counters on slot 0. They subtract the prefill token once and difference cumulative counters within each task. The first interval can span more than three seconds. The tail after the last progress marker is excluded from window rates. A final request marker sets `complete` for that entry only. Use evidence42 for session eligibility and windows42 for full rates. Incomplete sessions can help diagnose stalls. See the [device analysis](../../docs/TEST42_RESULTS.md).

## Portable audit

Use the untouched GitHub downloads and the [pinned Test42 build and outer digest](../../docs/TEST42.md).

```sh
python3 verification/analysis42/portable.py "$TEST42_ZIP" "$TEST39_ZIP" "$STAGED42" "$TEST42_SHA256" "$BUILD_COMMIT" "$TEST40_ZIP" "$TEST41_ZIP"
```

For a byte-for-byte reconstruction on a Unix host, use a temporary copy of the build commit with Windows CRLF checkout for research/test42. The stage script for draft42.h preserves raw bytes. The other new inputs use text conversion. The LF header has 4,701 bytes and the Windows version has 4,811. Use the same build SHA in the intermediate source inventories. The reference Test42 source JSON has SHA-256 `95856baeca6bd3aa6e96e9dc0e6820904a38e02163d954b15b3e267539864bfe`. All 88 file digests must match without exceptions.

This checks the archive inventory, source and payload hashes, kernel packs, preservation of notices, 64-bit PE headers, HIP-only launcher and required marker strings. The Windows job checks local dependency resolution and native fixtures. Keep GPU and Studio results separate.
