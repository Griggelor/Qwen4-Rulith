# Test23 pool-fused · Windows gfx1151

## Device result · 2026-12-15

**Hold Test23. Use [Test22](TEST22_STUDIO.md) as the baseline.** The first full-output comparison failed in all ten target layers and in the MTP layer. The engine kept the original output and disabled subsequent fused dispatch for those layers. The log has no Q4R_POOL23_RUN. The equality flag only indicates at least one differing bit per layer. It gives no location, magnitude or cause.

The nine requests completed 1,183 rounds in 74,386.464 ms of generation, yielding 2,706 tokens at 36.38 tokens/s. MTP adjusted both positions and accepted 1,514 of 2,366 drafts (63.99%). The measured 62.88 ms/round includes the initial probes. The 0.44 ms difference from Test22 cannot be attributed to fusion. There is no evidence for the 45 ms target.

Across 870 rounds in 18 continuous windows (three rows per pass, positive draft time, gap below 10 ms), target decode averaged 47.15 ms, drafting 10.73 ms, catch-up 1.98 ms and sampling 2.06 ms. Reference event times on layers 3, 7 and 40 were negative, so skip kernel speed estimates. The parser records INVALID_POOL_TIMING separately from F16_MISMATCH. Further diagnosis needs the first differing element and intermediate values before and after normalization and rotation. No repeat of this binary is needed.

## Archived build

[Original Studio package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49338047202/artifacts/16785598374). GitHub sign-in may be required. Scheduled expiry 2027-01-13.

Extract both ZIP layers into a separate directory. Keep `hip` and `.kpack` side by side. Select the new `hip` directory in Unsloth Studio, then reload the model. Keep Test22 available as a fallback.

## Original comparison protocol

Keep the Test22 setup with the long image conversation, Qwen4-35B-A3B Q8_0, embedded MTP depth 2, one slot and unchanged sampling. Use the same context and similar generation length. Keep one ordinary server log. The profile marker confirms selection only. Look for Q4R_POOL23_CHECK with equal=1 followed by Q4R_POOL23_RUN in target layers. A mismatch or a ROCm error requires review. Compare total Q4R_REQUEST gen_ms divided by total verifies, reporting tokens/s and acceptance separately. The initial comparison cost is included. No second diagnostic profile is needed.

## Baseline

Test22 completed 14 Studio generations with 3284 tokens, 91437.878 ms generation time, 1444 verification rounds and 1826/2888 accepted drafts. That is 35.92 tokens/s and 63.32 ms/round. A subset of 714 continuous three-token rounds averaged 47.75 ms target decode and 11.05 ms draft. The 45 ms goal requires a 28.9% reduction in total generation time per round. Measure both latency and acceptance.

## Scope

Reproduce the exact 39 Test22 file hashes before touching two files. Keep MTP depth 2, the presence adjustment, Q8_0 and the existing post-image fresh-key path. Keep the Test21 rank cache excluded. Compare [upstream Qwen4](https://github.com/ggml-org/llama.cpp/blob/master/src/models/qwen4exp.cpp) and [Crucible](https://github.com/jaedync/crucible-strix-halo/blob/main/CHANGELOG.md). Persistent pooling depends on correct invalidation after image positions, rewind and restore. This experiment retains no key data across steps.

The RDNA3.5 backend already recognizes four-row mean pooling. Test23 extends its matcher to include RMSNorm, weight, IMRoPE and the final F16 conversion for eligible fresh keys with three queries. With 31680 blocks, avoiding three temporary F32 write/read pairs removes about 97 MB of logical tensor traffic per eligible layer. Actual DRAM traffic and elapsed time require hardware measurements.

Q4R_EXPERIMENTAL_POOL23=1 opts in. Require an exact graph, compatible shape and non-overlapping inputs. Each participating layer on each worker thread/device first compares every output bit against the existing GPU path outside capture, keeping the original result. A mismatch disables the candidate there. Q4R_POOL23_CHECK carries one pair of diagnostic event times. Q4R_POOL23_RUN indicates subsequent dispatch. Absence of RUN leaves acceleration unconfirmed. Single-probe times are unsuitable for extrapolating end-to-end speed.

## Evidence

[Test23 profile run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49338047202) built one Windows x64 gfx1151 ZIP. Launcher, native startup and packaging PASS. Test22 source comparison confirms the only changes are qwen4exp.cpp and ggml-cuda.cu. GPU results are recorded above.

- [Engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49335827293) passed the Linux server build, graph fixture, Windows HIP build and cross-platform SHA-256 verification of 39 source files. Source manifest `e5930e0a559759438e2670b653f736c2b690f7e2de3d24a9bc41663d273801fa`.
- [Launcher](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49336570218) passed the Windows argument, environment and process lifetime fixtures. [Benchmark client](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49336570063) passed 312 tests.
- [Portable build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49337945380) passed 56 Linux portable tests and a CPU simulation of the HIP kernel body with 18,043,008 synthetic F16 values across four block counts. Host simulation disables FP contraction and cannot reproduce GPU intrinsic behavior.
- The profile passed the 50-case Windows probe and the parent payload hash comparison. Independent download verification passed for both ZIP digests, the embedded manifest, all 297 payload hashes and all 292 preserved parent file hashes. The HIP library contains the CHECK, RUN and SKIP markers.

## Checksums

- GitHub download (149786163 bytes) `sha256:29542d10debd8c0244111cef69fccdea57ed41ddef7031efeb853b143d64503c`
- Inner profile ZIP (149785947 bytes) `sha256:b14a47bec087c2c1debe26e898510902c33dfe91686f9a155dab55a8a06134a6`
