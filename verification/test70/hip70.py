"""Generate Radeon experiments only on the exact Test69 input sources."""
import hashlib

BEFORE = {
    'ggml-cuda.cu': '6fa62b71dddbc1a538b9d649a3bb6a079a729f21cee6fa367de8ea7b4f85ef61',
    'mmb.cu': '5b3efea4922f01c61ea304f3dd597e54eee8d21aefb4a90844a105e39d88dbf3',
    'mmvq.cu': 'bca3ba3ba72a25fd540d755e5332a57c12c565fa080bf395b90eb10660707ccb',
    'mmq.cu': '7bfe8ba991fbbf7f221273c81d5db239e029ce447ff81bc154483e1dcf80f99c',
}
AFTER = {
    'ggml-cuda.cu': 'cba4d73db3297589eee3b4ddac6e9beb6733d7c5916a47db2b130aabf257f04b',
    'mmb.cu': 'f63d1f4c3f74ea9d5ab8744c56a228fecfe7a85a3bdf0981e464de39bd6b8ab5',
    'mmq.cu': 'd7aab74ace3eb16ae1965c086db7ae51dc5ca63d43cc5985c23393af7ebe074b',
    'mmvq.cu': 'dbf791a05cf0a7d0e75d0dc1d7ec9d363e6a92b013571ae40782c96ecac35722',
}


def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Test70 anchor drift: ' + old[:65])
    return s.replace(old, new)


# Reuse the pinned activation cache, padded stride, fragment unpack and
# ordered WMMA operations. Each CTA handles exactly one weight matrix.
MMB = r"""
#ifdef GGML_USE_HIP
namespace {
static __global__ void __launch_bounds__(MMB_NT, 2)
q4r70_mmb_qkv(const uint8_t * Q, const uint8_t * K, const uint8_t * V,
        const uint16_t * X, float * D, int ldx) {
    constexpr int width=128, cols=256, inner=3072, stride=16896;
    constexpr size_t pitch=inner/32*34;
    __shared__ __align__(16) uint16_t As[width*MMB_LDS_STRIDE];
    __shared__ __align__(16) uint16_t Bs[cols*MMB_LDS_STRIDE];
    // Two adjacent token tiles per weight tile. All rows and columns are live.
    const int m=int(blockIdx.x>>1)*width;
    const int t=(int(blockIdx.y)*2+int(blockIdx.x&1))*cols;
    const auto * W=m<3072 ? Q : m<12288 ? K : V;
    const int local=m-(m<3072 ? 0 : m<12288 ? 3072 : 12288);
    mmb_tile_gemm<128,256,64,64,1,false>(W+size_t(local)*pitch,pitch,width,X,inner,
        [=](int j){return t+j;},D,(uint16_t *)nullptr,true,stride,
        [=](int j){return t+j;},m,cols,As,Bs,ldx);
}
static __global__ void q4r70_bits(const float * ref,const float * out,int n,unsigned * mismatch) {
    const int i=int(blockIdx.x)*256+int(threadIdx.x);
    if(i<n && __float_as_uint(ref[i])!=__float_as_uint(out[i])) atomicExch(mismatch,1u);
}
}
bool q4r70_mmb_project(ggml_backend_cuda_context & ctx, const ggml_tensor * x,
        const ggml_tensor * const * matrices,ggml_tensor * out,bool check) {
    const int t=int(x->ne[1]), stride=16896;
    const auto stream=ctx.stream();
    if(check) {
        hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(stream,&cap));
        if(cap!=hipStreamCaptureStatusNone) return false;
    }
    int64_t ld=0;
    const auto * X=mmb_bf16_activation(ctx,x,size_t(t)*3072,stream,3072,&ld);
    float * dst=(float *)out->data;
    ggml_cuda_pool_alloc<float> test(ctx.pool());
    float * target=check ? test.alloc(size_t(t)*stride) : dst;
    q4r70_mmb_qkv<<<dim3(264,t/512),MMB_NT,0,stream>>>(
        (const uint8_t *)matrices[0]->data,(const uint8_t *)matrices[1]->data,
        (const uint8_t *)matrices[2]->data,X,target,int(ld));
    CUDA_CHECK(cudaGetLastError());
    if(check) {
        ggml_cuda_pool_alloc<float> ref(ctx.pool(),size_t(t)*9216);
        int start=0;
        for(int p=0;p<3;++p) {
            const int rows=int(matrices[p]->ne[1]);
            const auto * w=(const uint8_t *)matrices[p]->data;
            if(rows>=6144)
                mmb_dense_kernel<128,256,64,64,1><<<dim3(rows/128,t/256),MMB_NT,0,stream>>>(
                        w,X,ref.get(),nullptr,true,rows,3072,t,int(ld));
            else
                mmb_dense_kernel<128,128,32,64,1><<<dim3(rows/128,t/128),MMB_NT,0,stream>>>(
                        w,X,ref.get(),nullptr,true,rows,3072,t,int(ld));
            CUDA_CHECK(cudaGetLastError());
            CUDA_CHECK(cudaMemcpy2DAsync(dst+start,stride*sizeof(float),ref.get(),rows*sizeof(float),
                        rows*sizeof(float),t,cudaMemcpyDeviceToDevice,stream));
            start+=rows;
        }
        ggml_cuda_pool_alloc<unsigned> flag(ctx.pool(),1);
        CUDA_CHECK(cudaMemsetAsync(flag.get(),0,sizeof(unsigned),stream));
        q4r70_bits<<<(stride*t+255)/256,256,0,stream>>>(dst,target,stride*t,flag.get());
        CUDA_CHECK(cudaGetLastError());
        unsigned mismatch=0;
        CUDA_CHECK(cudaMemcpyAsync(&mismatch,flag.get(),sizeof(unsigned),cudaMemcpyDeviceToHost,stream));
        CUDA_CHECK(cudaStreamSynchronize(stream));
        static std::atomic<bool> reported[4]{};
        if(mismatch || !reported[t==512 ? 0 : t==1024 ? 1 : t==2048 ? 2 : 3].exchange(true))
            fprintf(stderr,"Q4R_CHECK70 path=mmb rows=%d equal=%d reference=1\n",t,int(!mismatch));
        if(mismatch) GGML_ABORT("Q4R_CHECK70 MMB mismatch");
    }
    return true;
}
#endif
"""

