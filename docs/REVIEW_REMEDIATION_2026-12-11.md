# Review remediation ledger — 2026-12-11

Original findings and source evidence: [PROJECT_REVIEW_2026-12-11](PROJECT_REVIEW_2026-12-11.md). This ledger records changes, not a claim of device qualification. Active branch: test16-topk-ties. All existing Test16/Test17 archive contents, engine pins and upstream model are unchanged.

| Finding | Remediation / evidence | Remaining gate |
|---|---|---|
| R01 | Test16/Test17 workflows use their exact qualified historical packaging checkout and verify HEAD; [b53ff37](https://github.com/Griggelor/Qwen4-Rulith/commit/b53ff370adb65493812cc3ad62355d57ef5dab69), [38b7389](https://github.com/Griggelor/Qwen4-Rulith/commit/38b7389310257e4c98e8b8b7d5de84f7ad991c23). Historical pins compared to the known source versions. | Full replay NOT_RUN; R02 independent. |
| R02 | Open: shared PathFix source parent 16293656468 expires Dec 16. | Preserve exact verifiable input or establish reproducible launcher source and rerun full packaging. No silent substitution. |
| R03 | Explicit embedded MTP baseline mode and per-arm proposer identity; [195 client tests PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48797772001). Native embedded admission, guarded normalization and exact single-nextn requirement implemented at 8acc8dd. | Corrected host/client CI PASS; Windows native compilation pending; actual model load and Studio profiling NOT_RUN. Baseline client path is not a claim of automatic-profile activation. |
| R04 | Strict ordinary graph/score route and restore marker parser, independent geometry buckets, malformed-marker review and privacy fixture; [193 client tests PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48797233220). | Real sample replay and attribution R05/R10. |
| R05 | Open: need bounded pre-selection and outer matcher decision evidence. | No inference from absence of a fused-launch record. |
| R06 | Test17 runtime and recorded identity accepted; unknown/malformed IDs rejected in fixture. Same 193-test CI PASS. | Shared version contract remains desirable; actual runtime load NOT_RUN. |
| R07 | 200K screen distinguishes engine/phase/mode/head changes, separates combined/repeat observations and optional explicit intent. Same 193-test CI PASS. | Controlled physical comparison NOT_RUN. |
| R08 | Open: timing host admission is not measured parallel tie-gather activation. | Bind nonintrusive actual activation evidence before kernel attribution. |
| R09 | Open: full Studio trajectory, first-token delay, cache restore/rewind and vision coverage. | Actual long session and cold/warm comparisons NOT_RUN. |
| R10 | Open: target/draft and outer matcher attribution. | Existing bounded samples do not distinguish roles. |
| R11 | Open: separate optimizations from bundled profile effects. | Same engine/settings and isolated factor, device parity. |
| R12 | Current handover points to this ledger and authoritative top STATUS; historical material retained in Git and STATUS. | Keep current snapshot synchronized. |
| R13 | Restore classification and conservative physical-cell bound; [host/policy CI PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48793680507), [Windows native build PASS](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48793680322). Assertion preserved, no truncation. | Exact physical replay NOT_RUN. Existing full ZIPs predate fix. |

## Embedded profile implementation and qualification

The existing sidecar path is unchanged. For explicit pure MTP without an external draft descriptor, the local target header can supply the MTP profile evidence. Normalization of NONE + MTP remains conditional on recognized header and existing guards. Pinned upstream graph construction requires exactly one nextn layer. The native patch uses the same local-only, Q8 family, single-slot, non-vision and no-override guards; it does not enable MTP by itself. Offline fixtures exercise the extracted actual predicate with a stub header reader; full native model admission is a separate gate.

The first native [48798659445](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48798659445) and policy [48798659564](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48798659564) runs stopped before compilation: the initial raw patch digest was calculated for LF, while .gitattributes forces CRLF on checkout. Re-fetched exact patch and reproduced observed mismatch. Corrected checkpoint [8acc8dd](https://github.com/Griggelor/Qwen4-Rulith/commit/8acc8dd373a6843bfb1df4d4fc8966702cf8000d) also tightens nextn to one; spec CRLF SHA256 `02e1fb9d643ffacba79218bc689918df5f7b06851888b2301b8bd675c9f605dd`, replayed server.cpp SHA256 `fbe722f8e046a6c628fc50149f78b81cf8a85040b03cb6755d06faa421f46716`. All preceding source hashes and patch anchors checked in order against pinned source. No hash gate removed or bypassed.

Corrected CI: [native](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48799548884), [host/policy](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48799548782), [client](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/48799548959), host/policy and Windows portable fixtures PASS; client 195 tests PASS (0.753 s). Extracted native predicate PASS: 20 negative configurations and 6 header failures (job 150033578164). Native raw and patched source hash gates PASS, SDK/build still in progress at inspection. See STATUS for newer evidence.

## Delivery and next gate

No new complete portable archive. R13 native engine-only output is not an operator delivery. Preserve the existing complete Test16 and Test17 archives. Next qualify corrected native profile, exact packaging inputs and diagnostics before another consolidated operator test. Separate physical cache replay from cold AR/MTP throughput, use explicit internal head and same settings, inspect ordinary Studio logs privately, and measure 200K decode target independently of first-token latency. No new GPU timings, model conversions or performance improvement claimed. GitHub CI and repository-source inspection only; no local HIP execution.
