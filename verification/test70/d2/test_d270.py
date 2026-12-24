"""Portable D270 test. Pass --engine to exercise the exact pinned proposal and rejection routines."""
import argparse
from pathlib import Path
import tempfile
import hashlib
import subprocess
import d270

here=Path(__file__).resolve().parent


def readpin(path,pin):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin: raise ValueError('D270 CPU test requires the pinned sampler source')
    return data.decode().replace('\r\n','\n')


def run():
    ap=argparse.ArgumentParser()
    ap.add_argument('--engine',type=Path)
    args=ap.parse_args()
    prior=(here.parents[1]/'test69/d2/d269.inc').read_text(encoding='utf8')
    code=d270.extend_row(prior)+(here/'d270.inc').read_text(encoding='utf8')
    with tempfile.TemporaryDirectory() as td:
        temp=Path(td)
        flags=['-std=c++17','-Wall','-Wextra','-Werror','-O2','-fsanitize=undefined','-fno-sanitize-recover=all']
        if args.engine:
            common=args.engine/'common'
            s=readpin(common/'sampling.cpp','0d9546b31b77203cf0f980584fa810773d0edcf68647e593ce106cc4de4b74ff')
            presence=readpin(common/'q4r_presence.hpp','de29ac59362106a7a6512dc5785d5cf8e4bbc073459aa9338619722daf79a0fe')
            (temp/'presence.hpp').write_text(presence,encoding='utf8')
            (temp/'sampler.inc').write_text(s[s.index('static size_t spec_draw('):s.index('// STRIX_SPEC_SAMPLING_STATS=1 (measurement only)')],encoding='utf8')
            flags.append('-DPINNED_SAMPLER')
        (temp/'d2.inc').write_text(code,encoding='utf8')
        out=temp/'test'
        subprocess.run(['g++',*flags,'-I'+td,here/'test_d270.cpp','-o',out],check=True)
        subprocess.run([out],check=True)


if __name__=='__main__': run()
