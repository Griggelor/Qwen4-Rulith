# Flash-Next Vision / rocBLAS crash investigation — 2026-12-09

## Status

Release-blocking regression report for Test02-era build b11825-19ab5a5e6. User reported Qwen4 Q8 functional; Flash-Next EXL3 with vision fails. No private log, paths, prompts, machine identifiers or model bytes committed. Exact local executable/DLL hashes not yet available. Test03/04/05 share the audited rocBLAS runtime, not yet tested on this scenario. Do not claim all versions reproduce the crash.

## Observations

- Flash-Next EXL3 4.05, all six shards and F16 projector load; target context 262144, batch/ubatch 8192, Q8 KV, full GPU offload, lazy direct read, no speculative implementation. Model and image warmups complete.
- Actual long request enters first logged multimodal encoding at token position 69983, after text prefill. Windows exception 0xC0000005, rocblas.dll RVA 0xFD839B, worker stack contains Tensile::LoadLibraryFilePreload at RVA 0xD3C5A7. No explicit OOM. No evidence that later Q4R optimizations caused this.
- Actual Test02 Actions artifact 16182581707 downloaded, 148057040 bytes, SHA256 d19540d7769042703063451ac53d0b1d48066f8b1566fbfbc743ab8dc6583a9b; nested archive CRC and 292 manifest file hashes/sizes match. 150 rocBLAS library assets including 75 MessagePack databases. All 75 decode; root index contains 74 unique Placeholder references, all 74 matching .dat files present. Both gfx1151 packs present. SDK evidence pins rocm, core, devel, device and libraries to 10.2.0a20260925. Test05 audit artifact 16275170072 hash 91532baa144ef63ea326d42a3a0c72b09738d3ea9867a7ae9f6cd240ba0d5e37; its 153 entries covering rocblas.dll, rocBLAS library and two packs exactly match Test02 manifest. Longest relevant expected path at reported install location 151 chars, below 260, barring path overrides.
- Test02 rocblas.dll SHA256 fe6d120fe1d010b2214569945e40aa1872c636a4a29a050cfe80af880c322c93. PE exports identify LoadLibraryFile at RVA 0xD3C450 and LoadLibraryFilePreload at 0xD3C580 (stack return 0xD3C5A7). At 0xFD8295 call LoadLibraryFile with shared_ptr return storage [rbp-0x48]. At 0xFD8397 load that storage into r15, at exact crash RVA 0xFD839B read [r15+0x10] before validating r15. This is consistent with the unchecked pointer dereference in PlaceholderLibrary::loadPlaceholderLibrary in AMD source; not a dump proving the value of r15, nor proof which database failed. The observed fault is in host-side library loading, not demonstrated GPU kernel launch.
- Upstream [TheRock #7790](https://github.com/ROCm/TheRock/issues/7790), [Tensile PR #12335](https://github.com/ROCm/rocm-libraries/pull/12335), [TheRock PR #8371](https://github.com/ROCm/TheRock/pull/8371) document related missing/mixed library metadata and unchecked null-pointer failure. Their mixed build/fallback naming issue is not reproduced in our archive. [ROCm #15596](https://github.com/ROCm/rocm-libraries/issues/15596) documents Windows long-path issue; unlikely for reported direct path. Original Rulith v0.9.0 bootstrap pins the same SDK and copies library files from _rocm_sdk_devel. Original working local distribution identity and effective environment remain unknown.

## Next discriminating evidence

1. Preserve exact Test02 and original working backend. Verify actual local rocblas.dll and runtime manifest hashes, do not mix individual DLLs from different builds.
2. On real hardware use synthetic image, same model and projector, short text+image vs long text prefix+image, with original and Test02, same parameters. Keep existing chat/data private. If needed collect narrowly scoped TENSILE_DB=0x1020 (MessagePack/code-object loads), and Process Monitor file-open results for .dat on the crashing process; check actual ROCBLAS_TENSILE_LIBPATH and other runtime overrides. Use separate clean process per case. Determine exact failing pathname or parser failure before repair. The debug flag is diagnostic only.
3. If wrong external path, isolate to matching app-local catalog without global env modification. If exact local database loading fails, qualify a matched ROCm runtime or guarded loader fix with pinned provenance; no filename aliases or blind runtime mixing. Add native host-side database graph/decoder checks and hardware image regression to release gate. Successful --version alone is not model/vision validation.
4. Flash-Next text, vision and long-prefix image regression required before a general release. Continue research separately, no performance claim or fix asserted.

## Unresolved

No crash dump, actual operator runtime hashes, file-open trace, effective Studio environment or physical GPU available in this investigation. The crash mechanism is strongly supported, the initiating cause of the invalid library pointer remains unconfirmed. No engine behavior modified.
