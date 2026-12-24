"""Install HIP draft-only projection. Keep the host sampler and dense logits ABI."""
from pathlib import Path
here=Path(__file__).resolve().parent

def once(s,old,new):
    if s.count(old)!=1:
        raise ValueError('head67 anchor drift '+old[:60])
    return s.replace(old,new)

def install(src:Path):
    folder=src/'ggml/src/ggml-cuda'
    for name in ('ggml-cuda.cu','mmvq.cu'):
        p=folder/name
        raw=p.read_bytes()
        s=raw.decode('utf-8').replace('\r\n','\n')
        if 'q4r_head67_run' in s:
            raise ValueError('head67 already installed')
        if name=='ggml-cuda.cu':
            anchor='    std::mutex glim_mutex;'
            s=once(s,anchor,anchor+'''
    void *head67_data=nullptr;
    const void *head67_src=nullptr;
    int head67_bits=0;
    bool head67_disabled=false;''')
            anchor='        if (!glim_half.empty()) {'
            s=once(s,anchor,'''        if (head67_data) {
            ggml_cuda_set_device(device);
            CUDA_CHECK(cudaFree(head67_data));
        }
'''+anchor)
            anchor='#include "screen54-shadow.cuh"'
            s=once(s,anchor,anchor+'\n'+(here/'head67_dispatch.cuh').read_text(encoding='utf-8'))
            anchor='        ggml_cuda_mul_mat_vec_q(ctx, src0, src1, nullptr, dst);'
            s=once(s,anchor,'''#if defined(GGML_USE_HIP)
        if (ne11==1 && ne01==262144 && q4r_head67_try(ctx,src0,src1,dst)) return;
#endif
'''+anchor)
        else:
            anchor='void ggml_cuda_op_mul_mat_vec_q('
            s=once(s,anchor,'#include <cmath>\n'+(here/'head67.cuh').read_text(encoding='utf-8')+'\n'+anchor)
        if b'\r\n' in raw: s=s.replace('\n','\r\n')
        p.write_bytes(s.encode('utf-8'))
