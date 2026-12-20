"""Run from repository root with Test42 stage supplied as an argument."""
import importlib.util
import shutil
import sys
import tempfile
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pause43', repo/'research/test43/pause43.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'tools/server').mkdir(parents=True)
    src = Path(sys.argv[1])/'tools/server/server-context.cpp'
    # Windows checkout input, exercising universal newline normalization.
    (root/mod.SERVER).write_bytes(src.read_text().replace('\n','\r\n').encode())
    assert mod.stage(root) == [mod.SERVER, mod.HEADER]
    text = (root/mod.SERVER).read_text()
    assert text.count('common_speculative_process(spec.get(), batch.view)') == 1
    assert text.index('dp39.muse_chat39 = src39.candidate') < text.index('slot.pause43.allow(copy43)')
    assert 'dp43.drafting = false' in text
    assert 'slot.pause43.observe(int(n_draft), int(accepted.size())-1)' in text
    try:
        mod.stage(root)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate stage accepted')
print('stage PASS')