DISPATCH = r"""
#ifdef GGML_USE_HIP
extern bool q4r70_mmb_project(ggml_backend_cuda_context &, const ggml_tensor *,
        const ggml_tensor * const *,ggml_tensor *,bool);
static bool q4r70_prefill(ggml_backend_cuda_context & ctx, ggml_cgraph * graph, int i) {
    const auto on=[](const char * name,bool fallback=false) {
        const auto * p=getenv(name);
        return p ? !strcmp(p,"1") : fallback;
    };
    static const bool active=on("Q4R_P170") && on("Q4R_NANO_P1_67") && on("Q4R_TEST70",true) &&
        on("Q4R_PROFILE",true) && on("Q4R_TEST67",true) && on("Q4R_TEST68",true) && on("Q4R_TEST69",true) &&
        !on("Q4R_COMPAT45");
    if(!active) return false;
    const auto & dev=ggml_cuda_info().devices[ctx.device];
    auto * q=graph->nodes[i];
    const int64_t t=q->ne[1];
    if(t<128 || t>32768) return false;
    static const bool check=on("Q4R_NANO_CHECK67");
    static const bool enabled=!getenv("NEMO_QKV_PACK") || atoi(getenv("NEMO_QKV_PACK"))!=0;
    static const bool wide=on("Q4R_WIDE70");
    int supported=0;
    const auto report=[&](int code,const char *reason,bool queued=false) {
        static std::atomic<unsigned> calls[16][5]{};
        const int group=t==512 ? 0 : t==1024 ? 1 : t==2048 ? 2 : t==4096 ? 3 : 4;
        const auto count=1+calls[code][group].fetch_add(1,std::memory_order_relaxed);
        if(count==1 || (queued && !(count&(count-1)))) {
            hipStreamCaptureStatus cap=hipStreamCaptureStatusNone;
            CUDA_CHECK(hipStreamIsCapturing(ctx.stream(),&cap));
            fprintf(stderr,"Q4R_P170 rows=%d path=%s reason=%s mmb=%d enqueue=%d check=%d capture=%d calls=%u\n",
                    int(t),queued ? "mmb" : code==11 ? "mmq" : "skip",reason,supported,int(queued),
                    int(check),int(cap!=hipStreamCaptureStatusNone),count);
        }
        return queued;
    };
    if(!enabled || dev.cc!=GGML_CUDA_CC_OFFSET_AMD+0x1151 || dev.warp_size!=32 ||
            ctx.curr_stream_no!=0 || !ctx.stream_context().concurrent_events.empty() ||
            (check && !on("GGML_CUDA_DISABLE_GRAPHS"))) return report(0,"policy");
    if(t!=512 && t!=1024 && t!=2048 && !(wide && t==4096)) return report(1,"shape");
    if(i+4>=graph->n_nodes || !ggml_can_fuse_subgraph(graph,i,
            {GGML_OP_MUL_MAT,GGML_OP_MUL_MAT,GGML_OP_CONCAT,GGML_OP_MUL_MAT,GGML_OP_CONCAT},{i+4}))
        return report(2,"graph");
    auto * k=graph->nodes[i+1];
    auto * qk=graph->nodes[i+2];
    auto * v=graph->nodes[i+3];
    auto * out=graph->nodes[i+4];
    auto * x=q->src[1];
    const int last=i+4;
    if(qk->src[0]!=q || qk->src[1]!=k || out->src[0]!=qk || out->src[1]!=v ||
            qk->op_params[0]!=0 || out->op_params[0]!=0 || k->ne[0]!=9216 || v->ne[0]!=4608 ||
            x->type!=GGML_TYPE_F32 || x->ne[0]!=3072 || x->ne[1]!=t || !ggml_is_matrix(x) ||
            !ggml_is_contiguous(x) || out->type!=GGML_TYPE_F32 || out->ne[0]!=16896 ||
            out->ne[1]!=t || !ggml_is_matrix(out) || !ggml_is_contiguous(out))
        return report(3,"layout");
    if(!ggml_cuda_check_fusion_memory_ranges(graph,i,5,&last,1)) return report(4,"memory");
    const auto local=[&](const ggml_tensor * p){
        return p->buffer && p->data && ggml_backend_buffer_is_cuda(p->buffer) &&
            ((ggml_backend_cuda_buffer_context *)p->buffer->context)->device==ctx.device;
    };
    if(!local(out) || !local(x) || ggml_cuda_mean4_ranges_overlap(x,out) ||
            ggml_cuda_mmb_is_bf16_only(out) || ggml_cuda_mmb_is_bf16_only(x) ||
            (x->view_src && ggml_cuda_mmb_is_bf16_only(x->view_src))) return report(5,"storage");
    for(auto * p : {q,k,v}) {
        const auto * w=p->src[0];
        if(p->src[1]!=x || p->type!=GGML_TYPE_F32 || p->ne[1]!=t || !ggml_is_matrix(p) ||
                !ggml_is_contiguous(p) || p->op_params[1]==GGML_HINT_SRC0_IS_HADAMARD ||
                ggml_cuda_mmb_is_bf16_only(p) || w->op!=GGML_OP_NONE || w->type!=GGML_TYPE_Q8_0 ||
                w->ne[0]!=3072 || w->ne[1]!=p->ne[0] || !ggml_is_matrix(w) ||
                !ggml_is_contiguous(w) || !local(w) || ggml_cuda_mean4_ranges_overlap(w,out) ||
                ggml_backend_buffer_get_usage(w->buffer)!=GGML_BACKEND_BUFFER_USAGE_WEIGHTS)
            return report(6,"weights");
        supported+=int(ggml_cuda_mmb_supported_mm(w,x,p));
    }
    if(!supported) return report(11,"native_mmq");
    if(supported!=3) return report(7,"mixed");
    const ggml_tensor * matrices[3]={q->src[0],k->src[0],v->src[0]};
    if(!q4r70_mmb_project(ctx,x,matrices,out,check)) return report(8,"capture");
    return report(9,"fused",true);
}
#endif
"""


