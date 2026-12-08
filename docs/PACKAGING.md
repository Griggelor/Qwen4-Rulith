# Runtime packaging investigation (P0)

Inspected upstream tools/make_runtime_bundle.py at d878c07985f02e554767f16305b27e32f7e2035a. The upstream full bundle includes app-specific manager, Brain components and embedded Python; do not package these. The backend subset needs more than bootstrap bin/hip: recursive PE import closure, ROCm DLLs, gfx1151 rocBLAS/hipBLASLt library assets, device .kpack files (relative to bin/hip as bin/.kpack), VC/OpenMP runtime and license/notice material. Keep required relative paths until verified against Unsloth. Upstream script's PE import closure does not by itself prove runtime-loaded assets are complete. Validate delayed/dynamic loading and actual GPU startup. Preserve upstream license notices; individual SDK and runtime redistribution rights pending. No installer, no manager and no model weights.

Next: inspect actual compiled tree and copy only authorized backend runtime dependencies; smoke-test on clean Windows and gfx1151. The existing CI does not upload binaries. Add artifact packaging only with explicit provenance and license review. No ZIP ready yet.

## Packaging implementation

scripts/stage_runtime.py reuses only the pinned upstream PE import/VS redistributable lookup helpers (does not invoke the full app bundler). Stages required engine DLLs, normal import closure, GPU libraries, all detected gfx1151 kpack assets and upstream notices. No System32 files copied; missing VC redistributables or unresolved imports fail staging. Generates hashes, SDK package versions, notice candidate inventory and a local ZIP. CI uploads JSON audit metadata only, not the binaries. Actual dynamic/delayed import closure, clean target startup and license mapping remain open. No claims of legal clearance from the presence of licenses.

Reference: AMD component licenses https://rocmdocs.amd.com/en/latest/about/license.html ; AMD Windows deployment guidance https://github.com/ROCm/rocm-install-on-windows/blob/develop/docs/conceptual/deployment-guidelines.rst ; VS redistribution terms https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution . Exact wheel/runtime terms and applicable VC licensing must be checked before publishing. Alternative if redistribution is blocked: engine-only build plus locally verified reuse of existing matching runtime dependencies, not yet implemented.

## OpenMP audit — 2026-12-08

The first staging run failed on libomp140.x86_64.dll despite a successful HIP build. The pinned upstream helper looks in the ordinary VC redist tree only. VS2022 LLVM OpenMP is documented under debug_nonredist, which Microsoft excludes from redistribution: https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution#visual-c-runtime-files . The fallback searches only the installed VS2022 x64 LLVM OpenMP utility directories, with numeric version selection and recorded origin/hash. It is for local CI inspection, never for a distributable ZIP. A successful staging audit with this fallback is STAGED_AUDIT_ONLY / BLOCKED_NONREDIST_OPENMP; no ZIP is created; binary upload remains disabled. No copying from System32, PATH or untrusted downloads.

Release alternatives are not yet selected: an independently licensed LLVM runtime with verified ABI, a separately benchmarked OpenMP-disabled build, or engine-only delivery that validates the user's compatible local runtime. Do not equate any of these with the original build until tested; all other SDK/VC license and runtime-closure gates remain open.

## Engine-only candidate and installed-runtime preflight

The pinned engine LICENSE and distribution NOTICE confirm MIT engine/Rulith and MIT/Apache-2.0 adapted components. This does not clear all linked runtime components. The new scripts/engine_candidate.py creates a **local runner candidate only**, copying exactly nine engine files and eight notice files, plus a runtime contract. SDK, OpenMP, VC DLLs and kernel packs are excluded from the payload and listed as local dependencies by path, size and SHA-256. All staged files must match the audit inventory before candidate creation; incomplete audit is rejected. This is not a distributable release or a complete ABI audit. Workflow still uploads JSON metadata only.

When a successful audit provides runtime-contract.json, the user can run the read-only preflight with Python 3.11+ (no compiler or ROCm SDK needed):

    python scripts/engine_candidate.py verify --runtime "C:\path\to\runtime" --contract runtime-contract.json

The runtime root must contain bin/hip and bin/.kpack in the audited layout. If pointing at another installation layout, do not rename or copy files to force a match. Exit code 0 means every listed dependency matches the staged build by exact hash; 2 means missing/different files. System imports, dynamic/delayed loading, ABI compatibility and GPU smoke remain separate gates. Never modify the installed Rulith folder. The checker prints file-relative names and statuses, not absolute local paths. Different hashes need separate evidence, not an automatic assertion of incompatibility. No local overlay installation yet; no binary uploaded. A Python installation is needed for this diagnostic script, not for the eventual native engine.
