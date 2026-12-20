"""Compile expressions from the exact staged server and both model handoffs."""
from pathlib import Path
import tempfile
import subprocess
import sys

base=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
srv=root/'tools/server'
common=root/'common'
s=(srv/'server-context.cpp').read_text(encoding='utf-8')
spec=(common/'speculative.cpp').read_text(encoding='utf-8')
def part(text,a,b):
    if text.count(a)!=1: raise ValueError('anchor '+a)
    i=text.index(a)
    return text[i:text.index(b,i)]
for key in ('Q4R_COPY42 schema=1 active=1','Q4R_DRAFT42 schema=1 active=%d',
            'lk.copy42.limit ? 7 : 3','copy_limit42(slot,user_cap,table_cap,slot.get_n_draft_max())',
            'copy_limit42(slot,runtime_cap,table_cap,remaining)','copy42.commit(width,accepted);'):
    if key not in s: raise ValueError('missing server contract '+key)
if 'llama_token lookup32[7]' not in (common/'speculative.h').read_text(encoding='utf-8'):
    raise ValueError('width drift')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,body in [
        ('lookup',part(s,'struct q4r_lookup32 {','struct server_slot {')),
        ('muse',part(spec,'        if (q4r_muse35 && n_seq == 1 && dparams.size() == 1 && dparams[0].muse_chat39)', '\n\n        // build one batch')),
        ('mtp',part(spec,'        if (n_seq==1 && dparams.size()==1 && dparams[0].drafting && dparams[0].sample &&\n                dparams[0].sample->width32>0)', '\n\n        batch.clear();'))]:
        (p/(name+'.inc')).write_text(body,encoding='utf-8')
    for fname in ('copy','draft42','flash'):
        main=base/(fname+'.cpp')
        if fname=='flash':
            main=p/'flash.cpp'
            main.write_text('#include "copy42.h"\n'+(base.parent/'test41/flash.cpp').read_text(encoding='utf-8'),encoding='utf-8')
        out=p/(fname+'.exe')
        subprocess.run([sys.argv[2],'-std=c++17','-O2','-Wall','-Wextra','-Werror',
                        '-I'+str(p),'-I'+str(srv),'-I'+str(common),
                        str(main),'-o',str(out)],check=True)
        subprocess.run([str(out)],check=True)
