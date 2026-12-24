"""Install Test68 on the exact staged Test67 HIP source, preserving the old route."""
from pathlib import Path
import hashlib, json
here=Path(__file__).resolve().parent

def once(s,old,new):
    if s.count(old)!=1:
        raise ValueError('Test68 anchor: '+old[:60])
    return s.replace(old,new)

def transform(s):
    # Reuse the exact tile function with a different bijection of physical
    # workgroups onto logical tiles. Four adjacent groups use one weight slice.
    kernel=s[s.index('static __global__ void __launch_bounds__(256) q4r67_qkv('):s.index('// P2. Consume exactly')]
    tiled=once(kernel,'q4r67_qkv(','q4r68_qkv(')
    tiled=once(tiled,'row=blockIdx.x*I, col=blockIdx.y*J',
               'row=(blockIdx.x>>2)*I, col=(blockIdx.y*4+(blockIdx.x&3))*J')
    s=once(s,kernel,kernel+tiled)
    anchor='static void ggml_cuda_mul_mat_q_impl('
    s=once(s,anchor,(here/'hip68.cuh').read_text(encoding='utf-8')+'\n'+anchor)
    launch=s[s.index('                    q4r67_qkv<<<'):s.index('                    CUDA_CHECK(cudaGetLastError());',s.index('q4r67_qkv<<<'))]
    new=once(launch,'q4r67_qkv<<<dim3(132,ne11/128)','q4r68_qkv<<<dim3(528,ne11/512)')
    s=once(s,launch+'                    CUDA_CHECK(cudaGetLastError());',
           '                    if (q4r68_enabled()) {\n'+new+'                    } else {\n'+launch+
           '''                    }
                    CUDA_CHECK(cudaGetLastError());
                    q4r68_report(false,int(ne11),q4r68_event::swizzle,check67);''')
    s=once(s,'''                    return;
                }
            }
#endif

            // Same K, quantizer''','''                    return;
                }
                q4r68_report(false,int(ne11),q4r68_event::config);
            } else {
                q4r68_report(false,int(ne11),!p167 ? q4r68_event::override_flag :
                    (ne11!=512 && ne11!=1024 && ne11!=2048) ? q4r68_event::shape : q4r68_event::layout);
            }
#endif

            // Same K, quantizer''')
    # A nonfused matched projection may also be a standalone matrix. This
    # event records its layout, not a proof of a missed graph fusion.
    s=once(s,'        if (qkv) {\n\n#ifdef GGML_USE_HIP','''#ifdef GGML_USE_HIP
        if (!qkv && ne00==3072 && ne01==3072 && ne11>=128 && ne11<=2048 && src0->type==GGML_TYPE_Q8_0)
            q4r68_report(false,int(ne11),q4r68_event::layout);
#endif
        if (qkv) {

#ifdef GGML_USE_HIP''')
    s=once(s,'''    if (down) {
        GGML_ASSERT(J_best''','''    if (!down && ne00==768 && ne01==4096 && ne02==512 && ne12>=17 && ne12<=2048 &&
            src0->type==GGML_TYPE_MXFP4) q4r68_report(true,int(ne12),q4r68_event::layout);
    if (down) {
        GGML_ASSERT(J_best''')
    # W1 and W2 use a relative header offset. Passing zero reads the sorted
    # queue directly. Reconstruct the original lists in Check on the same
    # stream only AFTER both candidate W2 consumers have finished.
    s=once(s,'        ggml_cuda_pool_alloc<uint32_t> descriptors(ctx.pool(), split60 ? 2*capacity+2 : capacity);',
           '''        const bool scan68=split67 && q4r68_enabled();
        const int head68=scan68 ? 0 : capacity;
        const int words68=scan68 && !check67 ? capacity+2 : split60 ? 2*capacity+2 : capacity;
        if (!split67) q4r68_report(true,int(ne12),!p267 ? q4r68_event::override_flag :
                (ne12<17 || ne12>2048) ? q4r68_event::shape : q4r68_event::layout);
        ggml_cuda_pool_alloc<uint32_t> descriptors(ctx.pool(),words68);''')
    s=once(s,'        if (split60) {\n            w1_lists60<<<','''        if (scan68) {
            q4r68_lists<<<1,512,0,stream>>>(expert_bounds,descriptors.get());
        } else if (split60) {
            w1_lists60<<<''')
    s=once(s,'hidden.get(), routes, min_width, capacity, split60);','hidden.get(), routes, min_width, head68, split60);')
    s=once(s,'descriptors.get(),capacity,dst67,routes);','descriptors.get(),head68,dst67,routes);')
    s=once(s,'template<bool short_tiles>\nstatic __global__ void __launch_bounds__(256) q4r67_w2(',
           'template<bool short_tiles,bool skip_last=false>\nstatic __global__ void __launch_bounds__(256) q4r67_w2(')
    s=once(s,'''            out67,dst+row,128,routes,768,live,128,false,16);
        __syncthreads();''','''            out67,dst+row,128,routes,768,live,128,false,16);
        // All threads agree whether this workgroup will reuse its LDS.
        if (!skip_last || i+int(gridDim.y)<total) __syncthreads();''')
    s=once(s,'''            queued67(q4r67_w2<false>,lds);
            queued67(q4r67_w2<true>,short_lds60);
            if (check67) {''','''            if (scan68) {
                queued67(q4r67_w2<false,true>,lds);
                queued67(q4r67_w2<true,true>,short_lds60);
                q4r68_report(true,int(ne12),q4r68_event::scan,check67,words68);
            } else {
                queued67(q4r67_w2<false>,lds);
                queued67(q4r67_w2<true>,short_lds60);
            }
            if (check67) {
                if (scan68) {
                    w1_lists60<<<1,512,0,stream>>>(expert_bounds,descriptors.get(),capacity);
                    CUDA_CHECK(cudaGetLastError());
                }''')
    return s

def install(src):
    unit='ggml/src/ggml-cuda/mmq.cu'
    raw=(src/unit).read_bytes()
    pin=json.loads((here.parent/'test67/hip.json').read_bytes())['hip67'][unit]
    if hashlib.sha256(raw).hexdigest()!=pin['sha256']:
        raise ValueError('Test67 staged mmq.cu hash')
    result=transform(raw.decode().replace('\r\n','\n'))
    (src/unit).write_bytes((result.replace('\n','\r\n') if b'\r\n' in raw else result).encode())