# Widen the existing Nano pair only when both the producer and its
# consumers opt in to 16-bit offsets. Dispatch and padding share this gate.
PAIR70 = r"""
static bool q4r70_pair_extra(int64_t rows, int cc, int warp) {
    if(rows<=2048 || rows>4096 || cc!=GGML_CUDA_CC_OFFSET_AMD+0x1151 || warp!=32 ||
            !q4r_pair54_enabled() || mxfp4_tail_width()!=16) return false;
    static const bool allow=[] {
        const auto on=[](const char * name,bool absent=false) {
            const char * v=std::getenv(name);
            return v ? !std::strcmp(v,"1") : absent;
        };
        return on("Q4R_WIDE70") && on("Q4R_PACK69") && on("Q4R_HIP68") && on("Q4R_NANO_P2_67") &&
                on("Q4R_TEST70",true) && on("Q4R_TEST69",true) && on("Q4R_TEST68",true) &&
                on("Q4R_TEST67",true) && on("Q4R_TEST60",true) && on("Q4R_NANO_W1_60",true) &&
                on("Q4R_PROFILE",true) && !on("Q4R_COMPAT45") && !std::getenv("GGML_CUDA_MMQ_PREC");
    }();
    return allow;
}
"""


def dispatch(s):
    anchor='            const bool pair54_admitted = q4r_pair54_rows(x->ne[2]) &&'
    s=once(s,anchor,"""            const bool pair54_admitted = (q4r_pair54_rows(x->ne[2]) ||
                    q4r70_pair_extra(x->ne[2],cc,ggml_cuda_info().devices[cuda_ctx->device].warp_size)) &&""")
    anchor='static bool ggml_cuda_try_qkv_mmq('
    s=once(s,anchor,PAIR70+DISPATCH+anchor)
    anchor='    if(node->op==GGML_OP_MUL_MAT && node->ne[0]==3072 && node->ne[1]<=4 &&'
    return once(s,anchor,'''    if(node->op==GGML_OP_MUL_MAT && node->ne[0]==3072 && node->ne[1]>=128 &&
            q4r70_prefill(*cuda_ctx,cgraph,i)) return 4;
'''+anchor)


