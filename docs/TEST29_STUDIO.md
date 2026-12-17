# Test29 · Studio MTP verification

[Qwen4-Rulith_Portable_gfx1151_Test29-Studio.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50140605396/artifacts/17156177976) · experimental Windows x64 HIP gfx1151. [Test28 rollback](TEST28_STUDIO.md).

## One or two device checks

Extract both ZIP layers into a fresh directory. Leave `hip`, `ds41` and `.kpack` together. Select **hip** in Studio. Router 27.2 and the Test26 profile name are expected. The server logs `Q4R_MTP29` on this build. DeepSeek is unchanged.

1. Prioritize Flash-Next EXL3 with the separate MTP head, maximum 3. Use a single slot and MTP alone. Keep the existing sampling settings and standard random seed. A long reply of at least 256 tokens is enough for the first check.
2. Repeat once with Qwen4-35B-A3B Q8_0 and its embedded head, maximum 2. Prefer similar context and workload to the previous run. No fixed-depth sweep is required.

The same shape guards cover Flash-Next Q4. Leave DFlash and chained n-grams off for this comparison. Keep the normal server log.

| Marker | Interpretation |
| --- | --- |
| Q4R_MTP29 | Server admission, including Flash snapshot eligibility. |
| Q4R_MTP_COPY skipped=1 | Actually bypassed the full prompt scan during a pure MTP draft. |
| Q4R_DRAFT29 | The proposal adjustment changed a candidate at the indicated position. |
| Q4R_VERIFY29_CHECK | First eight eligible rows compared with the native penalty and top-k output. A mismatch keeps the original result and disables the shortcut. |
| Q4R_VERIFY29_RUN | Subsequent use of the reduced candidate set. |
| Q4R_AUTO28_CHOICE | Measured choice after depth probes, retained from Test28. |
| Q4R_REQUEST | Per-request counters, including actual clone skips and checkpoint restores. |

## Baseline and rationale

Downstream server timing windows were filtered to at least 32 passes, three rows per pass for Qwen4 and four for Flash, positive draft time and at most 10 ms aggregate gap per window. These are host observations. Overlap and synchronization prevent interpreting each column as an isolated GPU kernel cost.

| Old run | Windows | Passes | Wall ms/pass | Target decode | Draft | Catch-up | Sampling |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen4 Test26 | 22 | 1,193 | 55.84 | 40.27 | 10.86 | 1.97 | 1.89 |
| Flash-Next EXL3 Test25 | 18 | 745 | 73.13 | 60.80 | 6.63 | 2.11 | 1.71 |

Target decode dominates both cases. To amortize that cost we extend the presence-aware draft proposal to the separate Flash head and the third draft position. A two-token speculative prefix replaces the two oldest tokens in the 64-token window. The verifier still receives the distribution actually used to draw each proposal. Newly admitted proposal paths require default seed and the existing 1.5 presence penalty. A continuing draft still fetches its hidden state. An eligible final draft avoids a redundant getter. Single-MTP history reconstruction and redundant Flash sampler snapshots are guarded separately. No quantization or device kernel changes.

## Exact candidate reduction

At most 64 distinct tokens can lose score in the supported chain. Split 248,320 logits into 160 equal blocks. The 85th largest block maximum gives a threshold met by at least 85 distinct raw candidates. At least 21 remain at or above that threshold after penalties. An omitted logit cannot increase. Apply the actual native penalty sampler to every retained candidate and require strict order through rank 21 before taking the first 20. Run the existing sampler suffix and rejection selection unchanged. Ambiguous ties, dense candidate sets, unavailable full logits, unsupported penalty chains, grammar or forced reasoning fall back. The normal Studio settings observed in the logs were top-k 20, top-p 0.95 and temperature 0.6.

Local Linux synthetic testing matched all 20 IDs and logit bits on 239 eligible rows out of 256. The remaining 17 used fallback. Additional tests covered ties at the cutoff, NaN, infinity, dense rows and history eviction. A synthetic distribution check exercised 600,000 native proposal and rejection draws across three positions. UBSan passed. On the final Windows CI runner, the isolated synthetic candidate test averaged 1,171.83 µs for the reference and 63.50 µs for the shortlist over the 239 eligible rows. The benchmark models native penalty lookups and partial sort on CPU, excludes fallback rows from both timing means and does not include model inference. No measured model throughput gain or end-to-end output parity is claimed.

## Package verification

[Windows run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50140605396) at `be8fe3d9fd0cf9e269f6ea3d80eebd0b59c54e5f`. Pinned Test27.2 input and Test28 source replay. The 40-file source inventory differs from Test28 in four files. The launcher probes, Windows PE dependency checks, hostile path test and synthetic DeepSeek CPU checks passed. The downloaded ZIP was independently checked against all 580 payload hashes and the Test28 archive. The changed runtime files are hip/llama-common.dll and hip/llama-server-impl.dll. The guide and provenance records were refreshed. All HIP kernels and ds41 files match Test28 byte for byte.

- GitHub artifact 17156177976, 259696045 bytes, `sha256:d1c41f2f74af6d5fbbd9fda8afd31f8c80714b5e86966e9b7a61359354bac7dc`. Listed retention through 2027-01-16.
- Inner ZIP 259695837 bytes, SHA-256 `d290940f98cfd707d3054c20627b0d129bb2bb40f2aa6a8cdac626902ccf9cf0`.
- GPU throughput, model output parity and Studio on target hardware remain NOT_RUN for Test29.

[Sampler evidence](../contrib/rulith/01-results.md) · [History scan estimate](../contrib/rulith/02-results.md)
