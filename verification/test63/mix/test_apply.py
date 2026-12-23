import importlib.util
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[2] / 'research' / 'test63' / 'mix' / 'apply.py'
spec = importlib.util.spec_from_file_location('mix63_apply', SOURCE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_apply():
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp)
        common = root / 'common'
        common.mkdir()
        cpp = '#include "speculative.h"\nstruct common_speculative_impl_draft_mtp {};\nnano34_head=nano34::enabled()\n' + mod._CALL_ANCHOR
        h = 'struct common_speculative_draft_params {\n' + mod._HEADER_ANCHOR + '\n'
        (common / 'speculative.cpp').write_bytes(cpp.encode())
        (common / 'speculative.h').write_bytes(h.encode())
        mod.apply(root)
        before = [(common / x).read_bytes() for x in ('speculative.cpp', 'speculative.h', 'q4r_mix63.h')]
        mod.apply(root)
        assert before == [(common / x).read_bytes() for x in ('speculative.cpp', 'speculative.h', 'q4r_mix63.h')]
        assert b'\r' not in b''.join(before)
        assert before[1].index(b'q4r_segment63') > before[1].index(b'q4r_copy47')
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp)
        common = root / 'common'
        common.mkdir()
        (common / 'speculative.cpp').write_text('unexpected', encoding='utf-8')
        (common / 'speculative.h').write_text('unexpected', encoding='utf-8')
        try:
            mod.apply(root)
            assert False, 'invalid anchors accepted'
        except ValueError:
            assert (common / 'speculative.cpp').read_text() == 'unexpected'
            assert (common / 'speculative.h').read_text() == 'unexpected'
            assert not (common / 'q4r_mix63.h').exists()

if __name__ == '__main__':
    test_apply()
