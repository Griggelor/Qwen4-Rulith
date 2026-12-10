// Actual pinned GGML graph construction/allocation, not HIP schedule or execution.
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <set>
#include <stdexcept>
#include <vector>
#include "upstream_graph.inc"
using T=ggml_tensor;
static void require(bool x,const char*why){if(!x)throw std::runtime_error(why);}
static T *root(T*t){while(t->view_src)t=t->view_src;return t;}
static void walk(T*t,const std::set<T*>&boundary,std::set<T*>&region){
    if(!t||boundary.count(t)||t->op==GGML_OP_NONE||!region.insert(t).second)return;
    for(auto*s:t->src)walk(s,boundary,region);
}
struct Span{uintptr_t begin,end;};
static Span span(T*t){
    require(t&&t->data&&t->buffer,"unallocated tensor");
    const auto n=ggml_backend_buft_get_alloc_size(ggml_backend_buffer_get_type(t->buffer),t);
    uintptr_t begin=reinterpret_cast<uintptr_t>(t->data);
    require(n>0&&n<=std::numeric_limits<uintptr_t>::max()-begin,"invalid span");
    return {begin,begin+n};
}
static bool overlap(Span a,Span b){return a.begin<b.end&&b.begin<a.end;}
struct Verdict{int nodes,nonregion;bool closure,input_alias,output_alias;};
static Verdict inspect(ggml_cgraph*g,const std::vector<T*>&outputs,const std::set<T*>&boundary){
    std::set<T*> region;
    for(auto*t:outputs)walk(t,boundary,region);
    std::vector<int> idx,out_idx;
    std::vector<ggml_op> ops;
    std::set<T*> preserved(outputs.begin(),outputs.end());
    for(auto*t:outputs)preserved.insert(root(t));
    for(int i=0;i<ggml_graph_n_nodes(g);++i){
        T*t=ggml_graph_node(g,i);
        if(region.count(t)){
            idx.push_back(i);ops.push_back(t->op);
            if(preserved.count(t))out_idx.push_back(i);
        }
    }
    require(!idx.empty()&&idx.size()==region.size()&&!out_idx.empty(),"incomplete graph region");
    const int gaps=idx.back()-idx.front()+1-int(idx.size());
    const bool closure=ggml_can_fuse_subgraph_ext(g,idx.data(),int(idx.size()),ops.data(),out_idx.data(),int(out_idx.size()));
    // Deliberately stronger than upstream's generic range predicate: includes
    // NONE/input tensors, output pairs and canonical view backing buffers.
    std::set<T*> inputs,physical;
    for(auto*t:region)for(auto*s:t->src)if(s&&!region.count(s)){inputs.insert(s);inputs.insert(root(s));}
    for(auto*t:outputs)physical.insert(root(t));
    bool in_alias=false,out_alias=false;
    for(auto*o:physical){
        for(auto*i:inputs)if(overlap(span(o),span(i)))in_alias=true;
        for(auto*p:physical)if(p!=o&&overlap(span(o),span(p)))out_alias=true;
    }
    return {int(idx.size()),gaps,closure,in_alias,out_alias};
}
static void emit(int nb,int nq,int scenario,const char*part,Verdict v){
    std::printf("Q4R_QSA_GRAPH blocks=%d queries=%d scenario=%d part=%s nodes=%d gaps=%d closure=%d input_alias=%d output_alias=%d\n",
        nb,nq,scenario,part,v.nodes,v.nonregion,int(v.closure),int(v.input_alias),int(v.output_alias));
}
static void run(int nb,int nq,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});
    require(ctx,"context");
    auto*g=ggml_new_graph_custom(ctx,1024,false);
    auto input=[&](ggml_type type,int64_t a,int64_t b=1,int64_t c=1,int64_t d=1){
        auto*t=ggml_new_tensor_4d(ctx,type,a,b,c,d);ggml_set_input(t);return t;
    };
    T*score=input(GGML_TYPE_F32,nb,nq);
    T*cells=input(GGML_TYPE_I32,4*nb);
    T*tail=input(GGML_TYPE_I32,3,nq);
    probe_sorted=nullptr;probe_picked_score=nullptr;
    auto*sel=qwen4exp_select_complete_blocks(ctx,score,cells,tail,512,4);
    require(probe_sorted&&probe_picked_score&&sel->ne[0]==2051,"extracted graph");
    ggml_build_forward_expand(g,sel);
    // In the real model selection is expanded before attention. This fixture
    // deliberately inserts independent work for Q, as may occur in full graph.
    auto*q=input(GGML_TYPE_F32,256,1,8,nq);
    if(scenario==1){q=ggml_scale(ctx,q,0.5f);ggml_build_forward_expand(g,q);}
    // External output of original shared selection vs internal intermediate.
    if(scenario==2)ggml_set_output(sel);
    if(scenario==3)ggml_set_output(probe_picked_score);
    T*idx=nullptr,*rows=nullptr,*mask=nullptr;
    metadata(ctx,sel,nq,idx,rows,mask);
    require(idx&&rows&&mask&&rows->ne[0]==2304*nq&&mask->ne[0]==2304,"metadata shape");
    // Actual gather graph node, only constructed and allocated (not executed).
    auto*k=input(GGML_TYPE_Q8_0,256,1,4*nb);
    auto*v=input(GGML_TYPE_Q8_0,256,1,4*nb);
    auto*attn=ggml_flash_attn_ext_gather(ctx,q,k,v,mask,rows,0.0625f);
    ggml_set_output(attn);ggml_build_forward_expand(g,attn);
    auto*ga=ggml_gallocr_new(ggml_backend_cpu_buffer_type());
    require(ga&&ggml_gallocr_alloc_graph(ga,g),"original allocator");
    auto e=inspect(g,{sel},{probe_sorted,score,cells,tail});
    auto m=inspect(g,{rows,mask},{idx});
    auto p=inspect(g,{sel,rows,mask},{probe_sorted,score,cells,tail});
    emit(nb,nq,scenario,"expand",e);emit(nb,nq,scenario,"metadata",m);emit(nb,nq,scenario,"combined",p);
    require(e.nodes>0&&m.nodes>0&&p.nodes>e.nodes+m.nodes,"region accounting");
    if(scenario==1)require(p.nonregion>0,"interleaved graph incorrectly contiguous");
    if(scenario==3)require(!e.closure&&!p.closure,"external intermediate incorrectly elided");
    ggml_gallocr_free(ga);ggml_free(ctx);
}
int main(){
    try{
        require(overlap({1,3},{2,4})&&!overlap({1,3},{3,5}),"range boundaries");
        for(int nb:{8192,50000,65536})for(int nq=1;nq<=8;++nq)for(int scenario=0;scenario<4;++scenario)run(nb,nq,scenario);
        std::puts("Q4R_QSA_GRAPH_HOST cases=96 regions=288 PASS physical_gpu=NOT_RUN");
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
