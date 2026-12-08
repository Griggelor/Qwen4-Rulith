# Development status — 2026-12-08

## Current snapshot (supersedes historical entries below)

Phase P1: measurement infrastructure implemented and compiled; GPU evidence missing. P0 baseline build and local staging pass; distribution remains blocked. Q8_0 target unchanged.

| Gate | State / evidence |
|---|---|
| Pinned source and native HIP build | PASS — 48024309840, 48040549621 |
| Baseline staging and engine-only candidate | PASS — 48071141549, 18 fixture tests |
| Native PowerShell preflight fixture | PASS — 48060194391 |
| Graph-only instrumented build | PASS — 48060194398 |
| Graph + backend instrumented build | PASS — 48063122347, 4 patch tests and both patches applied |
| Benchmark and GPU timeline parser + active MTP counters | PASS — 48074980599, 16 fixture tests |
| Instrumented engine packaging + license evidence | PASS — 48071141625 |
| Dedicated existing-engine benchmark matrix and comparison | PASS — 48077674135, 25 fixture tests |
| Native isolated backend assembly | PASS — 48080044145 (9 scenarios including supplemental notice) |
| Engine-only diagnostic test artifact | Build/upload CI 48080044176 running; supplemental notice fixtures 48080044145 PASS |
| Full runtime redistribution / standalone ZIP | BLOCKED — standalone Microsoft OpenMP and exact SDK/runtime terms |
| Cache reuse/invalidation smoke client | PASS — 48083252420, 30 total client tests |
| Rulith launcher-faithful benchmark profile | PASS — 48084475335, 32 client tests |
| Updated MTP sidecar and cap 3/4 | PASS — 48085963793, 34 client tests; GPU NOT_RUN |
| GGUF model/head header preflight | Implemented; fixture tests pending |
| Installed runtime identity and match | NOT_RUN — user hardware required |
| Real GPU correctness, throughput, Unsloth, Flash-Next regression | NOT_RUN |

Current active task: verify new gated engine-only test artifact build and smoke; deliver for real hardware runtime preflight, local assembly and first Q8 benchmark. Use existing runtime read-only preflight and existing installed engine profiling if available. No user hardware measurements have been collected. No performance optimizations yet; no release or uploaded binaries.

See [START_HERE](START_HERE.md) for handover and [PACKAGING](PACKAGING.md) for delivery gates. source-lock.json baseline_status/availability are historical initialization labels, not current CI result; immutable pins unchanged to avoid unrelated rebuilds.

## Historical development log (chronological, statuses as observed at the time)

Phase P0. Repository initialized. Distribution revision and engine release candidate pinned; upstream manifest, build instructions, bootstrap and Qwen4 graph inspected. Source replay and verification passed in Windows CI. HIP build passed in Windows CI. No GPU benchmark or engine modification yet.

| Gate | State |
|---|---|
| Source identity of release candidate | PASS (manifest inspection) |
| Exact identity of installed engine | BLOCKED (local evidence unavailable) |
| Source replay in Windows CI | PASS (runs 48023922764 and 48024309840; verification step succeeded) |
| SDK availability, Windows build | PASS (manual run 48024309840, SDK/build step success; full log exceeded connector size limit) |
| Runtime redistribution/dependency closure | BLOCKED pending audit |
| Unsloth compatibility | NOT_RUN |
| GPU performance, correctness, stability | NOT_RUN |

Windows source-replay CI and opt-in HIP build workflow created in commit 17467fa2a2557f56de570cd1175fffa6c755981a. Push run [48023922764](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48023922764) completed successfully, with HIP build skipped. User manually dispatched [48024309840](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48024309840); source replay and SDK/build steps succeeded. No binaries uploaded or published.

Next: obtain CI run evidence and inspect errors, then resolve the pinned SDK and runtime packaging. Capture installed engine version, hashes and help privately. Verify current Unsloth integration contract and runtime packaging before distributing any ZIP. Then instrument long-context dispatch before patching.

Planned milestone versions (not released): v0.1.0-baseline, v0.2.0-qsa, v0.3.0-mtp, v1.0.0 after acceptance.

