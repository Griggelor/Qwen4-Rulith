# Test24 verify-rms · Windows gfx1151

## Why the change

The Test23 AMD code object in the shipped HIP DLL shows a rounding difference in the RMS sum of squares. In the 256-thread scalar reference the first XOR exchange feeds a separate FP32 add. In the Test23 kernel the peer receives a rounded square but the local square is contracted into the first butterfly add. For example, the quarter starting at channel zero uses a multiply at 0x5c4, a lane exchange at 0x5dc, then a dual FMAC at 0x604. The reference uses an FP32 add at 0x318. The final conversion also emitted mixed half-output instructions in Test23.

The deterministic CPU witness in `research/test24_verify/rounding.cpp` uses identical half inputs, explicit FMA only for the first local square/add and FP contraction disabled elsewhere. Across 31,680 synthetic rows, 1,148 RMS scales and nine unrotated half values differed. The first example was row 181, channel 113, 0x382b vs 0x382a. This establishes a mechanism for mismatches. The Test23 log lacks intermediate outputs, so attribution on the actual device is pending.

## Verification path

Start from the 39 pinned Test22 file hashes. Keep 3-query fresh QSA, single-stream offload, Q8_0 and MTP depth 2 with presence adjustment. Exclude the earlier rank cache. The replacement kernel rounds squares before the butterfly, preserves the FP32 norm and rotation boundaries, and stores half values only at the end. On the first eligible uncaptured call for each layer, compare the live mean, RMS times weight, rotation, and the final F16 result with the original. Count differences from an emulation of the old contracted norm separately. Return the original result. Require full half-output equality for subsequent dispatch.

Each HIP backend owns up to 17 MiB for a bounded table of rotation factors on stream zero. Every invocation compares all three position axes of each row. Recompute angles only on a changed triple under the exact checked model parameters, including replay after rewind or restore. Never retain KV contents or graph addresses. Ineligible layouts keep the previous implementation. Temporary trace buffers apply only to the initial check. No change to model precision, sampling or context.

## Evidence

Local arithmetic witness PASS. Host graph fixture syntax PASS. CI pending. Physical GPU parity, verified dispatch, speed, stability and 45 ms NOT_RUN.

One Test24 profile selects fresh score, MTP presence and Pool24. Explicit Test23 or rank-cache settings are rejected. Local launcher policy PASS. Windows fixtures and device checks pending.

Local log tests PASS (30). The parser keeps legacy_norm separate from candidate mismatches, checks counts and first offset against row bounds, and requires verified subsequent dispatch. Prior Test23 failure replay preserved. Windows launcher passed its process tests.

[Engine](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49500387003) passed Linux server compilation and the target/MTP graph fixture. The synthetic first-add witness reproduced nine differing half outputs here and in CI. Manifest SHA-256 `d4bfa9f04b6c17d9d7a1a8d1c8b4a8b909dd103304a719eb7d07c901eb723697` covers 40 files including the HIP context header. Local replay of the actual new kernel bodies matched 18,043,008 synthetic half outputs and tested hits, changes and rewinds on each axis. [Benchmark tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/49500819353) PASS (318). Portable assembly requires the exact successful native export.

## One Studio run

Keep the same long image chat, Qwen4-35B-A3B Q8_0, MTP depth 2, single slot and unchanged sampling. The usual server log is enough. Compare total generation milliseconds divided by total verification rounds to Test22 (63.32 ms) and Test23 with fallback (62.88 ms). Report acceptance and throughput alongside latency. The 45 ms target is for the full round.

Q4R_POOL24_CHECK includes mean, norm and rope FP32 difference counts. The legacy_norm count measures the emulated Test23 reduction versus the live reference. A positive legacy_norm with zero mean, norm, rope and half_diff supports the contraction diagnosis. The first field is the flat index of the first differing half, or -1. Only a subsequent Q4R_POOL24_RUN shows fused dispatch. No event timing is used for acceptance.
