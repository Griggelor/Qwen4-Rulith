#include "ggml.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cstdio>
#include <stdexcept>
#include <vector>
#include "upstream_gate.inc"
#include "upstream_admission.inc"
#include "../gdn_graph/matcher.hpp"
using namespace q4r_gdn_graph;
static void require(bool b,const char* why){if(!b)throw std::runtime_error(why);}
static bool run(int h,int t,int n,int scenario) {
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1){auto*v=ggml_new_tensor_2d(ctx,GGML_TYPE_F32,a,b);ggml_set_input(v);return v;};
    T* w=input(64,2*h),*x=input(64,t*n),*dt=input(h),*a=input(h);
    T* ba=ggml_mul_mat(ctx,w,x),*beta=nullptr,*alpha=nullptr;
    qwen4exp_split_projection(ctx,ba,h,beta,alpha);
    auto out=actual_gates(ctx,beta,alpha,dt,a,h,t,n);
    ggml_set_output(out.beta);ggml_set_output(out.gate);
    if(scenario==1)ggml_set_output(out.soft);
    ggml_build_forward_expand(g,out.beta);
    ggml_build_forward_expand(g,out.gate);
    if(scenario==2){auto*read=ggml_scale(ctx,out.soft,0.5f);ggml_set_output(read);ggml_build_forward_expand(g,read);}
    auto candidate=inspect(g,out.beta,out.gate);
    require(candidate.semantic&&candidate.contiguous,"original graph geometry");
    int soft=-1;
    for(int i=0;i<ggml_graph_n_nodes(g);++i)if(ggml_graph_node(g,i)==out.soft)soft=i;
    require(soft>=0&&ggml_graph_node(g,soft+1)==out.gate->src[0],"adjacent original softplus/mul");
    const bool fused=original_softplus_mul(g,soft);
    require(fused==(t*n==1&&scenario==0),"existing fusion gate mismatch");
    int copies=0;
    for(int i=candidate.first;i<=candidate.last;++i)copies+=ggml_graph_node(g,i)->op==GGML_OP_CONT;
    // Logical compute nodes in the exact graph, counting CONT copies, beta,
    // add, softplus, mul. Excludes view/reshape; not actual launch census.
    require(copies==(t*n==1?0:2),"split copies");
    const int logical_stages=copies+4-int(fused);
    std::printf("Q4R_GDN_BASELINE_CELL H=%d T=%d N=%d scenario=%d existing_pair=%d cont=%d logical_stages=%d closed=%d\n",
        h,t,n,scenario,int(fused),copies,logical_stages,int(candidate.closed));
    ggml_free(ctx);return fused;
}
int main(){
    try{
        int cases=0,pairs=0;
        for(int h:{32,48,64})for(int t=1;t<=8;++t)for(int n:{1,2})for(int s=0;s<3;++s){
            pairs+=run(h,t,n,s);++cases;
        }
        require(cases==144&&pairs==3,"baseline grid");
        std::printf("Q4R_GDN_BASELINE_COMPLETE cells=%d existing_pair=%d physical_gpu=NOT_RUN\n",cases,pairs);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
