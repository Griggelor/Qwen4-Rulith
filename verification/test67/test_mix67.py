"""Portable CPU contract. Optionally add exact sampler checks with --engine staged-source."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import mix67

here=Path(__file__).resolve().parent


def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--engine',type=Path)
    parser.add_argument('--sanitize',action='store_true')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        flags=['-std=c++17','-Wall','-Wextra','-Werror','-pedantic','-O2']
        if args.sanitize:
            flags+=['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer']
        data=(here.parent/'test66/dictionary66.h').read_text(encoding='utf-8')
        (path/'dict67.h').write_text(mix67.dictionary(data),encoding='utf-8')
        if args.engine:
            key='common/sampling.cpp'
            f=args.engine/key
            expected=json.loads((here.parents[1]/'research/test63/expected.json').read_bytes())[key]
            if hashlib.sha256(f.read_bytes()).hexdigest()!=expected['sha256']:
                raise ValueError('sampling.cpp input drift')
            s=f.read_text(encoding='utf-8')
            code=s[s.index('static size_t spec_draw('):s.index('llama_token common_sampler_spec_draw_q(')]
            code+=s[s.index('static size_t spec_select('):s.index('// STRIX_SPEC_SAMPLING_STATS=1 (measurement only)')]
            (path/'selector67.inc').write_text(code,encoding='utf-8')
            flags+=['-DPINNED_SELECTOR']
        exe=path/'test_mix67'
        subprocess.run(['g++',*flags,'-I'+d,str(here/'test_mix67.cpp'),'-o',str(exe)],check=True)
        subprocess.run([exe],check=True)
if __name__=='__main__': run()
