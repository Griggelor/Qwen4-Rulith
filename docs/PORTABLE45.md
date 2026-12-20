# Test45 portable assembly

`research/test45/portable.py` is a developer-side Linux/Python 3.9+ assembly and static audit tool. It produces a single inner ZIP to extract into a fresh directory: select `hip` in Unsloth Studio and leave `.kpack` beside it. The user does not need this script or a separate engine download. It never writes to an installed engine. No Test45 artifact or release digest is pinned here until an actual build is available and verified.

The inputs are the published Test43 **outer** GitHub artifact ZIP and the flat native Test45 artifact ZIP from a successful Windows build. Obtain the native ZIP digest and build commit independently from the build's actual metadata; do not infer them from a branch name. `source45.json` must be byte-identical to the independently staged `work/source45.json`. The staged engine tree must be the one checked by the native recipe and match `research/test45/expected.json`. A freshly created flat ZIP of `work/internal` is also accepted; supply the SHA-256 of those exact ZIP bytes.

```sh
python research/test45/portable.py \
  --version 45 --runtime-outer Test43-Studio-gfx1151.zip \
  --native-outer Test45-internal-native.zip --native-sha256 "$NATIVE_SHA256" \
  --build-id "$BUILD_COMMIT" --source-json work/source45.json \
  --engine-root work/rulith/src/llama.cpp --output Test45-Studio.zip
```

The output path must not exist. The script checks the documented Test43 outer and inner SHA-256, every parent manifest payload, safe and unique ZIP paths, the native digest and exact member list, source inventory and upstream pins, source file bytes, embedded `Q4R_TEST45` and build ID, and the x64 PE imports and exports. It retains Test43's Studio launcher and path-fixing wrapper, runtime DLLs, kernel packs, licenses and notices, and replaces the eight built engine DLLs. The native `llama-server.exe` is checked as an x64 PE but is not installed over the Studio wrapper. It includes the Test43 manifest and new source inventory as provenance, writes a new payload manifest, reads the final archive back, and prints its size and SHA-256. It checks the staged engine's llama.cpp license and hipfire license and notice against the preserved copies. This is not a complete legal review of all dependencies, nor proof of dynamic-load closure.

Static packaging does not run Windows smoke tests. The manifest therefore reports Windows smoke, GPU, real models and Studio as `NOT_RUN`. Run the appropriate Windows smoke checks on the assembled output and record their evidence separately. A PE import audit cannot establish runtime compatibility, numerical parity, performance or device dispatch. Do not publish a release until native build, dependency closure, licenses and verification status are documented.

## Test44 rehearsal

`--version 44` explicitly accepts the historical Test44 native format and `Q4R_TEST44`; it cannot produce or claim a Test45 build. `--engine-root` is optional only for this historical rehearsal. On the downloaded Test43 and Test44 inputs, local assembly and output readback passed: 23 x64 PE files and 4,281 local import symbols. The resulting rehearsal ZIP was 149,878,958 bytes with SHA-256 `c2c82439a6682c0e85f9c8d279b812ec4915fbedb42a4003ba11684a3cf1a26e`. Its native ZIP SHA-256 was `adb28dcba94988b7459ff57c8184dc36a6272ab2eb9ca592ad962d6cd6e11515`, build ID `19af3656e00a77223b47c025076ea6fccc6bdcff`. The supplied source JSON was copied from that native ZIP for this rehearsal; an independent staged-source and license check was **NOT_RUN**. This output hash describes that one assembly; ZIP timestamps make subsequent output hashes potentially different. Windows smoke, GPU, real models and Studio were **NOT_RUN**.
