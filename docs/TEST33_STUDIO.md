# Test33 · Unsloth Studio

**Experimental Windows x64 HIP · AMD gfx1151.** [Test33-Studio-gfx1151.zip](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993/artifacts/17254502598) · [Windows build](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993) · [Evidence](STATUS.md) · [Test32 fallback](TEST32_STUDIO.md)

## One engine for three models

Extract the download and its inner ZIP into a fresh directory. Leave `hip`, `.kpack` and `ds41` together. Select **hip** in Unsloth Studio for all three models. Keep the existing installation. No scripts, extra DLLs or user build. The inherited launcher may display an older version. Look for `Q4R_FAMILY33` in the server log.

| Order | Model | Draft setup after plain generation |
| --- | --- | --- |
| 1 | [Mistral 5 Nano Preview](MISTRAL_NANO.md), existing MXFP4_MOE, both shards together, text only | Embedded NextN, no sidecar or projector. Maximum 1, then 3. |
| 2 | Flash-Next EXL3 | Keep the matching external MTP head. Maximum 3. |
| 3 | Qwen4 35B Q8_0 | Embedded MTP. Maximum 2. |

Use one slot. Keep KV types, offload, template, sampling and prompts constant. First check a short reply without speculation. Then select **MTP alone**, with minimum 0 or 1. Leave separate n-gram chains and DFlash off. Reload if Studio requires it. Use the default random seed for sampled adaptive runs. A maximum is a cap. Keep a plain text chat and an edit with matching context as separate measurements. Check a follow-up, cancellation and restored chat. Keep logs private.

## What to verify

1. Confirm the same model loaded and HIP offload is active. For Nano with MTP expect `Q4R_FAMILY33 family=nano matched=1 embedded=1`. Without speculation a missing head is normal. If Studio retries without the head, treat that as a plain run. The profile alone does not prove that drafting occurred.
2. Check `Q4R_GDP33` on Nano. Depth 3 with direct rollback uses ten state planes. Set `Q4R_NANO_ROLLBACK=0` before launch to compare the checkpoint path. If output diverges or restore fails, stop and compare against plain generation and stock.
3. For adaptive runs look for `Q4R_AUTO28`, `Q4R_AUTO28_REQUEST`, `Q4R_GATE32` and actual drafts in `Q4R_REQUEST`. Check `Q4R_AUTO28_CHOICE` for depth decisions. Look for verified copy rounds in `Q4R_RESULT32`. [Counter details](TEST32_STUDIO.md#reading-the-log).
4. Report prefill and decode separately. Compare the same occupied context, particularly the 21–23K stock Nano workload. Do not rank it against unrelated long chats. [Qualification plan](TEST33_PLAN.md).

## Build record

[Build source](https://github.com/Griggelor/Qwen4-Rulith/tree/72ee5751dd9733f1469105e2b928101881bb8958) · [Workflow](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50359597993) · 586 payload files plus the manifest. GitHub lists expiry at 2027-01-17T18:27:32Z. Download requires GitHub access.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Test33-Studio-gfx1151.zip | 259827081 | `b45c160e8599cd11e7bdc8ae5f43edf1443f6ec79d665b9bf60b28b81d0db462` |
| Qwen4-Rulith_Portable_gfx1151_Test33-Studio.zip | 259826873 | `de87b5c4d6ddf728b13be6b04cb79aa48091aae14f5b2f26eeb9af7e8b255c67` |

The package includes the Test32 GGML binaries, the rebuilt model, multimodal support library, common and server components, plus the unchanged frozen DeepSeek payload. Windows library, archive and [synthetic CPU tests](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50360912859) passed. [Studio observations](TEST33_RESULTS.md) include two Nano prefill failures and completed Qwen4 and Flash-Next requests. Controlled qualification remains open. Keep stock available for Nano and Test32 for Flash-Next and Qwen4.
