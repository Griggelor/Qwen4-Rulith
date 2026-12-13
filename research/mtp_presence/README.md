# Isolated MTP2 proposal experiment

Research only, excluded from every Test19 and Test20 binary. Default OFF. No new user flags needed for current packages.

## Evidence and hypothesis

The [Studio runs](../../docs/TEST19_STUDIO.md) show penalties before top-k on the target, presence 1.5, window 64, repeat 1 and frequency 0. The [pinned sampler](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/common/sampling.cpp) computes the target distribution with the full chain. The [MTP proposal](https://github.com/rulith-dev/llama.cpp/blob/a789d30647934854d4c35743a88fe3278cea4937/common/speculative.cpp) has only ten candidates, then applies sampling parameters without that presence penalty. Whether sampled speculation ran in a given request is unproven. Backend draft sampling alone does not establish this. When both tokens survive truncation, a repeated token has exp(1.5 / 0.6) ≈ 12.18 times the relative odds it would have against a new token after applying the penalty to identical logits. This is a local example. Actual top-10 coverage, target logits and acceptance change are unknown.

## Intervention

The isolated stage requires the Test20 source tree, verified before edits in CI. Q4R_EXPERIMENTAL_MTP_PRESENCE=1, pure sampled MTP, Qwen4exp 41 total layers including one MTP head, 256 experts, Q8_0, single sequence, depth two, top-k 20 target, 64 recent tokens and the penalty settings above. The first step takes the most recent accepted tokens from the target sampler. The second includes the first proposed token and evicts the oldest. Presence applies once. Use a private ten-entry copy with stable ties. No extension of candidate support, prompt scan, additional model pass or new RNG draw. Unsupported cases and greedy use the existing proposal. No token IDs in diagnostic markers.

The original draw function records the exact proposal q used for rejection sampling. The target distribution p, verifier and output rules stay in place. The proposal and seeded trajectories can change. No claim of identical output, higher acceptance or equivalent model quality. Require Q4R_MTP_PRESENCE on both positions, p/q verification on model data, independent seeds and blind quality checks. Do not mix with fresh-score timing until both have standalone controls. No production activation.

## Limits

Local tests use extracted upstream draw and verifier functions with synthetic logits. The CI job repeats extraction on staged sources and compiles the actual server. Exercise order, tie stability, invalid input, eviction at position two, unchanged backend storage, synthetic mixed and disjoint supports. A distribution check over 600000 draws is a smoke test. Real model, HIP, portable delivery, performance and quality remain open.

At 63.29 ms per round, MTP2 even with 100% acceptance tops out at about 47.4 timed tokens/s. At 75% acceptance, 50 tokens/s would need 50 ms per round. Work on round latency remains necessary.
