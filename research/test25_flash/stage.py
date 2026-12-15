"""Reproduce the exact Test24 manifest before applying the three Test25 deltas."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"test24_verify"

def read(p):
    return p.read_text(encoding="utf-8").rstrip()

def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError("anchor "+old[:80])
    result=text.replace(old,new)
    if result.count(new)!=1 or result.replace(new,old)!=text:
        raise ValueError("nonreversible change")
    return result

def patch(tree):
    pins=json.loads(read(HERE/"parent.json"))
    if len(pins)!=40: raise ValueError("Test24 file count")
    for rel,expected in pins.items():
        if hashlib.sha256((tree/rel).read_bytes()).hexdigest()!=expected:
            raise ValueError("Test24 source drift "+rel)
    q=tree/"src/models/qwen4exp.cpp"
    c=tree/"ggml/src/ggml-cuda/ggml-cuda.cu"
    h=c.with_name("common.cuh")
    header=once(h.read_bytes().decode(),"int q4r_state24[41] = {};","int q4r_state25[3][48][4] = {};")
    model=q.read_bytes().decode()
    key='#include "q4r_fresh_score.hpp"'
    model=once(model,key,key+"\n"+read(HERE/"gate.inc"))
    key="    auto build_block_keys = [&]("
    model=once(model,key,read(HERE/"model.inc")+"\n"+key)
    model=once(model,'''        static const bool pool24=q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_POOL24"));
        if (pool24 && inp->fresh_rows && cells_idx==inp->blk_cells && !inp->kb_bid_rows &&
                n_tps==3 && il>=0 && il<=40 && nb_out==n_blocks && r==4 && n_stream==1) {
            ggml_format_name(members,"q4r_pool24_%02d",int(il));
        }''','''        if (family25 && cells_idx==inp->blk_cells && nb_out==n_blocks) {
            ggml_format_name(members,"q4r_pool25_%02d_%d%d",int(il),family25,int(n_tps));
        }''')
    model=once(model,'                pooled = ggml_cast(ctx0, ggml_cast(ctx0, pooled, GGML_TYPE_F16), GGML_TYPE_F32);',
        '''                auto * rounded=ggml_cast(ctx0,pooled,GGML_TYPE_F16);
                if (family25>=2) ggml_set_name(rounded,"q4r_flash_f16");
                pooled=ggml_cast(ctx0,rounded,GGML_TYPE_F32);''')
    backend=c.read_bytes().decode()
    for f in ["match.inc","hip.inc"]:
        backend=once(backend,read(PREV/f),read(HERE/f))
    for name in ("q4r_pool24_match extended","q4r_pool24_match_graph(cgraph","q4r_pool24_try(*cuda_ctx"):
        backend=once(backend,name,name.replace("24","25"))
    start=backend.index("struct ggml_cuda_get_rows_mean4_match {")
    end=backend.index("static bool ggml_cuda_mean4_ranges_overlap",start)
    (tree.parent/"pool25_prefix.inc").write_bytes(backend[start:end].encode())
    h.write_bytes(header.encode())
    q.write_bytes(model.encode())
    c.write_bytes(backend.encode())

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(PREV/"stage.py"),"--engine",str(tree)],check=True)
    patch(tree)
