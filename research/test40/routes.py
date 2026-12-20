"""Install the guarded Nano W1/activation/W2 call-local route reuse experiment.

Apply to the Test40 tree after muse, experts and grouped have been installed.
"""
from pathlib import Path

CUDA = Path('ggml/src/ggml-cuda')

def once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise ValueError(f'{label}: expected one anchor, found {n}')
    return text.replace(old, new, 1)

MATCHER = r'''
// A single execution owns all route buffers until W2 has been enqueued.
// This experiment is intentionally confined to the exact Nano graph chain.
static int ggml_cuda_try_fuse(ggml_backend_cuda_context *, ggml_cgraph *, int);
static int q4r_routes40(ggml_backend_cuda_context * ctx, ggml_cgraph * g, int i) {
#if !defined(GGML_USE_HIP)
    GGML_UNUSED(ctx); GGML_UNUSED(g); GGML_UNUSED(i);
    return 0;
#else
    static const bool enabled = [] { const char * e=getenv("Q4R_N5_ROUTE_REUSE");
        return e && e[0]=='1' && e[1]=='\0'; }();
    if (!enabled || i+6>=g->n_nodes || ctx->curr_stream_no ||
            !ctx->stream_context().concurrent_events.empty()) return 0;
    ggml_tensor * a=g->nodes[i], * b=g->nodes[i+6];
    static const bool trace=[] { const char * e=getenv("Q4R_N5_ROUTE_TRACE");
        return e && e[0]=='1' && e[1]=='\0'; }();
    if (trace && a && b && g->nodes[i+1] && g->nodes[i+2] && g->nodes[i+3] &&
            g->nodes[i+4] && g->nodes[i+5] && a->op==GGML_OP_MUL_MAT_ID && a->src[0] &&
            a->src[0]->type==GGML_TYPE_MXFP4 && a->src[0]->ne[0]==768 && a->src[0]->ne[1]==4096) {
        fprintf(stderr,"Q4R_N5_ROUTE_CANDIDATE index=%d tokens=%lld ops=%d,%d,%d,%d,%d,%d same_ids=%d\n",
            i,(long long)a->ne[2],(int)g->nodes[i+1]->op,(int)g->nodes[i+2]->op,
            (int)g->nodes[i+3]->op,(int)g->nodes[i+4]->op,(int)g->nodes[i+5]->op,
            (int)b->op,(int)(a->src[2] && a->src[2]==b->src[2]));
    }
    if (!a || !b || a->op!=GGML_OP_MUL_MAT_ID || b->op!=GGML_OP_MUL_MAT_ID ||
            !a->src[0] || !a->src[1] || !a->src[2] || !b->src[0] || !b->src[1] ||
            a->src[2]!=b->src[2]) return 0;
    const ggml_tensor * aw=a->src[0], * bw=b->src[0], * x=a->src[1], * ids=a->src[2];
    const int64_t n=a->ne[2];
    if (ctx->device!=ggml_cuda_get_device() || !GGML_CUDA_CC_IS_RDNA3_5(ggml_cuda_info().devices[ctx->device].cc) ||
            (n!=512 && n!=1024 && n!=2048) ||
            aw->type!=GGML_TYPE_MXFP4 || bw->type!=GGML_TYPE_MXFP4 ||
            aw->ne[0]!=768 || aw->ne[1]!=4096 || aw->ne[2]!=512 || aw->ne[3]!=1 ||
            bw->ne[0]!=4096 || bw->ne[1]!=768 || bw->ne[2]!=512 || bw->ne[3]!=1 ||
            ids->type!=GGML_TYPE_I32 || ids->ne[0]!=10 || ids->ne[1]!=n ||
            ids->ne[2]!=1 || ids->ne[3]!=1 || !ggml_is_contiguous(ids) ||
            x->type!=GGML_TYPE_F32 || x->ne[0]!=768 || x->ne[1]!=1 ||
            x->ne[2]!=n || x->ne[3]!=1 || !ggml_is_contiguous(x) ||
            !ggml_is_contiguous(aw) || !ggml_is_contiguous(bw) || aw->view_src || bw->view_src ||
            ggml_get_op_params_i32(a,0)==GGML_PREC_F32 || ggml_get_op_params_i32(b,0)==GGML_PREC_F32 ||
            !ggml_cuda_should_use_mmq(aw->type,ggml_cuda_info().devices[ctx->device].cc,n,512) ||
            !ggml_cuda_should_use_mmq(bw->type,ggml_cuda_info().devices[ctx->device].cc,n,512) ||
            getenv("STRIX_MOE_VEC_CHUNK") || getenv("STRIX_MOE_VEC_CHUNK_MAX_T") ||
            getenv("STRIX_SKIP_OPS") || getenv("STRIX_SKIP_NODES") || getenv("STRIX_REPEAT") || getenv("STRIX_REPEAT_FILE")) return 0;
    const ggml_op ops[] = {GGML_OP_MUL_MAT_ID, GGML_OP_SCALE, GGML_OP_UNARY,
        GGML_OP_SCALE, GGML_OP_UNARY, GGML_OP_SQR, GGML_OP_MUL_MAT_ID};
    const int output=i+6;
    if (!ggml_can_fuse_subgraph(g,i,7,ops,&output,1)) return 0;
    for (int k=0;k<7;++k) {
        ggml_tensor * t=g->nodes[i+k];
        if (!t || !t->data || !t->buffer || !(t->flags & GGML_TENSOR_FLAG_COMPUTE) ||
                (k<6 && (t->flags & GGML_TENSOR_FLAG_OUTPUT)) || t->type!=GGML_TYPE_F32 || !ggml_is_contiguous(t) ||
                t->ne[0]!=(k==6 ? 768 : 4096) || t->ne[1]!=10 || t->ne[2]!=n || t->ne[3]!=1 ||
                (k>0 && t->src[k==6 ? 1 : 0]!=g->nodes[i+k-1])) return 0;
        if (t->view_src) return 0;
        if (k>0 && k<6) {
            for (int s=1;s<GGML_MAX_SRC;++s) if (t->src[s]) return 0;
        }
    }
    // Route and graph buffers must all be local to the same HIP device.
    const auto local=[&](const ggml_tensor * t) {
        return t && t->buffer && t->data && ggml_backend_buffer_is_cuda(t->buffer) &&
            ((ggml_backend_cuda_buffer_context *) t->buffer->context)->device==ctx->device;
    };
    if (!local(aw) || !local(bw) || !local(x) || !local(ids) ||
            ggml_backend_buffer_get_usage(aw->buffer)==GGML_BACKEND_BUFFER_USAGE_COMPUTE ||
            ggml_backend_buffer_get_usage(bw->buffer)==GGML_BACKEND_BUFFER_USAGE_COMPUTE) return 0;
    for (int k=0;k<7;++k) if (!local(g->nodes[i+k])) return 0;
    // IDs must remain unchanged across the whole chain; graph buffer aliases
    // must not let an intermediate overwrite them before W2 would sort them.
    const auto overlaps=[](const ggml_tensor * u,const ggml_tensor * v) {
        const uintptr_t x=(uintptr_t)u->data, y=(uintptr_t)v->data;
        const size_t nx=ggml_nbytes(u), ny=ggml_nbytes(v);
        return !nx || !ny || nx>UINTPTR_MAX-x || ny>UINTPTR_MAX-y || (x<y+ny && y<x+nx);
    };
    for (int k=0;k<7;++k) if (overlaps(ids,g->nodes[i+k])) return 0;
    for (int s=3;s<GGML_MAX_SRC;++s) if (a->src[s] || b->src[s]) return 0;
    if (ggml_cuda_mmb_supported_mmid(aw,x,ids,a) || ggml_cuda_mmb_supported_mmid(bw,b->src[1],ids,b)) return 0;
    // Reject external view readers even if their source-list accounting differs.
    for (int j=0;j<g->n_nodes;++j) if (j<i || j>i+6) {
        const ggml_tensor * t=g->nodes[j];
        for (int k=0;k<6;++k) {
            for (const ggml_tensor * v=t->view_src;v;v=v->view_src) if (v==g->nodes[i+k]) return 0;
            for (int s=0;s<GGML_MAX_SRC;++s)
                for (const ggml_tensor * v=t->src[s];v;v=v->view_src) if (v==g->nodes[i+k]) return 0;
        }
    }
    if (ggml_get_unary_op(g->nodes[i+2])!=GGML_UNARY_OP_TANH ||
            ggml_get_unary_op(g->nodes[i+4])!=GGML_UNARY_OP_RELU ||
            !aw->data || !aw->buffer || !bw->data || !bw->buffer || !x->data || !x->buffer || !ids->data || !ids->buffer)
        return 0;
    // W2's packed src1 row index is token*10+slot, exactly ids_dst for W1.
    // W1's scatter quantizer instead consumes the inverse map; keep both.
    const size_t rows=size_t(n)*10;
    ggml_cuda_pool_alloc<int32_t> inverse(ctx->pool(),rows);
    ggml_cuda_pool_alloc<int32_t> ordered(ctx->pool(),rows+127);
    ggml_cuda_pool_alloc<int32_t> bounds(ctx->pool(),513);
    q4r_routes40_buffers route{inverse.get(),ordered.get(),bounds.get(),true};
    ggml_cuda_mul_mat_q_routes40(*ctx,aw,x,ids,a,&route);
    // Retain the normal engine activation dispatch, including its existing
    // SCALE/TANH/SCALE and RELU/SQR fusion choices.
    for (int k=i+1;k<i+6;) {
        const int skip=ggml_cuda_try_fuse(ctx,g,k);
        if (skip<0 || k+skip>=i+6) GGML_ABORT("Q4R route activation fusion crossed W2");
        if (!skip && !ggml_cuda_compute_forward(*ctx,g->nodes[k])) GGML_ABORT("Q4R route activation failed");
        k+=1+skip;
    }
    route.build=false;
    ggml_cuda_mul_mat_q_routes40(*ctx,bw,b->src[1],ids,b,&route);
    if (trace) {
        CUDA_CHECK(cudaGetLastError());
        fprintf(stderr,"Q4R_N5_ROUTE_REUSE launch=1 tokens=%lld experts=512 picks=10\n",(long long)n);
    }
    return 6;
#endif
}

'''