Scope decision (2026-12-08, user): primary model for development, benchmarks and acceptance is Unsloth Qwen4-35B-A3B Q8_0 GGUF. EXL3 5.05 is not currently available according to user and is deferred; no EXL3 milestone or release gate. Keep existing Flash-Next EXL3 support intact. Q8 performance targets unchanged but unverified.

Decision: use a pinned external upstream checkout plus isolated project patches initially rather than duplicating the whole engine tree. Revisit if the patch workflow becomes impractical. Source provenance stays explicit. Repository is public; no raw user handover/logs committed.

P1 preparation: direct benchmark client, measurement-contract tests and Windows client-test CI added. No end-to-end benchmark run yet. Backend packaging dependencies inspected (docs/PACKAGING.md); actual DLL/asset closure and redistribution still open. Manual HIP run 48024309840 completed successfully. Benchmark client run 48027248276: 7 tests passed (job log confirmed). These are client tests, not GPU tests.

P0 packaging audit workflow: rebuild pinned recipe, stage backend-only files and local ZIP, upload metadata only. No runtime redistribution until component/license audit. Tests and staging not yet executed at time of implementation. Full previous build log was too large to retrieve; use bounded log tails in the new workflow. No binary artifact was retained from the first build.

## Packaging audit follow-up

Run [48029930120](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48029930120): packaging unit tests, immutable source replay, pinned SDK 10.2.0a20260925 installation and all 395 Ninja build steps succeeded; staging failed solely on the reported missing bin/hip/libomp140.x86_64.dll. Audit metadata uploaded, no binaries published. Full job log inspected. The previous build is therefore confirmed, but no runtime ZIP is available.

The previous lookup only searched the regular VS redist tree. Microsoft's documentation lists LLVM OpenMP in the debug_nonredist utilities tree, which is not redistributable. Add a scoped x64 VS2022 fallback for local audit only, with numeric version selection, provenance and explicit BLOCKED_NONREDIST_OPENMP state. No archive is created with that DLL; metadata-only workflow remains unchanged. New tests cover regular candidate, audit-only path, numeric version sorting, wrong architecture, missing DLL and status. New Windows CI result pending. No engine source or flags changed.

Next: validate the new audit run; resolve distributable OpenMP dependency (e.g. independently licensed LLVM build with matching ABI and exact dependency name, or separately evaluated OpenMP-disabled build; no silent substitution). Alternatively, evaluate engine-only delivery with a validated existing compatible local runtime. All require explicit dependency/ABI, license and integration evidence. P0 release gate remains blocked; GPU tests not run.

Local source-resolution test evidence for b87699393a3023c09f05fa51eca6a9f84e961705: `python -m unittest -v test_runtime_sources.py` — 5 passed, 0 failures, 0 skipped, 0.012 s, Linux Python fixture environment. Both executed files were verified byte-identical to their Git blobs (926212a8bef26347c2617e1dde06461737996725 and 7e1733f9afcbeb45660d2e70e6b02420facb3a10). This is not a Windows or full staging test. Windows packaging audit [48038698684](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48038698684) observed in_progress; no additional build or staging PASS asserted.

## P0 engine-only candidate preparation

Added an exact allowlist candidate staging path and read-only installed-runtime hash preflight. Excludes SDK/VC/OpenMP and kernel pack payloads; includes upstream notices and records the local dependencies, source identity and limitations. CI candidate is local only; uploads metadata, no binary. Original runtime is never overwritten. Engine LICENSE and distribution NOTICE inspected at locked revisions. No claim that all linked binary components are redistributable.

Local fixture tests: python -m unittest -v test_engine_candidate.py, 5 passed, 0 failed, 0 skipped, 0.041 s on Linux. Exact tested Git blob hashes: 2bdbb9fd2823f5ceec47489139545003ba17b82a (implementation), 888fdc6f86e63117412e279dc142a624e149a901 (tests). Windows CI candidate, actual runtime match, ABI, GPU and Unsloth tests remain NOT_RUN at implementation. Existing run 48038698684 was still in progress when this work began. Next: inspect both audit runs, assess actual runtime contract and binary licensing, then decide test artifact delivery and QSA instrumentation.

## CI evidence and hardware preflight (2026-12-08)