GDP = r"""
// gfx1151. The reference uses one wave per Q8_0 row. Four independent
// waves per CTA, with no change to the within-wave dot or reduction.
template<int n>
static __global__ void __launch_bounds__(128) q4r70_gdp(
        const block_q8_0 * Q,const block_q8_0 * K,const block_q8_0 * V,
        const block_q8_1 * x,float * dst) {
    constexpr int stride=16896, inner=3072, blocks=inner/QK8_0;
    constexpr int sy=GGML_PAD(inner,MATRIX_ROW_PADDING)/QK8_1;
    constexpr int vdr=get_vdr_mmvq(GGML_TYPE_Q8_0);
    constexpr int lanes=ggml_cuda_type_traits<GGML_TYPE_Q8_0>::qi/vdr;
    static_assert(32%lanes==0 && blocks%(32/lanes)==0 && QK8_0==QK8_1,"Q8 mapping");
    static_assert(calc_nwarps(GGML_TYPE_Q8_0,n,MMVQ_PARAMETERS_RDNA3_5)==1 &&
        calc_rows_per_block(GGML_TYPE_Q8_0,n,MMVQ_PARAMETERS_RDNA3_5)==1,"one wave per row");
    const int row=int(blockIdx.x)*4+int(threadIdx.y), lane=int(threadIdx.x);
    const int local=row-(row<3072 ? 0 : row<12288 ? 3072 : 12288);
    const auto * W=(row<3072 ? Q : row<12288 ? K : V)+local*blocks;
    const int kqs=vdr*(lane%lanes);
    float acc[n]={};
#pragma unroll 2
    for(int k=lane/lanes;k<blocks;k+=32/lanes) {
#pragma unroll
        for(int j=0;j<n;++j)
            acc[j]+=vec_dot_q8_0_q8_1(W,x+j*sy+k,k,kqs);
    }
#pragma unroll
    for(int j=0;j<n;++j) {
        const float result=mmvq_warp_reduce_sum<GGML_TYPE_Q8_0,32>(acc[j]);
        if(!lane) dst[row+j*stride]=result;
    }
}
"""

GDP_CALL = r"""    static const bool fused70=q4r69_selected("Q4R_GDP70") &&
            (!getenv("Q4R_TEST70") || q4r67_trial("Q4R_TEST70")) && !getenv("STRIX_MMVQ_SK");
    const bool run70=fused70 && !overlap && t>=2 && t<=4;
    if(run70) {
        const auto launch70=[&](auto tag){
            q4r70_gdp<decltype(tag)::value><<<stride/4,dim3(32,4),0,stream>>>(
                (const block_q8_0 *)matrices[0]->data,(const block_q8_0 *)matrices[1]->data,
                (const block_q8_0 *)matrices[2]->data,(const block_q8_1 *)q.get(),y);
            CUDA_CHECK(cudaGetLastError());
        };
        if(t==2) launch70(std::integral_constant<int,2>{});
        else if(t==3) launch70(std::integral_constant<int,3>{});
        else launch70(std::integral_constant<int,4>{});
        static std::atomic<unsigned> seen70[5]{};
        const auto count=1+seen70[t].fetch_add(1,std::memory_order_relaxed);
        if(!(count&(count-1)))
            fprintf(stderr,"Q4R_GDP70 rows=%d enqueue=1 check=%d capture=%d calls=%u grids=1\n",
                    t,int(check),int(capture!=hipStreamCaptureStatusNone),count);
    } else if(overlap){
"""


