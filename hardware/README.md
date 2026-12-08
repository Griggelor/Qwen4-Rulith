# Windows hardware preflight

The CI metadata artifact contains runtime-contract.json; it does not contain binaries.
Download [runtime-audit-metadata](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48040549621/artifacts/16159659941) and extract it. Run from Windows PowerShell 5.1 or later:

    powershell.exe -NoProfile -File .\Test-Runtime.ps1 -HipDirectory "C:\path\to\existing\hip" -Contract ".\runtime-contract.json"

Point directly at the existing folder containing llama-server.exe, regardless of its name. The expected kernel pack location is the sibling .kpack directory, as in the pinned Rulith bundle. The script does not copy, overwrite, launch or download anything. It outputs JSON with counts, mismatches and the installed server hash; no absolute paths or prompts. No Python or SDK needed.

Exit 0 = exact hash match for all listed local dependencies; 2 = differences or missing files; 1 = invalid input/unreadable file. Different hashes are not proof of ABI incompatibility. Exact hashes are not proof of runtime/GPU compatibility. No binary distribution, no model loading and no changes to Unsloth at this stage. Existing installation may be used normally.

## Local assembly of a future authorized candidate

Only after a candidate has been explicitly cleared for delivery (or built locally for authorized use), use the native assembler. This is not a download, release or GPU test. The candidate must be extracted into its own directory, including runtime-contract.json; the existing HIP runtime and its sibling .kpack must be locally available and authorized for this use.

    powershell.exe -NoProfile -File .\New-TestBackend.ps1 -Candidate "C:\candidate" -ExistingHip "C:\existing\bin\hip" -Destination "C:\test\q4r"

The destination must not exist; its parent must exist. It must not overlap the original HIP folder, its .kpack folder or the candidate. It copies only contract-listed, exact SHA-256/size-matching files into a temporary sibling directory, rechecks all copies, then moves that directory into place. It rejects missing, mismatched, unlisted payload, traversal, reparse points and existing destinations. It does not copy arbitrary files from the original directory, modify Unsloth, start any model, install dependencies, or authorize redistribution. Schema-1 candidates have nine engine files and eight original notices. Gated diagnostic deliveries additionally include one explicitly allowlisted supplemental notice, checked and preserved by the assembler. A successful result is ASSEMBLED_LOCAL_UNTESTED. Test directly on real gfx1151 before adding the new bin/hip folder to Unsloth. GPU startup and dynamic dependencies remain unverified. Keep the existing backend selectable and delete only the separate test folder for rollback.

The new candidate delivery workflow attaches a separate engine-only artifact only after exact policy checks, version smoke and successful build. Do not use any incomplete artifact. See docs/ENGINE_TEST_NOTICES.md and docs/STATUS.md. The metadata contract is not itself an engine binary.
