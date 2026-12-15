// CPY(F32) SCALE PAD -> STEP LOG CPY(F16) RESHAPE CONT
//                    -> SCALE RELU CPY(I32). Both terminal writes are retained.
static bool q4r_mask26_match(const ggml_cgraph * g, int i) {
    if (i<0 || i+11>g->n_nodes) return false;
    auto ** z=g->nodes+i;
    if (strcmp(z[0]->name,"q4r_mask26_cast") || strcmp(z[7]->name,"q4r_mask26_mask") ||
        strcmp(z[10]->name,"q4r_mask26_rows")) return false;
    static const ggml_op ops[]={GGML_OP_CPY,GGML_OP_SCALE,GGML_OP_PAD,GGML_OP_UNARY,GGML_OP_LOG,
        GGML_OP_CPY,GGML_OP_RESHAPE,GGML_OP_CONT,GGML_OP_SCALE,GGML_OP_UNARY,GGML_OP_CPY};
    // A cast references itself via src[1]. GGML counts that edge, while
    // can_fuse_subgraph only scans later nodes. Validate these two internal
    // casts separately: exactly the self-edge and the one consumer below.
    const int boundaries[]={i,i+5,i+7,i+10};
    if (!ggml_can_fuse_subgraph(g,i,11,ops,boundaries,4)) return false;
    for (int j : {0,5}) {
        if (z[j]->src[1]!=z[j] || (z[j]->flags&GGML_TENSOR_FLAG_OUTPUT) ||
            ggml_node_get_use_count(g,i+j)!=2) return false;
    }
    if (z[10]->src[1]!=z[10] || z[6]->view_src!=z[5]) return false;
    for (int j=0;j<9;++j) if (z[2]->op_params[j]!=(j==1?253:0)) return false;
    auto * ids=z[0]->src[0];
    if (!ids || ids->type!=GGML_TYPE_I32 || ids->ne[0]!=2051 || ids->ne[1]<1 || ids->ne[1]>4 ||
        ids->ne[2]!=1 || ids->ne[3]!=1 || !ggml_is_contiguous(ids)) return false;
    const auto nq=ids->ne[1];
    for (int j=0;j<=10;++j) {
        auto * t=z[j];
        const bool flat=j==6||j==7;
        if ((j && t->src[0]!=z[j==8?2:j-1]) || !ggml_is_contiguous(t) ||
            t->type!=(j==10?GGML_TYPE_I32:j>=5&&j<=7?GGML_TYPE_F16:GGML_TYPE_F32) ||
            t->ne[0]!=(j<2?2051:2304) || t->ne[1]!=(flat?1:nq) || t->ne[2]!=1 ||
            t->ne[3]!=(flat?nq:1) || (j!=6 && t->view_src) || t->view_offs) return false;
    }
    return ggml_get_op_params_f32(z[1],0)==1.f && ggml_get_op_params_f32(z[1],1)==1.f &&
           ggml_get_op_params_f32(z[8],0)==1.f && ggml_get_op_params_f32(z[8],1)==-1.f &&
           ggml_get_unary_op(z[3])==GGML_UNARY_OP_STEP && ggml_get_unary_op(z[9])==GGML_UNARY_OP_RELU;
}
