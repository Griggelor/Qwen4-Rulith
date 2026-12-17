# server : skip sampler snapshots when speculative rollback can trim in place

The checkpoint restore branch is the only consumer of the sampler snapshot in this verification block. Verification keeps at least one token, including after early EOG, so the rollback cannot exceed the original draft length. Skip the snapshot when partial removal is supported or when the entire draft fits in the recurrent rollback window.

Replay, full removal, larger recurrent drafts and unknown backends keep their snapshots. The restore path asserts that a snapshot exists. Multi-slot sampler copies elsewhere are unchanged.

### Observed effect

On a Radeon 8060S under Windows, the equivalent downstream guard skipped **20,240 of 20,240 verification snapshots** across 173 completed Qwen4-35B-A3B Q8_0 requests with MTP. The request counters recorded zero checkpoint restores in this block. These totals use final request records from 14 logs, excluding periodic progress lines. This measures avoided work. There was no matched clone-on run to attribute a tokens/s gain to this patch.

### Validation

[Independent CI run](https://github.com/Griggelor/Qwen4-Rulith/actions/runs/50112212120) compiled the changed translation unit on the Rulith base and checked every rollback length for draft sizes 1–32, recurrent capacities 0–32 and both replay states. The guard test uses stand-ins for context and sampler objects. A forced checkpoint replay and seeded model-output comparison on the upstream build are still untested.

AI assistance was used to adapt the downstream change, write the guard tests, aggregate counters and prepare this description.