Both audit runs completed successfully. [48038698684](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48038698684): 8 tests passed (0.061 s), source/build/staging passed, debug_nonredist OpenMP detected, no ZIP. [48040549621](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48040549621): 13 tests passed (0.283 s), source/build/staging/candidate/runner dependency verification passed; EXACT_DEPENDENCY_MATCH refers only to the same staged runner files, not user hardware. Job logs inspected. Only metadata artifact [16159659941](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48040549621/artifacts/16159659941), expires 2026-12-15; no binaries retained. Native read-only hardware/Test-Runtime.ps1 and fixture workflow added; Windows tests pending at commit. User runtime, ABI, GPU, Unsloth and binary redistribution gates remain open. P1 source findings and measurement plan in docs/QSA_DIAGNOSTICS.md. No performance changes or claims.

## First P1 engine instrumentation

Native preflight run [48053457447](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48053457447) printed PASS for exact match, mismatch, traversal and empty contract but exited 1: the last expected negative child status leaked through the Actions wrapper. Added explicit exit 0 only after assertions and cleanup. Rerun pending. Graph diagnostics are now implemented as an isolated exact-anchor source patch (seven edits, source SHA-256 from the pinned replay manifest); all anchors were checked for unique matches in the full pinned fork file. New separate Windows workflow verifies original upstream before patching, tests patch logic and builds HIP, uploads only provenance metadata. Baseline workflow unchanged. Q4R_TRACE_GRAPH=1 enables logs; graph construction only, not actual GPU kernel dispatch or timing, and no policy/threshold changes. No tests/build of this new patch claimed yet. Binary delivery and hardware tests remain blocked/not run.

## Backend Attention dispatch instrumentation

Preflight regression [48060194391](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48060194391) PASS. Original graph-only build [48060194398](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48060194398) still in progress at inspection. Added second exact-anchor patch for ggml/src/ggml-cuda/fattn.cu, SHA-256 from the immutable upstream replay manifest; all four edit anchors uniquely matched the pinned fork source. Host dispatch trace Q4R_TRACE_BACKEND=1 reports fused gather tile, QSA, tile, vector or MMA-F16 route, tensor geometry/cache types and mask/index flags. Bounded to first 128 host dispatches per route per process, thread-safe relaxed atomic counter; no GPU synchronization, no tensor/prompt dumps, no routing changes. GPU graph replay may bypass host dispatch; counts are samples, not kernel launch counts or latency. Run each comparison in a fresh process, optionally isolate graph-disabled diagnostic runs from production timing. Added allowlisted backend source to patch applicator and source-path test; separate trace workflow applies both patches after pristine source verification. New tests/build pending. No timing claims or binary delivery yet.

## P1 existing GPU timeline integration

Graph-only build [48060194398](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48060194398) completed PASS. Combined backend build [48063122347](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48063122347) in progress at inspection. Inspected pinned ggml-cuda.cu lines 2630–2781, 2874–3029, 4668–4677 and 7619–7769. Existing STRIX_GPU_TIMELINE includes timestamp kernels in HIP graphs and sampled readback; existing STRIX_NODE_TIMING synchronizes and needs disabled graphs. Reuse these instead of creating redundant GPU instrumentation. Added strict timeline parser, five fixture test cases and hardware profiling guide (benchmarks/PROFILING.md). Existing benchmark test workflow triggered. Tests not yet run at commit. No additional GPU source change, no GPU performance data, no binary publication. Hardware run requires matching installed engine functionality or test package. The actual engine-only distribution approval remains open.

## Instrumented candidate delivery audit and documentation refresh

[48063122347](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48063122347) job 147466055597: four patch tests passed (0.005 s), both source patches applied, SDK/build and metadata upload passed. [48068491489](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48068491489) job 147484713281: 12 tests passed (0.006 s), including five timeline parser fixtures. Job logs inspected. Added instrumented build staging, candidate dependency self-check, license evidence collection and five new fixture tests. No binary upload. Pinned upstream tree has additional jsonhpp, cpp-httplib and hash vendor licenses; HIP CMake links hip::device/hip::host/rocBLAS/hipBLAS and forbids GGML_STATIC, but compiled device code and static subcomponents still require provenance. AMD license overview distinguishes components, and legacy HIP deployment guidance is not blanket clearance for the exact TheRock nightly. Collector reads additional license texts and hash-verifies SDK notice candidates; no approval asserted. New CI pending. Consolidated README and docs/START_HERE.md; history retained below snapshot.

