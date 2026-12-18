# Mistral 5 Nano Preview · Test33

The [single-engine port](TEST33_PLAN.md) supersedes the [earlier alternatives](https://github.com/Griggelor/Qwen4-Rulith/blob/97e82ebeaffacddbfe8b1027be6f5c88b5bed65b/docs/MISTRAL_NANO.md). Keep weights external. Use the existing two-part MXFP4_MOE file with NextN. Both Studio runs show 414 Q8_0 and 58 MXFP4 tensors, one next-token layer, 40 trunk layers, 512 experts with ten active and a 262144 vocabulary.

For the current package use the [Test34 Studio guide](TEST34_STUDIO.md). [Test34](TEST34.md) extends single-slot direct rollback to five proposals. The original integration notes below describe Test33.

## Stock evidence · 18 December

Unsloth build 13171 d77cbe872, Vulkan 8060S, 42/42 offloaded, Q8 KV, 8192 batch and physical batch, flash attention. The two retry logs ignore the NextN tensors and report zero generated ngram drafts. The release tag and cause of retry are unconfirmed. See [Studio guard](https://github.com/unslothai/unsloth/pull/24412). The second process restored four checkpoints.

| Run | Requests | Timed tokens | Decode seconds | tok/s |
| --- | ---: | ---: | ---: | ---: |
| First | 3 | 1079 | 37.16731 | 29.03 |
| Restored | 2 | 823 | 27.74118 | 29.67 |
| Combined | 5 | 1902 | 64.90849 | 29.30 |

Cold prefill 21,225 tokens in 35.19221 s, 603.12 tok/s. Occupied context ended around 21–23K. The separate LM Studio screenshot shows 28.31 tok/s and 46.4% draft acceptance, method unknown.

## Test33 rollback

[GufoChonk](https://github.com/boomskats/gufochonk) demonstrates the three-update mapping on Linux. We reuse Rulith's GDN snapshot layout. Store each GDP update in its own plane and map convolution, gather and pending-state serialization to the same token boundary. Depth three uses ten planes, offsets 0, 3, 6, 9. This costs extra memory. Q4R_NANO_ROLLBACK=0 requests checkpoint fallback. Multiple slots and depths above three also fall back. Measure actual fusion and parity before qualification. Gufo's external measurements are not Windows results.