def apply(src: Path) -> list[str]:
    src = Path(src)
    hp, cp, gp = (src / CUDA / f for f in ('mmq.cuh','mmq.cu','ggml-cuda.cu'))
    h, c, g = (p.read_text(encoding='utf-8') for p in (hp,cp,gp))
    if 'n5b_grouped' not in h or 'muse40::' not in c:
        raise ValueError('routes requires the integrated muse, experts and grouped stages')
    anchor = 'void ggml_cuda_mul_mat_q(\n        ggml_backend_cuda_context & ctx, const ggml_tensor * src0, const ggml_tensor * src1, const ggml_tensor * ids, ggml_tensor * dst);\n'
    h = once(h,anchor,'''struct q4r_routes40_buffers { int32_t * inverse; int32_t * ordered; int32_t * bounds; bool build; };
void ggml_cuda_mul_mat_q_routes40(ggml_backend_cuda_context &, const ggml_tensor *, const ggml_tensor *, const ggml_tensor *, ggml_tensor *, q4r_routes40_buffers *);
'''+anchor,'header')
    old='''        ggml_backend_cuda_context & ctx, const ggml_tensor * src0, const ggml_tensor * src1, const ggml_tensor * ids, ggml_tensor * dst, const ggml_tensor * src0_b, ggml_tensor * dst_b, const ggml_tensor * gate40, const ggml_tensor * up40) {
'''
    new='''        ggml_backend_cuda_context & ctx, const ggml_tensor * src0, const ggml_tensor * src1, const ggml_tensor * ids, ggml_tensor * dst, const ggml_tensor * src0_b, ggml_tensor * dst_b, const ggml_tensor * gate40, const ggml_tensor * up40, q4r_routes40_buffers * route) {
'''
    c=once(c,old,new,'impl signature')
    old='''    ggml_cuda_pool_alloc<int32_t> ids_src1(ctx.pool(), ne_get_rows);
    ggml_cuda_pool_alloc<int32_t> ids_dst(ctx.pool(), ne_get_rows + J_best-1); // Needs to be padded for unconditional memory access.
    ggml_cuda_pool_alloc<int32_t> expert_bounds(ctx.pool(), ne02 + 1);
'''
    new='''    ggml_cuda_pool_alloc<int32_t> local_src(ctx.pool()), local_dst(ctx.pool()), local_bounds(ctx.pool());
    if (!route) { local_src.alloc(ne_get_rows); local_dst.alloc(ne_get_rows + J_best-1); local_bounds.alloc(ne02+1); }
    int32_t * ids_src1 = route ? (route->build ? route->inverse : route->ordered) : local_src.get();
    int32_t * ids_dst = route ? route->ordered : local_dst.get();
    int32_t * expert_bounds = route ? route->bounds : local_bounds.get();
'''
    c=once(c,old,new,'route allocation')
    c=once(c,'''    {
        GGML_ASSERT(ids->nb[0] == ggml_element_size(ids));
''','''    if (!route || route->build) {
        GGML_ASSERT(ids->nb[0] == ggml_element_size(ids));
''','route build')
    # The replaced names occur only in this function's routed tail.
    start=c.index('    int32_t * ids_src1 = route ?')
    end=c.index('\n\nvoid ggml_cuda_mul_mat_q(',start)
    tail=c[start:end].replace('ids_src1.get()', 'ids_src1').replace('ids_dst.get()', 'ids_dst').replace('expert_bounds.get()', 'expert_bounds')
    c=c[:start]+tail+c[end:]
    c=once(c,'ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr, nullptr, nullptr);','ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr, nullptr, nullptr, nullptr);','normal wrapper')
    c=once(c,'ggml_cuda_mul_mat_q_impl(ctx, a, x, nullptr, y, b, z, nullptr, nullptr);','ggml_cuda_mul_mat_q_impl(ctx, a, x, nullptr, y, b, z, nullptr, nullptr, nullptr);','pair wrapper')
    anchor='void ggml_cuda_mul_mat_q_pair(ggml_backend_cuda_context & ctx, const ggml_tensor * a, const ggml_tensor * b, const ggml_tensor * x, ggml_tensor * y, ggml_tensor * z) {'
    c=once(c,'ggml_cuda_mul_mat_q_impl(ctx, w, x, nullptr, y, nullptr, nullptr, gate, up);', 'ggml_cuda_mul_mat_q_impl(ctx, w, x, nullptr, y, nullptr, nullptr, gate, up, nullptr);', 'down wrapper')
    c=once(c,anchor,'''void ggml_cuda_mul_mat_q_routes40(ggml_backend_cuda_context & ctx, const ggml_tensor * a, const ggml_tensor * x, const ggml_tensor * ids, ggml_tensor * y, q4r_routes40_buffers * r) {
    ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr, nullptr, nullptr, r);
}
'''+anchor,'route wrapper')
    anchor='static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {\n'
    g=once(g,anchor,MATCHER+anchor,'graph matcher')
    entry = """static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {

    if (ggml_cuda_fusion_disabled()) {
        return 0;
    }

    ggml_tensor * node = cgraph->nodes[i];
"""
    patched = entry.replace('    ggml_tensor * node = cgraph->nodes[i];',
        '    const int q4r_route_skip = q4r_routes40(cuda_ctx,cgraph,i);\n    if (q4r_route_skip) return q4r_route_skip;\n    ggml_tensor * node = cgraph->nodes[i];')
    g=once(g,entry,patched,'graph dispatch')
    for p,s in ((hp,h),(cp,c),(gp,g)):
        p.write_bytes(s.encode('utf-8'))
    return [(CUDA/f).as_posix() for f in ('mmq.cuh','mmq.cu','ggml-cuda.cu')]
