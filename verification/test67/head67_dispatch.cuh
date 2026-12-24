#if defined(GGML_USE_HIP)
extern bool q4r_head67_run(ggml_backend_cuda_context &,const ggml_tensor *,
        const ggml_tensor *,ggml_tensor *,void **,int,int);

static bool q4r_head67_draft(const ggml_tensor *w,const ggml_tensor *x,const ggml_tensor *out) {
    if (!w || !x || !out || !w->data || !x->data || !out->data ||
            w->type!=GGML_TYPE_Q8_0 || w->ne[0]!=3072 || w->ne[1]!=262144 ||
            w->ne[2]!=1 || w->ne[3]!=1 || w->op!=GGML_OP_NONE || strcmp(w->name,"output.weight") ||
            x->type!=GGML_TYPE_F32 || x->ne[0]!=3072 || x->ne[1]!=1 || x->ne[2]!=1 || x->ne[3]!=1 ||
            out->type!=GGML_TYPE_F32 || out->ne[0]!=262144 || out->ne[1]!=1 || out->ne[2]!=1 || out->ne[3]!=1 ||
            out->op!=GGML_OP_MUL_MAT || out->src[0]!=w || out->src[1]!=x || strcmp(out->name,"result_output") ||
            !ggml_is_contiguous(w) || !ggml_is_contiguous(x) || !ggml_is_contiguous(out)) return false;
    // The trunk may have the same head dimensions. Require positive NextN
    // identity on the actual graph edges, never infer from a tensor size.
    const ggml_tensor *norm=x->op==GGML_OP_GET_ROWS?x->src[0]:x;
    if (!norm || norm->op!=GGML_OP_MUL || !norm->src[0] ||
            norm->src[0]->op!=GGML_OP_RMS_NORM || !norm->src[1] ||
            norm->src[1]->op!=GGML_OP_NONE || norm->ne[1]!=1 ||
            strcmp(norm->src[1]->name,"blk.40.nextn.shared_head_norm.weight")) return false;
    return true;
}

static bool q4r_head67_try(ggml_backend_cuda_context &ctx,const ggml_tensor *w,
        const ggml_tensor *x,ggml_tensor *out) {
    static const int mode=[] {
        const auto on=[](const char *name) { const char *s=getenv(name); return !s || !strcmp(s,"1"); };
        if (!on("Q4R_TEST67") || !on("Q4R_PROFILE")) return 0;
        const char *s=getenv("Q4R_HEAD67");
        if (!s || !*s || !strcmp(s,"0")) return 0;
        if (!strcmp(s,"exact")) return 1;
        const char *g=getenv("GGML_CUDA_DISABLE_GRAPHS");
        if (!g || strcmp(g,"1")) return 0;
        return !strcmp(s,"check")?2:!strcmp(s,"shadow")?3:!strcmp(s,"shortlist")?4:0;
    }();
    if (!mode || !q4r_head67_draft(w,x,out)) return false;
    const auto & dev=ggml_cuda_info().devices[ctx.device];
    if (dev.cc!=GGML_CUDA_CC_OFFSET_AMD+0x1151 || dev.warp_size!=32 ||
            ggml_cuda_get_device()!=ctx.device) return false;
    for (const ggml_tensor *t : {w,x,(const ggml_tensor *)out}) {
        if (!t->buffer || !ggml_backend_buffer_is_cuda(t->buffer) ||
                ((ggml_backend_cuda_buffer_context *)t->buffer->context)->device!=ctx.device)
            return false;
    }
    if (ggml_backend_buffer_get_usage(w->buffer)!=GGML_BACKEND_BUFFER_USAGE_WEIGHTS) return false;
    if (mode!=1) {
        hipStreamCaptureStatus capture=hipStreamCaptureStatusNone;
        CUDA_CHECK(hipStreamIsCapturing(ctx.stream(),&capture));
        if (capture!=hipStreamCaptureStatusNone) return false;
    }
    if (mode<3) return q4r_head67_run(ctx,w,x,out,nullptr,mode,2);
    const char *b=getenv("Q4R_HEAD67_BITS");
    const int bits=!b || !strcmp(b,"2") ? 2 : !strcmp(b,"1") ? 1 : 0;
    if (!bits) return false;
    auto *owner=(ggml_backend_cuda_buffer_context *)w->buffer->context;
    // Immutable weight lifetime, same as the Glim cache. Synchronize before
    // publishing a new packing. Other streams can safely reuse it afterwards.
    std::lock_guard<std::mutex> lock(owner->glim_mutex);
    if (owner->head67_disabled || (owner->head67_src &&
            (owner->head67_src!=w->data || owner->head67_bits!=bits))) return false;
    owner->head67_src=w->data;
    owner->head67_bits=bits;
    if (q4r_head67_run(ctx,w,x,out,&owner->head67_data,mode,bits)) return true;
    owner->head67_disabled=true;
    fprintf(stderr,"Q4R_HEAD67 fallback=1 reason=reserve_or_scale\n");
    return false;
}
#endif