## Native isolated hardware assembly

Both new packaging runs (48071141625 and 48071141549) observed in_progress. No new build result or license approval. Implemented hardware/New-TestBackend.ps1 plus Windows fixture tests in hardware/test-new-backend.ps1, no Python/SDK required for local assembly. Exact schema-1 payload/dependency contract; verify sources before write, verify copies, use new sibling temporary directory and non-overwriting directory move, reject source overlap and reparse points. Only locally authorized dependencies and candidate; no binary uploaded, no install or launch. Added native assembly to short Windows preflight workflow. Tests pending. This is not yet a distributable candidate; the existing eight-notice allowlist must be updated for any additional required notices. No GPU or performance change.

## Hardware assembly validation and first existing-engine baseline

[48072446141](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48072446141) job 147498575036 PASS: original PowerShell preflight plus isolated assembly fixture tests, log explicitly confirms all eight assembly checks. CI packaging runs 48071141625 and 48071141549 still in progress at inspection. No new distribution clearance. Source inspected: pinned tools/server/server-common.cpp lines 138–158 emits timings.draft_n/draft_n_accepted iff draft tokens generated. Benchmark schema 2 checks presence, range and consistency with declared MTP mode; reports per-request and aggregate acceptance, aggregate actual output tokens per decode time. Four new client fixture tests pending. Counters do not prove head identity or fixed cap. Pinned server-context.cpp lines 1686–1765 already implements time/token adaptive draft cap for multiple active conversations, but skips single-slot in spec_adapt_done; do not assume STRIX_SPEC_ADAPT=1 adapts a single-slot workload. Reuse its ideas later only after measurements. External licensing references: AMD ROCm 10.1 component table and LLVM compiler-embedded object-code exception support the direction of engine-only delivery without distributing SDK/VC/OpenMP DLLs; exact artifact provenance and notice terms remain pending. No new binary workflow or GPU patch. Existing engine baseline can begin now without a new ZIP; operator must provide local runtime identity and dedicated server/corpus. No measured throughput.

## Existing-engine hardware matrix and concrete artifact inspection

Baseline run [48071141549](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48071141549), job 147493991712, PASS: 18 tests (0.286 s), native build, staging audit-only, local candidate and exact runner dependency match. Downloaded and inspected metadata artifact [16172964237](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48071141549/artifacts/16172964237), SHA256 e9e60e3e7c5e5d0d28a50ddd8090b268e932354052cf3246a7495e6f46e9b349, expires 2026-12-15. Actual inventory 282 files, nine engine binaries, two gfx1151 kpacks (blas_lib, solver_lib), no normal unresolved imports, SDK wheels 10.2.0a20260925, 21 SDK notice candidates, GGML_OPENMP_ENABLED=ON, nonredistributable standalone libomp140.x86_64.dll from VS 14.44.35112; no binaries in archive. No GPU/ABI/license clearance. [48074980599](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48074980599), 16 client tests PASS (0.006 s). Combined build 48071141625 was still running during inspection; earlier tests/source/patch steps pass.

Added benchmarks/run_matrix.py: content fingerprinting, dedicated local process per MTP mode, exact context/client checks, explicit pinned server flags and environment control, private logs, partial state, no model changes. Four fixture tests pending. Optional isolated environment experiments gather, MTP-QSA, threshold and IndexShare after baseline; none modifies engine sources or defaults. Pinned common/arg.cpp and common/speculative.cpp verify CLI spellings including draft-mtp and none. Historical installed engine may differ. No user hardware execution or speed claim. See benchmarks/README.md. Distribution remains blocked pending actual instrumented evidence.

## Matrix comparison and Windows path regression

Run 48077319510: 19/20 fixtures passed; test_shards_and_content_identity compared Windows 8.3 TEMP path RUNNER~1 to canonical runneradmin path. Fixed test to compare resolved paths; no shard discovery behavior changed. Added compare_matrix.py plus five fixture tests: report digest, complete measured grid, same model/head/corpus/settings and exact prompt hashes, unprofiled, explicit engine identity change, greedy divergence review. Recomputes rates from token counts and timing fields; no promotion. New CI pending. No new GPU measurements or binary delivery.

