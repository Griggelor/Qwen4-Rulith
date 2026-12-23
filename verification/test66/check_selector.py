"""Run exact target-draw equivalence with the pinned staged engine as input."""
from pathlib import Path
import hashlib, json, subprocess, sys, tempfile
here=Path(__file__).resolve().parent
key='common/sampling.cpp'
p=Path(sys.argv[1])/key
ref=json.loads((here.parents[1]/'research/test63/expected.json').read_bytes())[key]
if hashlib.sha256(p.read_bytes()).hexdigest()!=ref['sha256']:
    raise ValueError('sampling.cpp pin')
s=p.read_text(encoding='utf-8')
code=s[s.index('static size_t spec_draw('):s.index('llama_token common_sampler_spec_draw_q(')]
code+=s[s.index('static size_t spec_select('):s.index('// STRIX_SPEC_SAMPLING_STATS=1 (measurement only)')]
with tempfile.TemporaryDirectory() as d:
    (Path(d)/'selector66.inc').write_text(code,encoding='utf-8')
    exe=Path(d)/'check'
    subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O2','-DPINNED_SELECTOR',
                    '-I'+d,str(here/'test_request.cpp'),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
