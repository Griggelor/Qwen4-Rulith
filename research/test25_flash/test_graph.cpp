#include "ggml-impl.h"
#include <cstdio>
#include <cstdlib>
#include "pool25_prefix.inc"
#include "match.inc"
#include "gate.inc"

int main() {
    ggml_context * c=ggml_init({4u<<20,nullptr,true});
    auto * g=ggml_new_graph(c);
    constexpr int n=31680;
    auto * raw=ggml_new_tensor_2d(c,GGML_TYPE_F16,128,n*4);
    auto * ids=ggml_new_tensor_1d(c,GGML_TYPE_I32,n*4);
    auto * pos=ggml_new_tensor_1d(c,GGML_TYPE_I32,n*4);
    auto * weight=ggml_new_tensor_1d(c,GGML_TYPE_F32,128);
    auto * rows=ggml_get_rows(c,raw,ids);
    ggml_set_name(rows,"q4r_pool25_39_13");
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
    // Flash-Next has a subsequent cast to F32. Only the F16 output
    // of the matched subgraph can be consumed by this later operator.
    ggml_build_forward_expand(g,ggml_cast(c,out,GGML_TYPE_F32));
    int i=0;
    while (i<g->n_nodes && g->nodes[i]!=rows) ++i;
    ggml_cuda_get_rows_mean4_match p;
    if (!ggml_cuda_match_get_rows_mean4(g,i,p)) return 1;
    q4r_pool25_match m{};
    auto ok=[&] { return q4r_pool25_match_graph(g,i,p,m); };
    if (!ok() || m.layer!=39 || m.raw!=raw || m.dst!=out || m.ids!=ids || m.pos!=pos || m.weight!=weight) {
        for (int j=i;j<g->n_nodes;j++) fprintf(stderr,"%d %s %s\n",j,ggml_op_name(g->nodes[j]->op),g->nodes[j]->name);
        return 2;
    }
    ggml_set_name(rows,"q4r_pool25_41_13");
    if (ok()) return 3;
    ggml_set_name(rows,"q4r_pool25_40_13");
    if (!ok() || m.layer!=40) return 4;
    using namespace q4r_flash25;
    if (!shape(48,2560,24,2,512,10,128,4,4,2048) || shape(40,2048,16,2,256,8,128,4,4,2048)) return 8;
    if (!decode(47,1,1,1,8192,true,true,false) || decode(48,1,1,1,8192,true,true,false) ||
        decode(3,1,1,1,8192,true,true,true) || decode(3,1,1,5,8192,true,true,false) ||
        decode(3,1,1,1,8191,true,true,false) || decode(3,1,1,1,8192,true,false,false)) return 9;
    struct Layer { ggml_tensor *ffn_down_exps, *ffn_gate_up_exps, *ffn_gate_exps, *ffn_up_exps; };
    Layer layers[48]={};
    ggml_tensor a{},b{};
    layers[3].ffn_gate_up_exps=&a;
    a.type=GGML_TYPE_Q8_0;
    if(family(layers)) return 10;
    a.type=GGML_TYPE_Q4_K;
    if(family(layers)!=3 || kind(GGML_TYPE_IQ4_XS)!=3) return 11;
    layers[47].ffn_down_exps=&b;
    b.type=GGML_TYPE_EXL3_M4;
    if(family(layers)!=2 || kind(GGML_TYPE_EXL3_G4)!=2) return 12;
    ggml_set_name(rows,"q4r_pool25_47_21");
    if (ok()) return 13;
    ggml_set_name(out,"q4r_flash_f16");
    if (!ok() || m.layer!=47 || m.family!=2 || m.queries!=1) return 14;
    ggml_set_name(rows,"q4r_pool25_48_21");
    if(ok()) return 15;
    ggml_set_name(rows,"q4r_pool25_47_35");
    if(ok()) return 16;
    ggml_set_name(rows,"q4r_pool25_47_31");
    if(!ok() || m.family!=3 || m.queries!=1) return 17;
    ++rot->op_params[11];
    if (ok()) return 5;
    --rot->op_params[11];
    if (!ok()) return 6;
    ggml_set_output(norm);
    if (ok()) return 7;
    ggml_free(c);
    puts("Q4R_TEST25_GRAPH PASS qwen4 mtp flash_exl3 flash_q4 ar bounds sections closure physical_gpu=NOT_RUN");
}
