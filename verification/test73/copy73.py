"""Opt-in weak-copy selector on the pinned LF Test72 server."""
from pathlib import Path

here = Path(__file__).resolve().parent


def transform(s, fixture=False):
    def edit(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise ValueError('copy73 anchor drift ' + a[:72])
        s = s.replace(a, b)

    a = 'struct dictionary {\n    int match = 0;\n    policy70 yield70;\n    feedback71 copy71;\n'
    edit(a+'    length72 copy72;',
         (here/'copy73.inc').read_text(encoding='utf-8')+'\n'+a+'    length73 copy72;')
    edit('        copy72=length72();', '        copy72=length73();')
    a = '                            q4r63::flag("Q4R_TEST72") && q4r63::flag("Q4R_COPY72");'
    edit(a, a+'''
                        slot.dict66.index.copy72.active73=slot.dict66.index.copy72.enabled &&
                            q4r63::flag("Q4R_TEST73") && q4r63::flag("Q4R_COPY73");''')
    return s
