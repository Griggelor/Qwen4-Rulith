"""Small-T GDP. Reuse Test63's graph/storage guards and MMVQ implementation."""
from pathlib import Path
here=Path(__file__).resolve().parent
def install(src):
    unit=src/'ggml/src/ggml-cuda'
    p=unit/'mmvq.cu'
    code=p.read_text(encoding='utf8')
    assert 'q4r_gdp67_project(' not in code
    p.write_bytes((code+'\n'+(here/'gdp67.cuh').read_text(encoding='utf8')).encode())
    p=unit/'ggml-cuda.cu'
    s=p.read_text(encoding='utf8')
    a=s.index('static bool ggml_cuda_try_qkv_mmq(')
    b=s.index('    static const int logged = fprintf(stderr, "NEMO_QKV_PACK',a)
    block=s[a:b].replace('ggml_cuda_try_qkv_mmq','q4r_gdp67')
    block=block.replace('t < 128 || t > 32768','t < 1 || t > 4 || i+4>=graph->n_nodes')
    block=block.replace('!ggml_cuda_should_use_mmq(GGML_TYPE_Q8_0, cc, t, 0)','!ggml_cuda_should_use_mmvq(GGML_TYPE_Q8_0, cc, t)')
    assert 'should_use_mmq(' not in block and 't > 4' in block
    block=block.replace('    auto * q = graph->nodes[i];','''    const auto on=[](const char * name,bool fallback=false) {
        const auto * p=getenv(name);
        return p ? !strcmp(p,"1") : fallback;
    };
    static const bool active=on("Q4R_GDP67") && on("Q4R_TEST67",true) && on("Q4R_PROFILE",true) &&
        !getenv("STRIX_MMVQ_I8") && !getenv("STRIX_MMVQ_I8_CHECK") && !on("Q4R_COMPAT45");
    if(!active || cc!=GGML_CUDA_CC_OFFSET_AMD+0x1151 ||
        ggml_cuda_info().devices[ctx.device].warp_size!=32 || ctx.curr_stream_no!=0) return false;
    auto * q = graph->nodes[i];''')
    block='''#if defined(GGML_USE_HIP)
extern bool q4r_gdp67_project(ggml_backend_cuda_context &,const ggml_tensor *,
        const ggml_tensor * const *,ggml_tensor *,bool,bool);
'''+block+'''    const auto local=[&](const ggml_tensor * p){
        return p->buffer && p->data && ggml_backend_buffer_is_cuda(p->buffer) &&
            ((ggml_backend_cuda_buffer_context *)p->buffer->context)->device==ctx.device;
    };
    const ggml_tensor * matrices[3]={q->src[0],k->src[0],v->src[0]};
    for (const auto * w : matrices)
        if (!local(w) || ggml_backend_buffer_get_usage(w->buffer)!=GGML_BACKEND_BUFFER_USAGE_WEIGHTS) return false;
    if(!local(out) || !local(x) || ggml_cuda_mean4_ranges_overlap(x,out)) return false;
    const bool check=on("Q4R_NANO_CHECK67"), overlap=on("Q4R_GDP_PARALLEL67");
    if((check || overlap) && !on("GGML_CUDA_DISABLE_GRAPHS")) return false;
    return q4r_gdp67_project(ctx,x,matrices,out,overlap,check);
}
#endif
'''
    anchor='    if (node->op == GGML_OP_MUL_MAT && node->ne[0] == 3072 && ggml_cuda_try_qkv_mmq('
    assert s.count(anchor)==1
    s=s[:a]+block+s[a:]
    s=s.replace(anchor,'''#if defined(GGML_USE_HIP)
    if(node->op==GGML_OP_MUL_MAT && node->ne[0]==3072 && node->ne[1]<=4 &&
            q4r_gdp67(*cuda_ctx,cgraph,i)) return 4;
#endif
'''+anchor)
    p.write_bytes(s.encode())