def decode(s):
    anchor='bool q4r_gdp67_project('
    s=once(s,anchor,GDP+anchor)
    s=once(s,'    if(overlap){\n        // Only independent',GDP_CALL+'        // Only independent')
    return once(s,'        if(memcmp(a.data(),b.data(),size*sizeof(float))){\n            bad.store(true);',
                r'''        const bool different=memcmp(a.data(),b.data(),size*sizeof(float))!=0;
        if(run70) {
            static std::atomic<bool> checked70[5]{};
            if(different || !checked70[t].exchange(true))
                fprintf(stderr,"Q4R_CHECK70 path=gdp rows=%d equal=%d reference=1\n",t,int(!different));
        }
        if(different){
            bad.store(true);''')


def prefill(s):
    # All three participants in the private packed-queue protocol change
    # together. No on-disk format, weight or persistent state is affected.
    for name in ('desc','d'):
        s=once(s,'('+name+'>>9)&32767u','('+name+'>>9)&65535u')
        s=once(s,name+'>>24)+1',name+'>>25)+1')
    s=once(s,'n-64*j-1 : 63)<<24','n-64*j-1 : 63)<<25')
    # Only widen the exact same 7-node graph admitted by the dispatcher.
    # Choose the pitch before the first compact config and its allocation.
    anchor='static void ggml_cuda_mul_mat_q_impl('
    s=once(s,anchor,PAIR70+anchor)
    anchor='    int J_best        = 0;'
    s=once(s,anchor,"""    const bool wide_pitch70=down && ids && src0->type==GGML_TYPE_MXFP4 &&
            !fallback && prec_src1==GGML_PREC_Q8 &&
            q4r70_pair_extra(ne12,cc,ggml_cuda_info().devices[id].warp_size);
"""+anchor)
    anchor='            const int j = fork_compact_j(ne12*ids->ne[0], ne02);'
    suffix='\n            const ggml_cuda_mmq_config config = ggml_cuda_mmq_get_config(src0->type, j, fallback, cc, prec_src1);\n            GGML_ASSERT('
    s=once(s,anchor+suffix,anchor.replace('= fork_compact_j','= wide_pitch70 ? 64 : fork_compact_j')+suffix)
    s=once(s,'down && ids && q4r_pair54_rows(ne12) &&','down && ids && (q4r_pair54_rows(ne12) || wide_pitch70) &&')
    s=once(s,'const bool pair54 = q4r_pair54_rows(ne12);','const bool pair54 = q4r_pair54_rows(ne12) || wide_pitch70;')
    s=once(s,'        const bool split67=p267 && ne12>=17 && ne12<=2048 &&',
           '''        static const bool p269=q4r69_selected("Q4R_PACK69");
        const bool wide70=wide_pitch70 && p269 && q4r68_enabled() && J_best==64 && routes==ne12*10;
        const bool split67=p267 && ne12>=17 && (ne12<=2048 || wide70) &&''')
    s=once(s,'        static const bool p269=q4r69_selected("Q4R_PACK69");\n        const bool pack69=', '        const bool pack69=')
    s=once(s,'                static std::atomic<bool> seen69[4]{};',
           r'''                static std::atomic<bool> wide_seen70{false};
                if(wide70 && !wide_seen70.exchange(true,std::memory_order_relaxed))
                    fprintf(stderr,"Q4R_PACK70 enqueue=1 rows=%d grid=%d first_bits=16 words=%d check=%d\n",
                            int(ne12),grid54,words68,int(check67));
                static std::atomic<bool> seen69[4]{};''')
    return s


