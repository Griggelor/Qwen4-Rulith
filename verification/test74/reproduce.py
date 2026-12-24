"""Stop the production builder after applying the native overlay. No compiler required."""
from pathlib import Path
import runpy, json
from unittest.mock import patch
import hip74
import test_hip74
here=Path(__file__).resolve().parent
install=hip74.install
class Verified(Exception):
    pass
def audit(src):
    unit=src/hip74.unit
    prior=(unit/'ggml-cuda.cu').read_bytes()
    delta=install(src)
    if (here/'hip.json').exists():
        assert json.loads((here/'hip.json').read_bytes())['hip74']==delta
    print('GENERATED74',json.dumps(delta,sort_keys=True))
    out=(unit/'ggml-cuda.cu').read_text(encoding='utf8')
    test_hip74.check(out)
    assert 'unsigned q4r74_rows=0;' in (unit/'common.cuh').read_text(encoding='utf8')
    for api in ('cudaStreamSynchronize(', 'cudaMemcpy(', 'cudaGraphLaunch(', 'strix_tl_ts<<<'):
        assert prior.count(api.encode())==out.count(api)
    try:install(src)
    except ValueError as e:assert 'input drift' in str(e)
    else:raise AssertionError('duplicate overlay accepted')
    assert (unit/'ggml-cuda.cu').read_text(encoding='utf8')==out
    print('PASS native overlay, placement, stable sync/copy sites, duplicate rejected')
    raise Verified
with patch.object(hip74,'install',audit):
    try:runpy.run_path(str(here/'build_hip.py'),run_name='__main__')
    except Verified:pass
    else:raise AssertionError('installer missing')
