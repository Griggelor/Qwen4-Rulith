# Windows hardware preflight

The CI metadata artifact contains runtime-contract.json; it does not contain binaries.
Download [graph-trace-build-metadata](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48071141625/artifacts/16175159200) and extract runtime-audit/runtime-contract.json. Run from Windows PowerShell 5.1 or later:

    powershell.exe -NoProfile -File .\Test-Runtime.ps1 -HipDirectory "C:\path\to\existing\hip" -Contract ".\runtime-contract.json"

Point directly at the existing folder containing llama-server.exe, regardless of its name. The expected kernel pack location is the sibling .kpack directory, as in the pinned Rulith bundle. The script does not copy, overwrite, launch or download anything. It outputs JSON with counts, mismatches and the installed server hash; no absolute paths or prompts. No Python or SDK needed.

Exit 0 = exact hash match for all listed local dependencies; 2 = differences or missing files; 1 = invalid input/unreadable file. Different hashes are not proof of ABI incompatibility. Exact hashes are not proof of runtime/GPU compatibility. No binary distribution, no model loading and no changes to Unsloth at this stage. Existing installation may be used normally.

## Local assembly of a future authorized candidate

Only after a candidate has been explicitly cleared for delivery (or built locally for authorized use), use the native assembler. This is not a download, release or GPU test. The candidate must be extracted into its own directory, including runtime-contract.json; the existing HIP runtime and its sibling .kpack must be locally available and authorized for this use.

    powershell.exe -NoProfile -File .\New-TestBackend.ps1 -Candidate "C:\candidate" -ExistingHip "C:\existing\bin\hip" -Destination "C:\test\q4r"

The destination must not exist; its parent must exist. It must not overlap the original HIP folder, its .kpack folder or the candidate. It copies only contract-listed, exact SHA-256/size-matching files into a temporary sibling directory, rechecks all copies, then moves that directory into place. It rejects missing, mismatched, unlisted payload, traversal, reparse points and existing destinations. It does not copy arbitrary files from the original directory, modify Unsloth, start any model, install dependencies, or authorize redistribution. Schema-1 candidates have nine engine files and eight original notices. Gated diagnostic deliveries additionally include one explicitly allowlisted supplemental notice, checked and preserved by the assembler. A successful result is ASSEMBLED_LOCAL_UNTESTED. Test directly on real gfx1151 before adding the new bin/hip folder to Unsloth. GPU startup and dynamic dependencies remain unverified. Keep the existing backend selectable and delete only the separate test folder for rollback.

The new candidate delivery workflow attaches a separate engine-only artifact only after exact policy checks, version smoke and successful build. Do not use any incomplete artifact. See docs/ENGINE_TEST_NOTICES.md and docs/STATUS.md. The metadata contract is not itself an engine binary.

## Current preflight and alternate dependency source

Reviewed instrumented contract SHA-256 e74a2148567a3d307fff171862f89330214e902adb3fd8d7c3eefadeb1e2a260, 265 local dependencies, from audit 48071141625 artifact 16175159200 (expires 2026-12-15). All 265 match baseline. Verify against existing HIP folder now, without waiting for engine delivery. Share only JSON report. Do not copy mismatched files or replace the productive backend. All contract dependency paths fit the assembler's explicit path grammar (offline check).

Official Rulith [v0.9.0 release](https://github.com/rulith-dev/rulith-inference/releases/tag/v0.9.0), published 2026-12-04, reports engine a789d3064 and ships its runtime via installer Rulith-Inference_0.9.0_x64-setup.exe, SHA-256 722b767bd27ccd4fccadfc4c93ca99f388de83e69e7df49998850f9c85d000fd (release asset metadata). This is a potential separately obtained source, NOT proven identical to our runtime contract. Upstream documentation says normal upgrade replaces runtime, so do not install over the active instance. If needed, obtain and inspect a separate authorized copy of the official runtime, then run the same read-only hash preflight on its runtime/bin/hip folder. No alternative runtime has been downloaded/installed/tested here. Differences require specific compatibility evidence; do not weaken the gate.
