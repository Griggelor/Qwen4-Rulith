#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <set>
#include <stdexcept>
#include <vector>
#include "upstream_hc_graph.inc"
#include "../graph_lifetime.hpp"
#include "../scheduler_lifetime.hpp"
#include <memory>
using T=ggml_tensor;
static void require(bool b,const char*why){if(!b)throw std::runtime_error(why);}
static T* root(T*t){while(t&&t->view_src)t=t->view_src;return t;}
static bool overlap(const T*a,const T*b){
    if(!a||!b||!a->data||!b->data||!a->buffer||!b->buffer)return true;
    uintptr_t x=reinterpret_cast<uintptr_t>(a->data),y=reinterpret_cast<uintptr_t>(b->data);
    size_t m=ggml_nbytes(a),n=ggml_nbytes(b);
    if(!m||!n||m>std::numeric_limits<uintptr_t>::max()-x||n>std::numeric_limits<uintptr_t>::max()-y)return true;
    return x<y+n&&y<x+m;
}
struct Plan{bool original=false,original_alias=false,semantic=false,closed=false,alias=false,existing_tail=false;int count=0;};
static Plan inspect(ggml_cgraph*g,T*add,T*xn,bool prior_tail_fused){
    Plan p;p.existing_tail=prior_tail_fused;
    ggml_cuda_hc_combine_norm_args a{};
    int i=-1,skip=0;
    for(int k=0;k<ggml_graph_n_nodes(g);++k){
        ggml_cuda_hc_combine_norm_args t{};
        int s=ggml_cuda_match_hc_combine_norm(g,k,32,t);
        if(s>0&&t.out_res==add&&t.out_xn==xn){i=k;skip=s;a=t;break;}
    }
    if(i<0)return p;
    p.original=true;p.original_alias=!ggml_cuda_hc_combine_norm_alias_ok(a);
    // Only the already-supported F32 whole4/whole5 narrow native probe.
    if(i<2||add->ne[1]!=4||add->ne[2]>8||(add->ne[0]!=2048&&add->ne[0]!=2560))return p;
    auto* tail=ggml_graph_node(g,i-1);auto* mul=ggml_graph_node(g,i-2);
    if(tail->op!=GGML_OP_ADD||mul->op!=GGML_OP_MUL||root(const_cast<T*>(a.block_out))!=tail||
        tail->src[1]!=mul||!ggml_are_same_shape(tail,mul))return p;
    T*routed=tail->src[0],*shared=mul->src[0],*gate=mul->src[1];
    if(!routed||!shared||!gate||routed==shared||!ggml_are_same_shape(routed,tail)||!ggml_are_same_shape(shared,tail)||
       gate->ne[0]!=1||gate->ne[1]!=tail->ne[1]||gate->ne[2]!=1||gate->ne[3]!=1||
       gate->op!=GGML_OP_UNARY||ggml_get_unary_op(gate)!=GGML_UNARY_OP_SIGMOID)return p;
    for(T*v:{routed,shared,gate,tail,mul})if(v->type!=GGML_TYPE_F32||!ggml_is_contiguous(v))return p;
    p.semantic=true;
    std::set<T*> internal;
    for(int k=i-2;k<=i+skip;++k){T*t=ggml_graph_node(g,k);if(t!=add&&t!=xn)internal.insert(t);}
    p.count=skip+3;
    p.closed=true;
    for(auto*t:internal)if(t->flags&GGML_TENSOR_FLAG_OUTPUT)p.closed=false;
    for(int k=0;k<ggml_graph_n_nodes(g);++k){
        if(k>=i-2&&k<=i+skip)continue;
        T*t=ggml_graph_node(g,k);
        for(auto*s:t->src)if(internal.count(s)||internal.count(root(s)))p.closed=false;
        if(internal.count(t->view_src)||internal.count(root(t->view_src)))p.closed=false;
    }
    // Candidate needs all six original inputs at the start; require strictly
    // disjoint physical ranges, including output/output. No in-place shortcut.
    p.alias=overlap(add,xn);
    for(const T*o:{add,xn})for(const T*in:{static_cast<const T*>(routed),static_cast<const T*>(shared),
        static_cast<const T*>(gate),a.residual,a.inject,a.gamma})p.alias|=overlap(o,in);
    return p;
}
static bool admitted(const Plan&p){return p.original&&!p.original_alias&&p.semantic&&p.closed&&!p.alias&&!p.existing_tail;}
static bool run(int E,int N,int scenario){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto input=[&](int64_t a,int64_t b=1,int64_t c=1){auto*v=ggml_new_tensor_3d(ctx,GGML_TYPE_F32,a,b,c);ggml_set_input(v);return v;};
    T* routed=input(E,N),*shared=input(E,N),*gate=ggml_sigmoid(ctx,input(1,N)),*res=input(E,4,N),*inj=input(4,N),*gamma=input(E*4);
    ggml_build_forward_expand(g,routed);ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);
    T*tail=actual_tail(ctx,routed,shared,gate);
    if(scenario==2)ggml_set_output(tail); // external block_out reader
    if(scenario==3)ggml_set_output(tail->src[1]); // exposed shared intermediate
    if(scenario==4){
        ggml_build_forward_expand(g,tail);
        auto*gap=ggml_scale(ctx,input(E,N),0.5f);ggml_set_output(gap);ggml_build_forward_expand(g,gap);
    }
    T*add=actual_combine(ctx,g,res,tail,inj),*xn=actual_norm(ctx,add,gamma,1e-5f);
    ggml_set_output(add);ggml_set_output(xn);
    ggml_build_forward_expand(g,xn);
    if(scenario==5){auto*feature=ggml_scale(ctx,xn,0.5f);ggml_set_output(feature);ggml_build_forward_expand(g,feature);}
    auto alloc=scenario<9?ggml_gallocr_new(ggml_backend_cpu_buffer_type()):nullptr;if(scenario<9)require(alloc,"alloc");
    // All-root pins only fixture: actual graph allocator dependency changes
    // require separate proof. Include reference block_out to preserve baseline.
    if(scenario==1||scenario==5||scenario==6)
        for(T*v:{routed,shared,gate,res,inj,gamma,tail,add,xn})ggml_gallocr_pin_tensor(alloc,root(v));
    Q4rAllocationCopy allocation(g);
    // Original backend adds block_out and inject to out_xn. Replay the
    // actual block view, not an arbitrary tensor pin. Candidate adds the
    // six live physical inputs to the same endpoint.
    if(scenario==7||scenario==8){
        ggml_cuda_hc_combine_norm_args ca{};
        bool found=false;
        for(int i=0;i<ggml_graph_n_nodes(g);++i){
            if(ggml_cuda_match_hc_combine_norm(g,i,32,ca)>0&&ca.out_xn==xn){found=true;break;}
        }
        require(found,"original dependency matcher");
        std::vector<T*> keep{const_cast<T*>(ca.block_out),inj};
        if(scenario==8)for(T*v:{routed,shared,gate,res,gamma})keep.push_back(v);
        allocation.keep_until(ctx,xn,keep);
    }
    std::unique_ptr<Q4rSchedulerAllocation> scheduler;
    size_t arena=0,callbacks=0,dependencies=0;
    if(scenario<9){
        require(ggml_gallocr_alloc_graph(alloc,allocation.graph()),"allocate");
        arena=ggml_gallocr_get_buffer_size(alloc,0);
    }else{
        scheduler=std::make_unique<Q4rSchedulerAllocation>();
        scheduler->allocate(g,[&](ggml_cgraph* split,Q4rSchedulerAllocation& sched){
            if(scenario==9)return;
            ggml_cuda_hc_combine_norm_args ca{};
            bool found=false;
            for(int i=0;i<ggml_graph_n_nodes(split);++i){
                if(ggml_cuda_match_hc_combine_norm(split,i,32,ca)>0&&ca.out_xn==xn){found=true;break;}
            }
            require(found,"actual scheduler split HC reference match");
            std::vector<T*> keep{const_cast<T*>(ca.block_out),inj};
            if(scenario==11)for(T*v:{routed,shared,gate,res,gamma})keep.push_back(v);
            sched.keep(xn,keep);
        });
        arena=scheduler->bytes();callbacks=scheduler->callbacks();dependencies=scheduler->dependencies();
        require(dependencies==(scenario==9?0u:scenario==10?2u:7u),"actual scheduler dependency count");
    }
    Plan p=inspect(g,add,xn,scenario==6);
    bool ok=admitted(p);
    if(scenario==1||scenario==5||scenario==8)require(ok,"protected reference/candidate graph not admitted");
    if(scenario==2||scenario==3||scenario==4||scenario==6)require(!ok,"unsafe candidate admitted");
    std::printf("%s E=%d T=%d scenario=%d original=%d original_alias=%d semantic=%d closed=%d alias=%d existing_tail=%d nodes=%d admitted=%d arena_bytes=%zu\n",
        scenario<9?"Q4R_HC_GRAPH_CELL":"Q4R_HC_SCHED_CELL",E,N,scenario,int(p.original),int(p.original_alias),int(p.semantic),int(p.closed),int(p.alias),int(p.existing_tail),p.count,int(ok),arena);
    if(scenario>=9)std::printf("Q4R_HC_SCHED_CALLBACK E=%d T=%d scenario=%d callbacks=%zu deps=%zu\n",E,N,scenario,callbacks,dependencies);
    if(alloc)ggml_gallocr_free(alloc);
    scheduler.reset();ggml_free(ctx);return ok;
}
int main(){
    try{
        int admitted[9]{};
        for(int e:{2048,2560})for(int t=1;t<=8;++t)for(int s=0;s<9;++s)admitted[s]+=run(e,t,s);
        std::printf("Q4R_HC_GRAPH_COMPLETE cells=144 normal=%d pinned=%d feature=%d original_deps=%d candidate_deps=%d physical_gpu=NOT_RUN PASS\n",admitted[0],admitted[1],admitted[5],admitted[7],admitted[8]);
        int sched[3]{};
        for(int e:{2048,2560})for(int t=1;t<=8;++t)for(int s=9;s<12;++s)sched[s-9]+=run(e,t,s);
        std::printf("Q4R_HC_SCHED_COMPLETE cells=48 normal=%d original_deps=%d candidate_deps=%d physical_gpu=NOT_RUN\n",sched[0],sched[1],sched[2]);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