## Reviewed instrumented audit and limited engine-only delivery gate

[48077674135](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48077674135) job 147516876035: 25 benchmark fixtures PASS (0.038 s). [48071141625](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48071141625) job 147493992760: 4 patch tests and 18 packaging tests PASS; source replay, both patches, HIP build, staging audit-only, candidate, dependency self-check, license collector and upload all PASS. Downloaded [artifact 16175159200](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48071141625/artifacts/16175159200), ZIP SHA-256 277da8b14ef740c20deedfcf72ce1299374ee75aa192751f1854977bd90d0c08 confirmed, expires Dec 15. 282 inventory files, 265 dependencies, no missing normal imports. All 265 dependency entries equal baseline audit (including origin, size, hash), all 21 SDK notice candidates decoded as text. Graph patch after SHA de1e99c1360dee92b084be8ca65bd327dd95f25391c4c2c1272aea7644abdb65 and backend f1ca07ba4e4a38e003ceb2b3cc5b57e342475b70f9a8de47929a1bd16378b26d. Actual instrumented contract SHA e74a2148567a3d307fff171862f89330214e902adb3fd8d7c3eefadeb1e2a260. No binary retained in these audits.

Decision: narrowly scoped engine-only diagnostic test artifact, not release or full runtime distribution. Review of pinned MIT/Apache sources, additional actual upstream license texts, SDK notice candidates and contemporaneous TheRock 2026-09-25 source-license references for LLVM/AMD device libs/HIP CLR supports this limited direction; exact nightly source mapping not established. All standalone SDK/VC/OpenMP DLLs and kernel packs excluded. Policy binds source/patch, dependency, notice and SDK fingerprints to audited run; source notice reference texts checked by git blob SHA, TLS linkage excluded, linker library basename evidence recorded, version smoke with local runner runtime before upload. Source references included, supplemental license evidence preserved in candidate and local assembly. No silent policy bypass; if a gate fails, no binary artifact. No stable release tag, full runtime still blocked, GPU/ABI/Unsloth acceptance not run. Export fixture tests and additional native assembly scenario pending. New CI started by commit; no new artifact asserted yet.

Gated delivery workflow [48080044176](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044176) observed in_progress at 292279f312561db699b83606be1577571ea43e53; native assembly regression [48080044145](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044145) queued. Earlier exporter commit 142bfff840a51fa1cd248d5902e8e92b9cf94616 triggered metadata-only builds 48079832696 and 48079832548; neither is the new delivery workflow. No binary upload result yet. Preflight can use runtime-contract.json from reviewed artifact 16175159200 now. User runtime and GPU data still NOT_RUN.

## Actual artifact re-verification and hardware preflight kit

[48080044145](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48080044145) job 147525305134 PASS: native preflight and nine assembly checks including supplemental notice. Delivery CI 48080044176 job 147525306073: patch/export fixture tests, replay and patches passed; HIP build still in_progress when inspected. Re-read real audit ZIP 16175159200 locally: archive SHA and runtime contract SHA match recorded values, recomputed all seven policy fingerprints and both patch hashes, 265/265 dependency paths satisfy assembler grammar. Reference notice texts independently fetched from pinned upstream blobs; all three match policy text and Git blob identifiers. These are offline evidence checks, not a new binary or link/ABI/GPU test. Runtime required dependency bytes 261236467. Prepared downloadable read-only preflight kit in chat (exact Git blob 5c18c6b741e9c51e2402fa10b561ead8099e2af8, real contract, instructions and checksums; ZIP SHA-256 ade7867bd55a09bcf0910b10352a7fe0ed808528ee14816a0a23cb4a5dd211b7). No binary included. Official release v0.9.0 identified as possible independently obtained matching runtime; not yet tested and no installation requested. See hardware/README.md. User preflight result and real GPU measurement remain NOT_RUN. No new build workflow or source patch.

## Cache correctness client

