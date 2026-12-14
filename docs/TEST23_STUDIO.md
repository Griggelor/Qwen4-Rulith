# Test23 pool-fused · Windows gfx1151

Test22 completed 14 Studio generations with 3284 tokens, 91437.878 ms generation time, 1444 verification rounds and 1826/2888 accepted drafts. That is 35.92 tokens/s and 63.32 ms/round. A subset of 714 continuous three-token rounds averaged 47.75 ms target decode and 11.05 ms draft. The 45 ms goal requires a 28.9% reduction in total generation time per round. Measure both latency and acceptance.

## Scope

Reproduce the exact 39 Test22 file hashes before touching two files. Keep MTP depth 2, the presence adjustment, Q8_0 and the existing post-image fresh-key path. Keep the Test21 rank cache excluded. Compare [upstream Qwen4](https://github.com/ggml-org/llama.cpp/blob/master/src/models/qwen4exp.cpp) and [Crucible](https://github.com/jaedync/crucible-strix-halo/blob/main/CHANGELOG.md). Persistent pooling depends on correct invalidation after image positions, rewind and restore. This experiment retains no key data across steps.

The RDNA3.5 backend already recognizes four-row mean pooling. Extend its matcher to include RMSNorm, weight, IMRoPE and the final F16 conversion for eligible fresh keys with three queries. With 31680 blocks, avoiding three temporary F32 write/read pairs removes about 97 MB of logical tensor traffic per eligible layer. This is a byte count, not measured DRAM traffic or a time prediction.

Q4R_EXPERIMENTAL_POOL23=1 opts in. Require an exact graph, compatible shape and non-overlapping inputs. Each participating layer on each worker thread/device first compares every output bit against the existing GPU path outside capture, keeping the original result. A mismatch disables the candidate there. Q4R_POOL23_CHECK carries one pair of diagnostic event times. Q4R_POOL23_RUN indicates subsequent dispatch. Absence of RUN leaves acceleration unconfirmed. Single-probe times are unsuitable for extrapolating end-to-end speed.

## Evidence

Source review and local graph fixture syntax PASS. CI build pending. GPU parity, dispatch, stability and 45 ms NOT_RUN.

Test23 launcher host policy PASS. One pool-fused profile selects fresh score, MTP presence and guarded pooling. Retain the graph setting and reject inherited rank-cache switches. Windows and GPU results pending.

Initial Windows fixture failed in Python setup before launching the child. Restored the original environment filter and kept the explicit Pool23 conflict check. Local benchmark evidence tests PASS (24). The parser separates probes, active layers and summed generation time per verification round. A Test22 replay with a synthetic profile header recovered 63.32 ms/round and correctly reported no pool dispatch.

Test23 [engine run 49335827293](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49335827293) passed the Linux server build, target/MTP graph checks, and cross-platform staging of 39 files. Manifest SHA-256 `e5930e0a559759438e2670b653f736c2b690f7e2de3d24a9bc41663d273801fa`. The [launcher retry](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49336570218) passed native process checks. Benchmark client CI passed 312 tests. Local CPU replay of the HIP function body matched 18,043,008 synthetic F16 values across four block counts with contraction disabled. Local packaging fixtures passed 40 tests. Native build pending. The portable workflow requires successful export before obtaining the artifact ID, size and digest.

## One Studio run

Keep the Test22 setup with the long image conversation, Qwen4-35B-A3B Q8_0, embedded MTP depth 2, one slot and unchanged sampling. Use the same context and similar generation length. Keep one ordinary server log. The profile marker confirms selection only. Look for Q4R_POOL23_CHECK with equal=1 followed by Q4R_POOL23_RUN in target layers. A mismatch or a ROCm error requires review. Compare total Q4R_REQUEST gen_ms divided by total verifies, reporting tokens/s and acceptance separately. The initial comparison cost is included. No second diagnostic profile is needed.

Local profile package checks PASS (6). The initial portable workflow stopped at the CPU fixture before extraction.

The Linux CI host declares rsqrtf in its math headers. Named the local CPU substitute q4r_host_rsqrtf. Four local replay sizes passed again. No engine change. Rebind the profile to the qualified retry.

Linux CI passed the four CPU arithmetic cases and 40 portable fixtures. The [portable retry](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49337945380) waits for the native engine. The pool-fused parent pin now selects this retry. Physical GPU results pending.
