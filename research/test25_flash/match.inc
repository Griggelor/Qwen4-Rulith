// Specialize only the fresh QSA F16 output. Keep the existing mean4 matcher
// and prove closure again over the complete chain, including the cast.
struct q4r_pool25_match {
    const ggml_tensor * raw;
    const ggml_tensor * ids;
    const ggml_tensor * weight;
    const ggml_tensor * pos;
    ggml_tensor * dst;
    int layer, family, queries;
};

static bool q4r_pool25_match_graph(const ggml_cgraph * g, int i,
        const ggml_cuda_get_rows_mean4_match & p, q4r_pool25_match & m) {
    if (i<0 || i+21>g->n_nodes || p.node_count!=14) return false;
    auto ** z=g->nodes+i;
    const char * tag=z[0]->name;
    if (strncmp(tag,"q4r_pool25_",11)!=0 || strlen(tag)!=16 || tag[13]!='_' ||
            tag[14]<'1' || tag[14]>'3' || tag[15]<'1' || tag[15]>'4' ||
            tag[11]<'0' || tag[11]>'4' || tag[12]<'0' || tag[12]>'9') return false;
    const int layer=(tag[11]-'0')*10+tag[12]-'0';
    const int family=tag[14]-'0', queries=tag[15]-'0';
    if (family==1) {
        if (layer>40 || strcmp(z[20]->name,"q4r_fresh_f16")) return false;
    } else if (layer>47 || strcmp(z[20]->name,"q4r_flash_f16")) return false;
    const int64_t n=p.dst->ne[1];
    if (n<8192 || n>65536 || p.src->type!=GGML_TYPE_F16 ||
            p.src->ne[1]>262144 || p.src->ne[2]!=1 || !ggml_is_contiguous(p.src) ||
            !ggml_is_contiguous(p.ids) || p.src->nb[1]!=256) return false;
    static const ggml_op ops[]={
        GGML_OP_GET_ROWS,GGML_OP_RESHAPE,GGML_OP_VIEW,GGML_OP_CONT,
        GGML_OP_VIEW,GGML_OP_CONT,GGML_OP_ADD,GGML_OP_VIEW,GGML_OP_CONT,GGML_OP_ADD,
        GGML_OP_VIEW,GGML_OP_CONT,GGML_OP_ADD,GGML_OP_SCALE,
        GGML_OP_RESHAPE,GGML_OP_RMS_NORM,GGML_OP_MUL,GGML_OP_RESHAPE,
        GGML_OP_ROPE,GGML_OP_RESHAPE,GGML_OP_CPY
    };
    const int output=i+20;
    if (!ggml_can_fuse_subgraph(g,i,21,ops,&output,1)) return false;
    for (int j=14;j<=20;++j) {
        const auto * a=z[j];
        const bool rotated=j==17 || j==18;
        if (a->src[0]!=z[j-1] || !ggml_is_contiguous(a) ||
            a->type!=(j==20?GGML_TYPE_F16:GGML_TYPE_F32) ||
            a->ne[0]!=128 || a->ne[1]!=(rotated?1:n) ||
            a->ne[2]!=(rotated?n:1) || a->ne[3]!=1) return false;
    }
    const auto * w=z[16]->src[1];
    const auto * pos=z[18]->src[1];
    if (!w || !pos || w->type!=GGML_TYPE_F32 || w->ne[0]!=128 || ggml_nelements(w)!=128 ||
        !ggml_is_contiguous(w) || pos->type!=GGML_TYPE_I32 || !ggml_is_contiguous(pos) ||
        ggml_nelements(pos)!=4*n || z[18]->src[2] || z[20]->src[1]!=z[20] || z[20]->view_src ||
        z[14]->view_offs || z[17]->view_offs || z[19]->view_offs) return false;
    const auto * rp=z[18]->op_params;
    const float eps=ggml_get_op_params_f32(z[15],0);
    if (!(eps>0 && eps<1) || rp[1]!=64 || rp[2]!=GGML_ROPE_TYPE_IMROPE || rp[15]!=0 ||
        rp[11]!=11 || rp[12]!=11 || rp[13]!=10 || rp[14]!=0 ||
        ggml_get_op_params_f32(z[18],5)!=10000000.f ||
        ggml_get_op_params_f32(z[18],6)!=1.f || ggml_get_op_params_f32(z[18],7)!=0.f ||
        ggml_get_op_params_f32(z[18],8)!=1.f) return false;
    m={p.src,p.ids,w,pos,z[20],layer,family,queries};
    return true;
}
