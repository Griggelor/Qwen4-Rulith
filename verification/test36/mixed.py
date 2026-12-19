"""Small deterministic DFlash-2 acceptance test. Only synthetic weights in a temp dir."""
from pathlib import Path
import os
import struct
import sys
import tempfile

from muse_pair import generate_draft, run, smoke


def generate(path):
    # This fixture has a fixed GGUF v3 tensor inventory. Keep every other
    # tensor and all metadata intact, including the complete tokenizer.
    smoke.generate(path)
    data = bytearray(path.read_bytes())
    marker = smoke.string("output.weight") + struct.pack("<IQQI", 2, 64, 272, 0)
    if data.count(marker) != 1:
        raise ValueError("unexpected synthetic output metadata")
    last = smoke.string("blk.3.ffn_down.weight") + struct.pack("<IQQI", 2, 128, 64, 0)
    if data.count(last) != 1:
        raise ValueError("unexpected synthetic tensor order")
    offset = struct.unpack_from("<Q", data, data.index(marker)+len(marker))[0]
    start = (data.index(last)+len(last)+8+31)//32*32
    last_offset = struct.unpack_from("<Q", data, data.index(last)+len(last))[0]
    if start+last_offset+128*64*4 != len(data) or offset != 64*272*4 + 64*4:
        raise ValueError("synthetic tensor offsets")
    return data, start+offset


def binary(path, data, offset, axis):
    # The assistant borrows the target output projection. Two opposite
    # rows give both models a meaningful chance to agree without bypassing
    # the selector, sampler or verifier. Change no production weights.
    values = [0.0] * (64 * 272)
    values[259 * 64 + axis] = 2.0
    values[260 * 64 + axis] = -2.0
    raw = bytearray(data)
    struct.pack_into("<%df" % len(values), raw, offset, *values)
    path.write_bytes(raw)


def check(exe):
    if os.environ.get("TEST36_TINY_CONTRACT") != "1":
        raise RuntimeError("test-only contract required")
    with tempfile.TemporaryDirectory(prefix="mixed36-") as tmp:
        root = Path(tmp)
        model = root/"muse.gguf"
        data, offset = generate(model)
        generate_draft(root/"draft.gguf")
        # A given projection can be degenerate (all kept or all rejected).
        # Only vary the fixture to get coverage. Never retry a parity error.
        for axis in (0, 7, 18, 31, 42, 59):
            binary(model, data, offset, axis)
            target = run(exe, root, False, True)
            stats = []
            paired = run(exe, root, True, True, stats=stats)
            if paired != target:
                raise RuntimeError("mixed direct continuation differs")
            if not all(0 < accepted < drafted for drafted, accepted, _ in stats):
                print("single outcome at axis", axis, stats, flush=True)
                continue
            for skip in (False, True):
                reference = []
                copied = run(exe, root, True, True, direct=False, skip=skip, stats=reference)
                if copied != target or reference != stats:
                    raise RuntimeError("mixed reference path differs")
            print("PASS: mixed Muse DFlash-2 greedy parity, axis", axis, "counters", stats, flush=True)
            return
        raise RuntimeError("no mixed acceptance in both requests")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
