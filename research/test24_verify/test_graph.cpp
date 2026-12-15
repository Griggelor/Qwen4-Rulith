#include "ggml-impl.h"
#include <cstdio>
#include <cstdlib>
#include "pool24_prefix.inc"
#include "match.inc"

int main() {
    ggml_context * c=ggml_init({4u<<20,nullptr,true});
    auto * g=ggml_new_graph(c);
    constexpr int n=31680;
    auto * raw=ggml_new_tensor_2d(c,GGML_TYPE_F16,128,n*4);
    auto * ids=ggml_new_tensor_1d(c,GGML_TYPE_I32,n*4);
    auto * pos=ggml_new_tensor_1d(c,GGML_TYPE_I32,n*4);
    auto * weight=ggml_new_tensor_1d(c,GGML_TYPE_F32,128);
    auto * rows=ggml_get_rows(c,raw,ids);
    ggml_set_name(rows,"q4r_pool24_39");
    auto * members=ggml_reshape_4d(c,rows,128,4,n,1);
    ggml_tensor * x=nullptr;
    for (int j=0;j<4;++j) {
        auto * v=ggml_cont(c,ggml_view_3d(c,members,128,n,1,members->nb[2],members->nb[3],j*members->nb[1]));
        x=x?ggml_add(c,x,v):v;
    }
    x=ggml_reshape_3d(c,ggml_scale(c,x,0.25f),128,n,1);
    auto * norm=ggml_rms_norm(c,x,1e-6f);
    x=ggml_reshape_3d(c,ggml_mul(c,norm,weight),128,1,n);
    int sections[4]={11,11,10,0};
    auto * rot=ggml_rope_multi(c,x,pos,nullptr,64,sections,GGML_ROPE_TYPE_IMROPE,262144,1e7f,1,0,1,32,1);
    auto * out=ggml_cast(c,ggml_reshape_3d(c,rot,128,n,1),GGML_TYPE_F16);
    ggml_set_name(out,"q4r_fresh_f16");
    ggml_build_forward_expand(g,out);
    int i=0;
    while (i<g->n_nodes && g->nodes[i]!=rows) ++i;
    ggml_cuda_get_rows_mean4_match p;
    if (!ggml_cuda_match_get_rows_mean4(g,i,p)) return 1;
    q4r_pool24_match m{};
    auto ok=[&] { return q4r_pool24_match_graph(g,i,p,m); };
    if (!ok() || m.layer!=39 || m.raw!=raw || m.dst!=out || m.ids!=ids || m.pos!=pos || m.weight!=weight) {
        for (int j=i;j<g->n_nodes;j++) fprintf(stderr,"%d %s %s\n",j,ggml_op_name(g->nodes[j]->op),g->nodes[j]->name);
        return 2;
    }
    ggml_set_name(rows,"q4r_pool24_41");
    if (ok()) return 3;
    ggml_set_name(rows,"q4r_pool24_40");
    if (!ok() || m.layer!=40) return 4;
    ++rot->op_params[11];
    if (ok()) return 5;
    --rot->op_params[11];
    if (!ok()) return 6;
    ggml_set_output(norm);
    if (ok()) return 7;
    ggml_free(c);
    puts("Q4R_TEST24_GRAPH PASS target mtp bounds sections closure physical_gpu=NOT_RUN");
}
