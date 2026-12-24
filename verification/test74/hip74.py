"""Add short-target graph replay controls to the pinned Test73 backend."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
unit='ggml/src/ggml-cuda/'
def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Test74 drift '+a[:64])
    return s.replace(a,b)
def guard(code):
    return '\n#if defined(_WIN32) && defined(GGML_USE_HIP)\n    '+code+'\n#endif\n'
def transform(s):
    anchor='static int q4r_timeline62() {'
    s=once(s,anchor,(here/'replay74.inc').read_text(encoding='utf8')+anchor+
           guard('if(q4r74::metrics()==0) return 0;'))
    a='    g_strix_tl_cur = nullptr;\n    const int every = strix_tl_every();'
    s=once(s,a,a+guard('if(q4r74::metrics()==1) return;'))
    a='q4r_gdp67(*cuda_ctx,cgraph,i)) return 4;'
    s=once(s,a,a.split(' return')[0]+' {'+guard('q4r74::current.add(unsigned(node->ne[1]));')+'        return 4;\n    }')
    a='    bool graph_evaluated_or_captured = false;'
    s=once(s,a,a+guard('q4r74::current={};'))
    a='        CUDA_CHECK(cudaGraphLaunch(graph->instance, cuda_ctx->stream()));'
    s=once(s,a,guard('if(cuda_graph_update_required) graph->q4r74_rows=q4r74::current.eligible();')+a+
        guard('q4r74::observe(cuda_ctx,cuda_graph_update_required ? 1 : 2,graph->q4r74_rows,cuda_ctx->stream());'))
    a='    strix_tl_after(cuda_ctx, graph_key,!use_cuda_graph'
    s=once(s,a,guard('if(!use_cuda_graph) q4r74::observe(cuda_ctx,0,q4r74::current.eligible(),nullptr);')+a)
    for op,copy in [('get_tensor_async','true'),('synchronize','false')]:
        start=s.index('static void ggml_backend_cuda_'+op+'(')
        pos=s.index('backend->context;',start)+len('backend->context;')
        if pos-start>470: raise ValueError('observer anchor '+op)
        s=s[:pos]+guard('q4r74::counts.next(cuda_ctx,'+copy+');')+s[pos:]
    return s
def install(src):
    pins=json.loads((here.parent/'test73/hip.json').read_bytes())['hip73']
    pins[unit+'common.cuh']=json.loads((here.parents[1]/'research/test63/expected.json').read_bytes())[unit+'common.cuh']
    result={}
    for path in (unit+'ggml-cuda.cu',unit+'common.cuh'):
        b=(src/path).read_bytes()
        if hashlib.sha256(b).hexdigest()!=pins[path]['sha256']: raise ValueError('Test73 input drift '+path)
        s=b.decode()
        a='struct ggml_cuda_graph {'
        result[path]=(transform(s) if path.endswith('.cu') else
            once(s,a,a+guard('unsigned q4r74_rows=0;'))).encode()
    for path,b in result.items(): (src/path).write_bytes(b)
    return {path:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest()) for path,b in result.items()}