Run 48082166311 PASS (native preflight regression). Delivery 48080044176 still building at inspection. Pinned server-context.cpp lines 6183–6235 and 6380–6464 show exact prefix selection, optional shifted cache reuse, checkpoint rollback/fallback, invalidated checkpoint erasure and cache counters; server-schema.cpp defines n_cache_reuse. Added cache_smoke.py and five mock-based fixtures: identical prompt, append and interior token edit, cold reference and warm output hash comparison, upper bound on cached prefix, counts and draft activity validation, distinguish legitimate no-reuse from output divergence. No productive server use, no token/prompt persistence. Actual hardware test NOT_RUN. New benchmark CI pending. No new HIP build or engine behavior change.

## Correct benchmark baseline to pinned Rulith launch gates

[48083252420](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48083252420), job 147536691539: 30/30 fixture tests PASS (0.055 s), all five new cache checks. Delivery CI 48080044176 still running during inspection. Found actual configuration defect: schema-1 matrix cleared selected inherited overrides but did not restore original Rulith HIP_GATES (24) and HIP_QSA_GATES (14), which pinned manager.py lines 38–78, 882–898, 1728–1860 explicitly enables. Thus the original baseline could omit critical QSA paths and could not be treated as equivalent to the tuned Rulith engine. Verified exact gate values and pinned CLI spellings; schema 2 now restores full gates, clears inherited LLAMA/GGML/STRIX/Q4R flags, default ubatch 2048, threads 16, poll 0, fit off, pinned cache/checkpoints, draft p-min 0, fixed cap, direct-read, Q8 target KV/F16 draft KV; no decode Q6K twins. MTP-only gates omitted when off. Explicit ablations no-gather, no-mtp-qsa (dependent IndexShare off), no-indexshare, min1 vs min128 without share. Comparator rejects legacy schema and unexpected control declarations. Two new fixture methods and updated tests pending. No new HIP build, engine patch, or hardware measurements. Upstream Q4_K_M short-context figures are not Q8/200K acceptance evidence. User's actual production launch config remains unknown; this is a controlled profile, not an assertion of equivalence.

## Official December 7 MTP update and controlled head-only A/B

[48084475335](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48084475335), job 147541121716: 32 tests PASS (0.059 s), including full launch profile and rejection of legacy/control drift. Delivery run 48080044176 still compiling at inspection, no artifact. Checked official Qwen commit e45bb9529f2e6c3f4c2c91984926a3e1619f296d and Unsloth GGUF update 9bf175881f7277a5721b020e78d42b0983b07cb1 plus MTP README. Better later-position acceptance motivates explicit fixed3/fixed4 follow-up, not a new default or hardware result. Commit 9d460f76dc27288cc4ad43593614f6b58e5fce9c adds cap choices, controlled head-only comparison, output head identities and two new fixture methods. Keep same target bytes, do not graft model; separate updated sidecar preferred, exact hash/revision and runtime compatibility unverified. External B200 UD-Q4_K_XL 8K figures are not our acceptance evidence. No new HIP build or engine patch. See benchmarks/README.md.

MTP extension regression [48085963793](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48085963793), job 147546403678: 34/34 tests PASS (0.077 s), explicit head-only A/B and longer caps confirmed by fixture logs. Delivery job 147525306073 still compiling at inspection, no artifact. No hardware run.

## GGUF header gate and additional completed audits

Runs 48079832696 (job 147524548665) and 48079832548 (job 147524548132) PASS: 23 packaging tests each, instrumented run also 4 patch tests, build/stage/candidate and exact CI dependency check, metadata only. Gated delivery 48080044176 still building at inspection. Rechecked actual bootstrap BUILD path = TREE/build, matches export workflow. Pinned upstream manager.py lines 788–865, 1243–1246 identifies Qwen4 by qwen4exp shape (40 trunk layers, 2048 embedding, 16/2 heads), sidecar needs appended prediction layers; pinned llama.h defines MOSTLY_Q8_0 = 7. Added bounded metadata-only model/head preflight and four fixture tests, integrated before large file hashing. Reject known incompatible architecture/shape/quantization declaration, identical model/head file, missing head layers and malformed metadata. Header evidence only, not actual tensor/weight verification or proof of official revision. Reconfirmed Unsloth official update discussion https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/discussions/66; MTP directory lists Q8_0 sidecar, but direct file metadata and exact revision/SHA unavailable at recheck. Do not equate name with compatibility. No HIP rebuild or GPU run. Next gate actual delivery and operator runtime preflight.
