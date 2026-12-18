# Test33 · Unified Windows HIP

18 December 2026 · [Start here](START_HERE.md) · [Test33](TEST33_PLAN.md) · [Previous evidence through Test32](https://github.com/Griggelor/Qwen4-Rulith/blob/97e82ebeaffacddbfe8b1027be6f5c88b5bed65b/docs/STATUS.md)

Development order is Nano, Flash-Next and Qwen4 Q8_0. Preserve the Test32 control. No separate Q4 workstream. DeepSeek is frozen.

## 18 December · Initial port

Backported the Nano text graph and embedded MTP, Tekken numeric tokenizer, hybrid indexer and three-update rollback. Host syntax checks on the adapted core, stage fixture and synthetic policy tests passed. [Windows package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993) PASS. [Studio artifact](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) with 586 verified payloads. Synthetic CPU run pending. Device dispatch, model parity, Studio, long context and vision NOT_RUN. No Test33 speed claim.

[First Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359274740) reproduced Test32 then rejected checkout CRLF on patch additions. Normalize patch transport to LF before strict git apply. No source whitespace gate relaxed.

## 18 December · Native build

Build `72ee5751dd9733f1469105e2b928101881bb8958` passed Windows export and verified the linked DLLs and every packaged payload. Inner SHA-256 `de87b5c4d6ddf728b13be6b04cb79aa48091aae14f5b2f26eeb9af7e8b255c67`. Outer SHA-256 `b45c160e8599cd11e7bdc8ae5f43edf1443f6ec79d665b9bf60b28b81d0db462`. [CPU test](../verification/test33/smoke.py) uses the exact artifact and synthetic weights.

[First CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360723034) produced identical 16-token greedy outputs in four modes and 39 proposed tokens at depth three. The job failed during Windows file cleanup. Wait for the worker process to release its mappings and add a second synthetic fixture to test partial acceptance.
