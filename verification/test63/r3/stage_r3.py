"""Reapply R1 and R2 fixes from source. R3 never imports any R2 binaries."""
import sys, json, shutil
from pathlib import Path
import protect, context
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'recovery'))
import common63r2 as parent
from portable import digest, require

def apply(src,work):
    proof=parent.recover(src,work)
    expected=parent.stage.verify(src,work/'expected-r2.json')
    protect.apply(src)
    context.apply(src)
    folder=src/'tools/server'
    shutil.copyfile(here/'health63r3.h',folder/'health63r3.h')
    path=folder/'server.cpp'
    s=path.read_text(encoding='utf-8')
    def insert(line,new):
        nonlocal s
        require(s.count(line)==1,'policy anchor')
        s=s.replace(line,line+'\n'+new)
    insert('struct q4r_perf_header {','    bool nano_split63r3=false;')
    insert('    if (!g) return h;', '''    h.nano_split63r3=q4r_perf_string(g.get(),"general.architecture","nemochonk") &&
            q4r_perf_u32(g.get(),"nemochonk.block_count")==40 &&
            q4r_perf_u32(g.get(),"nemochonk.embedding_length")==3072 &&
            q4r_perf_u32(g.get(),"nemochonk.nextn_predict_layers",0)==0;''')
    insert('    bool mtp=false,dflash=false,nano39=false,muse39=false;', '    bool embedded63r3=false,split63r3=false;')
    insert('            const auto target=q4r_perf_header_read(p.model.path);',
           '            embedded63r3=target.nano39; split63r3=target.nano_split63r3;')
    insert('    // New independent default bits: keep the Test10 profile ABI stable.',r'''    // The R3 launcher delegates the PP default, preserving explicit overrides.
    // Unknown/split targets stay on the pre-grouping route. Retain the proven
    // embedded Nano profile without treating projectors as evidence of images.
    const bool auto63r3=read("Q4R_AUTO_PP63R3","1")==1;
    const bool pinned63r3=std::getenv("Q4R_NANO_PREFILL62")!=nullptr;
    if (auto63r3 && !pinned63r3 && embedded63r3 && !set("Q4R_NANO_PREFILL62","1")) return false;
    SRV_INF("Q4R_ROUTE63R3 embedded=%d split=%d automatic=%d explicit=%d grouped_requested=%d target_check=1\n",
            int(embedded63r3),int(split63r3),int(auto63r3),int(pinned63r3),
            int(read("Q4R_NANO_PREFILL62","1")==1));''')
    path.write_bytes(s.encode())
    changed={}
    for file in ('server.cpp','server-common.cpp','server-context.cpp','health63r3.h'):
        name='tools/server/'+file
        data=(src/name).read_bytes()
        changed[name]=dict(bytes=len(data),sha256=digest(data))
        require(expected.get(name)!=changed[name],name)
    expected.update(changed)
    proof['server']=changed
    (work/'expected-r3.json').write_text(json.dumps(expected,indent=2))
    parent.stage.verify(src,work/'expected-r3.json')
    return proof
