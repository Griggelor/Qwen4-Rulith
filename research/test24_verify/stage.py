"""Reproduce the exact Test22 engine, then add a single guarded HIP fusion."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(p):
    return (HERE/p).read_text(encoding="utf-8").rstrip()
def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError("anchor "+old[:80])
    result=text.replace(old,new)
    if result.count(new)!=1 or result.replace(new,old)!=text:
        raise ValueError("nonreversible change")
    return result

def patch(tree):
    pins=json.loads(read("parent.json"))
    for rel,expected in pins.items():
        if hashlib.sha256((tree/rel).read_bytes()).hexdigest()!=expected:
            raise ValueError("Test22 source drift "+rel)
    q=tree/"src/models/qwen4exp.cpp"
    c=tree/"ggml/src/ggml-cuda/ggml-cuda.cu"
    h=c.with_name("common.cuh")
    header=h.read_bytes().decode()
    key="struct ggml_backend_cuda_context {"
    header=once(header,key,key+"""
#ifdef GGML_USE_HIP
    void * q4r_angles24_ptr = nullptr;
    int q4r_state24[41] = {};
#endif""")
    model=q.read_bytes().decode()
    backend=c.read_bytes().decode()
    old="        ggml_tensor * members = ggml_get_rows(ctx0, k_all, cells_idx);"
    model=once(model,old,old+'''
        static const bool pool24=q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_POOL24"));
        if (pool24 && inp->fresh_rows && cells_idx==inp->blk_cells && !inp->kb_bid_rows &&
                n_tps==3 && il>=0 && il<=40 && nb_out==n_blocks && r==4 && n_stream==1) {
            ggml_format_name(members,"q4r_pool24_%02d",int(il));
        }''')
    a="static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {"
    backend=once(backend,a,read("match.inc")+"\n\n"+read("hip.inc")+"\n\n"+a)
    a="                ggml_cuda_op_get_rows_mean4(*cuda_ctx, match.src, match.ids, match.dst);"
    backend=once(backend,a,'''#ifdef GGML_USE_HIP
                if (!getenv("STRIX_RMS_VEC")) {
                    const int fused=q4r_pool24_try(*cuda_ctx,cgraph,i,match);
                    if (fused) return fused;
                }
#endif
'''+a)
    a="                    params->add_alloc_dep(params->user_data, const_cast<ggml_tensor *>(pool.src), pool.dst);"
    backend=once(backend,a,'''                    q4r_pool24_match extended{};
                    if (q4r_pool24_match_graph(cgraph,i,pool,extended)) {
                        for (const auto * input : {extended.raw,extended.ids,extended.weight,extended.pos}) {
                            params->add_alloc_dep(params->user_data,const_cast<ggml_tensor *>(input),extended.dst);
                        }
                    }
'''+a)
    # Use the actual backend prefix matcher in the CPU graph fixture.
    start=backend.index("struct ggml_cuda_get_rows_mean4_match {")
    end=backend.index("static bool ggml_cuda_mean4_ranges_overlap",start)
    (tree.parent/"pool24_prefix.inc").write_bytes(backend[start:end].encode())
    anchor="    if (copy_event != nullptr) {"
    start=backend.index("ggml_backend_cuda_context::~ggml_backend_cuda_context() {")
    end=backend.index("// cuda buffer",start)
    backend=backend[:start]+once(backend[start:end],anchor,"""#ifdef GGML_USE_HIP
    if (q4r_angles24_ptr) CUDA_CHECK(cudaFree(q4r_angles24_ptr));
#endif
"""+anchor)+backend[end:]
    h.write_bytes(header.encode())
    q.write_bytes(model.encode())
    c.write_bytes(backend.encode())

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(HERE.parent/"test22_presence/stage.py"),"--engine",str(tree)],check=True)
    patch(tree)
