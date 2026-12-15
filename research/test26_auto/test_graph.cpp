#include "ggml-impl.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include "../test20_fresh_score/q4r_fresh_score.hpp"
#include "mask.inc"
int main(){
    for (int width26 : {16,24}) for (int nq : {1,2,3,4}) {
        auto * ctx0=ggml_init({size_t(8)<<20,nullptr,true});
        const int64_t n_query=nq,width=2051,n_sel=2304;
        auto * top_k=ggml_new_tensor_2d(ctx0,GGML_TYPE_I32,width,n_query);
        auto * q=ggml_new_tensor_3d(ctx0,GGML_TYPE_F32,256,width26,nq);
        auto * k=ggml_new_tensor_3d(ctx0,GGML_TYPE_Q8_0,256,2,128256);
        auto * v=ggml_dup_tensor(ctx0,k);
#include "mask_graph26.inc"
        auto * q4=ggml_new_tensor_4d(ctx0,GGML_TYPE_F32,256,1,width26,nq);
        auto * att=ggml_flash_attn_ext_gather(ctx0,q4,k,v,mask,rows,0.0625f);
        auto * g=ggml_new_graph(ctx0);
        ggml_build_forward_expand(g,att);
        int i=0;
        while(i<g->n_nodes && strcmp(g->nodes[i]->name,"q4r_mask26_cast")) ++i;
        if(!q4r_mask26_match(g,i)){
            for(int j=0;j<g->n_nodes;j++) fprintf(stderr,"%d %s %s uses=%d\n",j,ggml_op_name(g->nodes[j]->op),g->nodes[j]->name,ggml_node_get_use_count(g,j));
            return 1;
        }
        assert(g->nodes[i+7]==att->src[3] && g->nodes[i+10]==att->src[8]->src[0]);
        ++shifted->op_params[1];
        assert(!q4r_mask26_match(g,i));
        --shifted->op_params[1];
        assert(q4r_mask26_match(g,i));
        ggml_build_forward_expand(g,ggml_sqr(ctx0,g->nodes[i]));
        assert(!q4r_mask26_match(g,i));
        ggml_set_output(shifted);
        assert(!q4r_mask26_match(g,i));
        ggml_free(ctx0);
    }
    puts("Q4R_TEST26_GRAPH PASS gather rows mask closure queries=1-4");
}
