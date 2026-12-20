# Test53 experimental profile

The Windows standalone server applies Test53 defaults only to recognized Flash Next, Muse Glimmer and Nano headers, with local GPU model admission and the existing profile conditions. Test53 is experimental and requires real model and device qualification. It does not assert a performance improvement or promote a kernel to a stable default.

For eligible Nano, it defaults `Q4R_NANO_MASK49` and `Q4R_NANO_Q849` to 1; each retains its graph, cache and backend checks. Eligible families default `Q4R_MATCH49` and `Q4R_DEPTH47` to 1. Nano and Muse default `Q4R_PAUSE43` to 1; Nano defaults `Q4R_NANO46` and Muse defaults `Q4R_MUSE39_ADAPT` to 1. Existing sampler, request, drafter, context and geometry checks remain mandatory. A user-requested Flash dual experiment also defaults `Q4R_DUAL52` to 1, retaining its sidecar, transaction and capacity checks. No drafter or dual experiment is requested by this profile.

Explicit feature values take precedence. `Q4R_TEST53=0`, `Q4R_PROFILE=0`, or `Q4R_COMPAT45=1` suppress these new defaults, leaving Test52 policy and manual feature settings in place. Set `Q4R_TEST53=0` when rerunning tests that assume Test52 defaults. `Q4R_TEST53` in the startup log identifies the build; `Q4R_PROFILE53` reports admission and effective environment settings (-1 means unset). The profile does not enable Test52 branch, disk or NPU paths.

Host policy tests are synthetic; real model outputs, HIP dispatch and device performance remain NOT_RUN pending separate qualification.
