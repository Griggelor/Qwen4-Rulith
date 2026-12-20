"""Run from repo root: python verification/test43/prefill43_test.py BASE."""
import importlib.util
import random
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('prefill43', repo / 'research/test43/prefill43.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
base = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for p in (mod.CONTEXT, mod.SPEC):
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        # Exercise CRLF-normalized matching.
        text = (base / p).read_text(encoding='utf-8')
        (root / p).write_bytes(text.replace('\n', '\r\n').encode())
    assert mod.stage(root) == ['src/llama-context.cpp', 'common/speculative.cpp']
    try:
        mod.stage(root)
    except ValueError:
        pass
    else:
        raise AssertionError('collision not detected')
    assert b'\r\n' not in (root / mod.CONTEXT).read_bytes()

# Compare the two address traversal orders, including chunks and row offsets.
rng = random.Random(43)
for rows, width, offset in [(1, 1, 0), (7, 17, 3), (128, 64, 5)]:
    layers = [bytes(rng.randrange(256) for _ in range((rows + offset) * width)) for _ in range(5)]
    old = bytearray(rows * width * 5)
    new = bytearray(len(old))
    for k in range(5):
        for i in range(rows):
            dst = (i * 5 + k) * width
            old[dst:dst+width] = layers[k][(offset+i)*width:(offset+i+1)*width]
    for i in range(rows):
        for k in range(5):
            dst = (i * 5 + k) * width
            new[dst:dst+width] = layers[k][(offset+i)*width:(offset+i+1)*width]
    assert old == new
print('PASS: CRLF stage, collision, gather traversal')
