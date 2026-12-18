# Test33 · Unified Windows HIP

18 December 2026 · [Start here](START_HERE.md) · [Test33](TEST33_PLAN.md) · [Previous evidence through Test32](https://github.com/Griggelor/Qwen4-Rulith/blob/97e82ebeaffacddbfe8b1027be6f5c88b5bed65b/docs/STATUS.md)

Development order is Nano, Flash-Next and Qwen4 Q8_0. Preserve the Test32 control. No separate Q4 workstream. DeepSeek is frozen.

## 18 December · Initial port

Backported the Nano text graph and embedded MTP, Tekken numeric tokenizer, hybrid indexer and three-update rollback. Host syntax checks on the adapted core, stage fixture and synthetic policy tests passed. Windows build pending. Device dispatch, model parity, Studio, long context and vision NOT_RUN. No Test33 speed claim.

[First Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359274740) reproduced Test32 then rejected checkout CRLF on patch additions. Normalize patch transport to LF before strict git apply. No source whitespace gate relaxed.
