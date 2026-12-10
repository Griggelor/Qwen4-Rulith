// Existing pinned matcher, not a proposed matcher. CPU allocation only.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include "expand.cuh"
#include <array>
#include <climits>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <vector>
#include "upstream_graph.inc"
#include "upstream_match.inc"
using T=ggml_tensor;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
struct Match{int hits=0,skip=0;ggml_cuda_qsa_expand_args args{};};
static Match find(ggml_cgraph*g){
    Match m;
    for(int i=0;i<g->n_nodes;++i){
        ggml_cuda_qsa_expand_args a{};
        const int skip=ggml_cuda_match_qsa_expand(g,i,a);
        if(skip){++m.hits;m.skip=skip;m.args=a;}
    }
    require(m.hits<=1,"multiple matches");
    return m;
}
static void run(int nb,int nq,int tail_view,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});
    require(ctx,"context");
    auto*g=ggml_new_graph_custom(ctx,1024,false);
    auto input=[&](ggml_type type,int64_t a,int64_t b=1,int64_t c=1,int64_t d=1){
        auto*t=ggml_new_tensor_4d(ctx,type,a,b,c,d);ggml_set_input(t);return t;
    };
    auto*score=input(GGML_TYPE_F32,nb,nq);
    auto*cells=input(GGML_TYPE_I32,4*nb);
    auto*tail=input(GGML_TYPE_I32,3,nq);
    if(tail_view)tail=ggml_view_2d(ctx,tail,3,nq,tail->nb[1],0);
    probe_sorted=nullptr;probe_picked_score=nullptr;
    auto*sel=qwen4exp_select_complete_blocks(ctx,score,cells,tail,512,4);
    ggml_build_forward_expand(g,sel);
    if(scenario==2)ggml_set_output(probe_picked_score);
    T*idx=nullptr,*rows=nullptr,*mask=nullptr;
    metadata(ctx,sel,nq,idx,rows,mask);
    auto*q=input(GGML_TYPE_F32,256,1,8,nq);
    auto*k=input(GGML_TYPE_Q8_0,256,1,4*nb);
    auto*v=input(GGML_TYPE_Q8_0,256,1,4*nb);
    auto*attn=ggml_flash_attn_ext_gather(ctx,q,k,v,mask,rows,0.0625f);
    ggml_set_output(attn);ggml_build_forward_expand(g,attn);
    require(setenv("LLAMA_QSA_FUSE_EXPAND","0",1)==0,"disable env");
    require(find(g).hits==0,"disabled matcher accepted");
    require(setenv("LLAMA_QSA_FUSE_EXPAND","1",1)==0,"enable env");
    auto m=find(g);
    if(scenario==2)require(m.hits==0,"exposed internal output accepted");
    // Reproduce the seven exact backend alloc dependencies via the
    // scheduler's original view-tensor dependency representation, only in
    // the allocation graph copy. Never add them to the match graph.
    std::vector<T*> nodes(g->nodes,g->nodes+g->n_nodes);
    ggml_cgraph allocation=*g;
    int dep_count=0;
    if(scenario==1&&m.hits){
        auto&a=m.args;
        std::array<T*,7> keep={const_cast<T*>(a.blocks),const_cast<T*>(a.scores),
            const_cast<T*>(a.cells),const_cast<T*>(a.tail),a.cast_blocks,a.cast_cells,a.expanded};
        auto it=std::find(nodes.begin(),nodes.end(),a.output);
        require(it!=nodes.end(),"output absent");
        const auto position=it-nodes.begin()+1;
        static_assert(GGML_MAX_SRC>=7,"unexpected source capacity");
        auto*dep=ggml_view_tensor(ctx,keep[0]);
        for(size_t j=0;j<keep.size();++j)dep->src[j]=keep[j];
        nodes.insert(nodes.begin()+position,dep);
        allocation.nodes=nodes.data();allocation.n_nodes=int(nodes.size());
        dep_count=int(keep.size());
    }
    auto*ga=ggml_gallocr_new(ggml_backend_cpu_buffer_type());
    require(ga&&ggml_gallocr_alloc_graph(ga,&allocation),"allocator");
    auto after=find(g);
    require(after.hits==m.hits&&after.skip==m.skip,"matcher changed after allocation");
    int alias=-1;
    if(after.hits){
        auto&a=after.args;
        require(a.output==sel&&a.blocks->op==GGML_OP_TOP_K&&a.cast_blocks->type==GGML_TYPE_F32&&
                a.cast_cells->type==GGML_TYPE_F32&&a.expanded->type==GGML_TYPE_I32,"outputs");
        for(auto*t:{a.blocks,a.scores,a.cells,a.tail,(const T*)a.cast_blocks,(const T*)a.cast_cells,(const T*)a.expanded,(const T*)a.output})
            require(t->data,"unallocated matcher operand");
        alias=ggml_cuda_qsa_expand_alias_ok(a)?0:1;
    }
    std::printf("Q4R_QSA_EXISTING blocks=%d queries=%d tail_view=%d scenario=%d match=%d skip=%d deps=%d alias=%d\n",
                nb,nq,tail_view,scenario,m.hits,m.skip,dep_count,alias);
    ggml_gallocr_free(ga);ggml_free(ctx);
}
int main(){
    try{
        for(int nb:{8192,50000,65536})for(int nq=1;nq<=8;++nq)
            for(int tv=0;tv<2;++tv)for(int s=0;s<3;++s)run(nb,nq,tv,s);
        std::puts("Q4R_QSA_EXISTING_HOST cases=144 PASS physical_gpu=NOT_RUN");
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
