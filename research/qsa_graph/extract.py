"""Extract the pinned upstream graph builder statements without copying upstream source into Git."""
import argparse,hashlib,json,subprocess
from pathlib import Path
COMMIT="a789d30647934854d4c35743a88fe3278cea4937"
FILES={
    "src/models/block-graph.inc":"34964633faab396052ba7e19e4702c35fbf0f5c2",
    "src/models/qwen4exp.cpp":"ccb615ceec9d5eda22a8b8d5418f95a52edcf013",
    "ggml/src/ggml.c":"3fe549a29581906cabd08f2878bd1526c5a829e3",
    "ggml/src/ggml-impl.h":"ae26e0c23b461b716ed5f91977a419e10556087b",
    "ggml/src/ggml-cuda/ggml-cuda.cu":"86a03d6d5cad9df802d00ce836f7959b2c38fbd9",
    "ggml/src/ggml-cuda/match.inc":"f85fe4e6eaebe7db9fd85380f3048d994edd731f",
    "ggml/src/ggml-cuda/expand.cuh":"37a1ef7e78c9b5f2401a54d0ab5b03ebf105b78b",
    "ggml/src/ggml-cuda/expand.cu":"2a2657007404eec80f91f2811b4d0564c3f57a04",
    "ggml/src/ggml-backend.cpp":"2bc98024cebafc7d03912f73eaeecfe1589dbe81",
}
def unique(s,anchor):
    if s.count(anchor)!=1:raise ValueError("nonunique source anchor: "+anchor)
    return s.index(anchor)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    lock=json.loads((Path(__file__).resolve().parents[2]/"source-lock.json").read_text())
    if lock["engine"]["commit"]!=COMMIT:raise ValueError("source lock mismatch")
    if subprocess.check_output(["git","-C",str(a.upstream),"rev-parse","HEAD"],text=True).strip()!=COMMIT:
        raise ValueError("checkout drift")
    texts={}
    for path,want in FILES.items():
        data=(a.upstream/path).read_bytes()
        got=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
        if got!=want:raise ValueError("blob drift "+path)
        texts[path]=data.decode("utf-8")
    block=texts["src/models/block-graph.inc"]
    start=unique(block,"static ggml_tensor * qwen4exp_select_complete_blocks(")
    block=block[start:]
    anchor="blocks=ggml_reshape_3d(ctx0,ggml_get_rows(ctx0,blocks_view,order),block_budget,n_query,n_stream);"
    unique(block,anchor)
    block=block.replace(anchor,anchor+"\n            probe_sorted=blocks;")
    anchor="ggml_tensor * picked_score=ggml_get_rows(ctx0,score_view,blocks);"
    unique(block,anchor);block=block.replace(anchor,anchor+"\n            probe_picked_score=picked_score;")
    graph=texts["src/models/qwen4exp.cpp"]
    start=unique(graph,"static ggml_tensor * qwen4exp_gather_attn(")
    graph=graph[start:]
    left=unique(graph,"    ggml_tensor * idx = ggml_view_2d(ctx0, top_k, width, n_query, top_k->nb[1], 0);")
    right=unique(graph,"    // strixllama: the cache is read in place through the cell list")
    if left>=right:raise ValueError("metadata range")
    meta=graph[left:right]
    core=texts["ggml/src/ggml.c"]
    start=unique(core,"static bool ggml_is_constant(const struct ggml_tensor * tensor) {")
    stop=core.index("\n}",start)+2
    constant=core[start:stop]
    code=constant+"\n"
    code+="static ggml_tensor *probe_sorted=nullptr,*probe_picked_score=nullptr,*probe_shifted=nullptr;\n"+block+"\n"
    code+="static void metadata(ggml_context *ctx0,ggml_tensor *top_k,int64_t n_query,ggml_tensor *&probe_idx,ggml_tensor *&probe_rows,ggml_tensor *&probe_mask) {\n"
    code+="    const int64_t width=top_k->ne[0],n_sel=(width+255)&~255;\n"+meta
    code+="    probe_idx=idx;probe_rows=rows;probe_mask=mask;probe_shifted=shifted;\n}\n"
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:f.write(code)
    backend=texts["ggml/src/ggml-cuda/ggml-cuda.cu"]
    start=unique(backend,"static bool ggml_cuda_mean4_ranges_overlap(")
    stop=backend.index("\n}",start)+2
    range_fn=backend[start:stop]
    for anchor in ("args.blocks,args.scores,args.cells,args.tail,",
                   "(const ggml_tensor *)args.cast_blocks,(const ggml_tensor *)args.cast_cells,(const ggml_tensor *)args.expanded",
                   "params->add_alloc_dep(params->user_data,const_cast<ggml_tensor *>(input),args.output);"):
        unique(backend,anchor)
    scheduler=texts["ggml/src/ggml-backend.cpp"]
    for anchor in ("struct ggml_tensor * dep = ggml_view_tensor(sched->ctx, keep[k]);",
                   "dep->src[s] = keep[k + s];"):
        unique(scheduler,anchor)
    with a.out.with_name("upstream_match.inc").open("x",encoding="utf-8") as f:
        f.write(range_fn+"\n"+texts["ggml/src/ggml-cuda/match.inc"])
    print("Q4R_QSA_GRAPH_SOURCE files=9 PASS")
if __name__=="__main__":main()
