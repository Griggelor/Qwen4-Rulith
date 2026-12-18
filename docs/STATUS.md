# Test33 · Unified Windows HIP

18 December 2026 · [Start here](START_HERE.md) · [Test33](TEST33_PLAN.md) · [Previous evidence through Test32](https://github.com/Griggelor/Qwen4-Rulith/blob/97e82ebeaffacddbfe8b1027be6f5c88b5bed65b/docs/STATUS.md)

Development order is Nano, Flash-Next and Qwen4 Q8_0. Preserve the Test32 control. No separate Q4 workstream. DeepSeek is frozen.

## 18 December · Initial port

Backported the Nano text graph and embedded MTP, Tekken numeric tokenizer, hybrid indexer and three-update rollback. Host syntax checks on the adapted core, stage fixture and synthetic policy tests passed. [Windows package](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993) PASS. [Studio artifact](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) with 586 verified payloads. [Synthetic Nano CPU](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360912859) PASS. [Studio guide](TEST33_STUDIO.md). Device dispatch, model parity, Studio, long context and vision NOT_RUN. No Test33 speed claim.

[First Windows job](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359274740) reproduced Test32 then rejected checkout CRLF on patch additions. Normalize patch transport to LF before strict git apply. No source whitespace gate relaxed.

## 18 December · Native build

Build `72ee5751dd9733f1469105e2b928101881bb8958` passed Windows export and verified the linked DLLs and every packaged payload. Inner SHA-256 `de87b5c4d6ddf728b13be6b04cb79aa48091aae14f5b2f26eeb9af7e8b255c67`. Outer SHA-256 `b45c160e8599cd11e7bdc8ae5f43edf1443f6ec79d665b9bf60b28b81d0db462`. [CPU test](../verification/test33/smoke.py) uses the exact artifact and synthetic weights.

[First CPU run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360723034) produced identical 16-token greedy outputs in four modes and 39 proposed tokens at depth three. The job failed during Windows file cleanup. Wait for the worker process to release its mappings and add a second synthetic fixture to test partial acceptance.

## 18 December · Packaged Nano CPU verification

[Windows CPU rerun](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360912859) PASS for the exact artifact above, both ZIP hashes checked before launch. The packaged launcher served six HTTP completions using two generated F32 GGUFs, 41 input tokens and 16 output tokens per completion. The first fixture produced identical greedy IDs without speculation, with checkpoint MTP1 and with direct MTP1 and MTP3 rollback. MTP3 rejected all 39 proposals and logged ten state planes. The second fixture accepted 8 of 19 proposals, including 1/3 and 2/3 prefixes. Its MTP3 continuation matched its own plain baseline. File cleanup passed.

These small fixtures exercise the model graph and rollback. They do not use production shapes, quantized tensors, the Tekken tokenizer, sampled GPU Auto-MTP or the full Studio workflow. The Windows build also passed the Test32 lookup replay, Test33 profile guards and prefill sizing tests. The HIP folder had 23 x64 PE files and 4269 local imports checked. Dynamic loads remain partly untested.

Next check the [Studio procedure](TEST33_STUDIO.md) on gfx1151. Prioritize Nano text, then Flash-Next and Qwen4 Q8_0. Record model and head recognition, actual offload, draft activity, sampled adaptation, parity and timings separately. Preserve the existing engines.
