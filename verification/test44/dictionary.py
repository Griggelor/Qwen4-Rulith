"""Compile the actual dictionary mode gate and exercise all pre-existing permissions."""
from itertools import product
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main(root, compiler):
    source=(root/'tools/server/server-context.cpp').read_text(encoding='utf-8')
    begin=source.index('    static int q4r_env_state(')
    end=source.index('    static bool q4r_feature_on(',begin)
    f=source[begin:end]
    if source.count('q4r_dictionary44(slot.chat37.use_lex, slot.chat37.use_echo);')!=3:
        raise ValueError('family coverage changed')
    main=r"""
int main(int argc, char ** argv) {
    if (argc != 3) return 2;
    const bool exact = argv[1][0]=='1', allow_phrase = argv[2][0]!='0';
    for (int pair=0; pair<4; ++pair) {
        bool a=pair&1, b=pair&2;
        const bool l=a && !exact, p=b && !exact && allow_phrase;
        q4r_dictionary44(a,b);
        q4r_dictionary44(a,b);
        if (a!=l || b!=p) return 1;
    }
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'gate.cpp'
        path.write_text('#include <cstdlib>\n#include <cstring>\n'+f+main)
        exe=path.with_suffix('.exe')
        subprocess.run([compiler,'-std=c++17','-D_CRT_SECURE_NO_WARNINGS',str(path),'-o',str(exe)],check=True)
        for exact,phrase in product([None,'0','1'],repeat=2):
            env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
            if exact is not None:
                env['Q4R_EXACT_ONLY44']=exact
            if phrase is not None:
                env['Q4R_PHRASE44']=phrase
            subprocess.run([str(exe),exact or '-',phrase or '-'],env=env,check=True)
    print('PASS 36 dictionary combinations, all prior permission pairs, idempotent application')


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2])
