# speculative : skip the prompt history scan for pure MTP drafts

Each new speculative draft currently allocates and filters the full prompt through get_text_tokens(). The MTP implementation uses its internal state, position and last token. Check the actual implementation list after initialization and skip that scan only for a single MTP proposer.

Mixed and fallback proposers still get the full history. A valid empty scratch vector remains available for debug logging, where the supplied history size now reads zero for pure MTP. This leaves prompt initialization, multimodal handling and KV updates unchanged.

### Estimated work per workload

| Downstream workload on Radeon 8060S | Draft rounds | Estimated input scanned by the old path |
| --- | ---: | ---: |
| Qwen4-35B-A3B Q8_0 | 2,666 | 1.42 GiB |
| Flash-Next EXL3 | 1,332 | 0.69 GiB |

These logs had history skipping disabled. Estimates sum the initial occupied positions (cached + processed) times verification rounds times four bytes per token over completed requests. The draft counts agree with the MTP counters. This approximates the input to the scan, excluding growth within each reply, output writes and allocation costs. It is not a measurement of DRAM traffic or a throughput comparison.

### Validation

[Independent CI run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50112212120) compiled both modified translation units and exercised the extracted decision and server branch for null, empty, single and mixed implementation lists. The replay uses stand-ins. Long-context model-output parity and end-to-end timing on the upstream build remain untested.

AI assistance was used to adapt the downstream change, write the guard tests, estimate the scan volume and prepare this description.