# Reuse Test63's graph timestamps. A marker is metadata for a dispatch
# interval, not a new kernel or synchronization point.
TRACE = r"""
void q4r70_interval(int path) {
    auto * c=g_strix_tl_cur;
    if(!c || !q4r_timeline62()) return;
    auto & routes=c->routes70;
    const auto index=c->keys.size();
    if(!routes.empty() && routes.back().first==index) {
        if(routes.back().second!=path) routes.back().second=0;
    } else routes.emplace_back(index,path);
}
"""
SAMPLE = r"""            static const char * names70[]={"mixed","mmb","mmq","pack","gdp","w1","w2","stripes","vision","serial","parallel"};
            unsigned count70[11]={};
            double raw70[11]={};
            for(const auto & mark:c.routes70) {
                const auto j=mark.first;
                if(j>=c.keys.size() || ts[j+2]<ts[j+1]) continue;
                ++count70[mark.second];
                raw70[mark.second]+=double(ts[j+2]-ts[j+1])*us;
            }
            for(int path=0;path<11;++path) if(count70[path])
                fprintf(stderr,"Q4R_SAMPLE70 graph=%d sample=%u first_rows=%lld mode=%s path=%s count=%u raw_us=%.2f\n",
                        computes,sample,(long long)c.rows,mode70,names70[path],count70[path],raw70[path]);
"""


def telemetry(unit,s):
    if unit=='mmb.cu':
        return s
    if unit=='ggml-cuda.cu':
        s=once(s,'struct strix_tl_capture {','struct strix_tl_capture {\n    std::vector<std::pair<size_t,int>> routes70;')
        s=once(s,'static int g_strix_ab = 0;',TRACE+'static int g_strix_ab = 0;')
        s=once(s,'    c.expert63=0;','    c.routes70.clear();\n    c.expert63=0;')
        s=once(s,'    return report(9,"fused",true);','    q4r70_interval(1);\n    return report(9,"fused",true);')
        s=once(s,'    if (q4r_bf65(dst)) {','    if (q4r_bf65(dst)) {\n        q4r70_interval(8);')
        s=once(s,'static void strix_tl_after(ggml_backend_cuda_context * ctx, const void * graph_key) {',
            'static void strix_tl_after(ggml_backend_cuda_context * ctx, const void * graph_key,const char * mode70) {')
        s=once(s,'    strix_tl_after(cuda_ctx, graph_key);',
            '    strix_tl_after(cuda_ctx, graph_key,!use_cuda_graph ? "direct" : cuda_graph_update_required ? "capture" : "replay");')
        anchor='            for (const auto & p : products63) {'
        s=once(s,anchor,SAMPLE+anchor)
    if unit=='mmq.cu':
        a='                    q4r68_report(false,int(ne11),q4r68_event::swizzle,check67);'
        s=once(s,a,'                    q4r70_interval(2);\n'+a)
        a='                static std::atomic<bool> wide_seen70{false};'
        s=once(s,a,'                q4r70_interval(3);\n'+a)
    if unit=='mmvq.cu':
        a='        static std::atomic<bool> seen67[2][5]{};'
        s=once(s,a,'        q4r70_interval(!down67 ? 5 : stripes69 ? 7 : 6);\n'+a)
        a='    if(check){\n        // Independently quantize the three reference inputs.'
        s=once(s,a,'    q4r70_interval(run70 ? 4 : overlap ? 10 : 9);\n'+a)
    return 'extern void q4r70_interval(int);\n'+s


def install(src):
    pending={}
    for unit,op in [('ggml-cuda.cu',dispatch), ('mmb.cu',lambda s:'#include <atomic>\n'+s+MMB),
                    ('mmvq.cu',decode),('mmq.cu',prefill)]:
        path='ggml/src/ggml-cuda/'+unit
        b=(src/path).read_bytes()
        if unit=='mmb.cu':
            b=b.replace(b'\r\n',b'\n')
        if hashlib.sha256(b).hexdigest()!=BEFORE[unit]:
            raise ValueError('Test70 input drift '+path)
        out=telemetry(unit,op(b.decode().replace('\r\n','\n'))).encode()
        h=hashlib.sha256(out).hexdigest()
        if h!=AFTER[unit]:
            raise ValueError('Test70 generated source drift '+path)
        pending[path]=out
    for path,b in pending.items():
        (src/path).write_bytes(b)
    return {path:dict(sha256=hashlib.sha256(b).hexdigest(),bytes=len(b)) for path,b in pending.items()}
