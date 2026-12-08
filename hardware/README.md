# Windows hardware preflight

The CI metadata artifact contains runtime-contract.json; it does not contain binaries.
Download [runtime-audit-metadata](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48040549621/artifacts/16159659941) and extract it. Run from Windows PowerShell 5.1 or later:

    powershell.exe -NoProfile -File .\Test-Runtime.ps1 -HipDirectory "C:\path\to\existing\hip" -Contract ".\runtime-contract.json"

Point directly at the existing folder containing llama-server.exe, regardless of its name. The expected kernel pack location is the sibling .kpack directory, as in the pinned Rulith bundle. The script does not copy, overwrite, launch or download anything. It outputs JSON with counts, mismatches and the installed server hash; no absolute paths or prompts. No Python or SDK needed.

Exit 0 = exact hash match for all listed local dependencies; 2 = differences or missing files; 1 = invalid input/unreadable file. Different hashes are not proof of ABI incompatibility. Exact hashes are not proof of runtime/GPU compatibility. No binary distribution, no model loading and no changes to Unsloth at this stage. Existing installation may be used normally.
