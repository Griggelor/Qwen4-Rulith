// Actual single-CPU scheduler allocation with original HC dependencies.
#include "ggml.h"
#include "ggml-backend.h"
#include "ggml-impl.h"
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <vector>
#include "upstream_owner.inc"
#include "upstream_hc_graph.inc"
#include "../hc_late_tail/matcher.hpp"
#include "../scheduler_lifetime.hpp"
using namespace q4r_hc_tail;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
struct Cell {bool admitted;unsigned mask;size_t arena;};
static int find(ggml_cgraph*g,T*x){for(int i=0;i<ggml_graph_n_nodes(g);++i)if(ggml_graph_node(g,i)==x)return i;return -1;}
static Cell run(int E,int K,int N,int arm){
    auto*ctx=ggml_init({8*1024*1024,nullptr,true});require(ctx,"ctx");
    auto*g=ggml_new_graph_custom(ctx,512,false);
    auto in=[&](ggml_type type,int64_t a,int64_t b=1,int64_t c=1){auto*v=ggml_new_tensor_3d(ctx,type,a,b,c);ggml_set_input(v);return v;};
    auto type=arm==8?GGML_TYPE_F32:GGML_TYPE_Q8_0;
    T*raw=ggml_mul_mat_id(ctx,in(type,32,E,K+2),in(GGML_TYPE_F32,32,K,N),in(GGML_TYPE_I32,K,N));
    T*weights=in(GGML_TYPE_F32,1,K,N);
    T*shared=ggml_mul_mat(ctx,in(type,32,E),in(GGML_TYPE_F32,32,N));
    T*gate=ggml_sigmoid(ctx,in(GGML_TYPE_F32,1,N));
    T*mul=ggml_mul(ctx,shared,gate);
    if(arm==7){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    T*routed=actual_reduction(ctx,g,ggml_mul(ctx,raw,weights),E,N,K);
    if(arm!=7){ggml_build_forward_expand(g,shared);ggml_build_forward_expand(g,gate);}
    T*tail=ggml_add(ctx,routed,mul);
    T*res=in(GGML_TYPE_F32,E,4,N),*inj=in(GGML_TYPE_F32,4,N),*gamma=in(GGML_TYPE_F32,E*4);
    T*add=actual_combine(ctx,g,res,tail,inj),*xn=actual_norm(ctx,add,gamma,1e-5f);
    ggml_set_output(add);ggml_set_output(xn);ggml_build_forward_expand(g,xn);
    if(arm==9){auto*extra=ggml_scale(ctx,mul,0.5f);ggml_set_output(extra);ggml_build_forward_expand(g,extra);}
    Plan pre;require(matches(g,find(g,mul),pre)==(arm<7),"original structural guard");
    auto sched=std::make_unique<Q4rSchedulerAllocation>();
    size_t expected_deps=0;
    sched->allocate(g,[&](ggml_cgraph*split,Q4rSchedulerAllocation&s){
        ggml_cuda_hc_combine_norm_args ca{};
        bool found=false;
        for(int i=0;i<ggml_graph_n_nodes(split);++i)
            if(ggml_cuda_match_hc_combine_norm(split,i,32,ca)>0&&ca.out_xn==xn){found=true;break;}
        require(found,"original HC split matcher");
        // Preserve actual prior HC scheduler policy in every arm.
        s.keep(xn,{const_cast<T*>(ca.block_out),inj});expected_deps=2;
        Plan p;const bool ok=matches(split,find(split,mul),p);
        require(ok==(arm<7),"actual late-tail split matcher");
        if(!ok)return;
        require(p.dst==tail&&p.routed==routed&&p.shared==shared&&p.gate==gate,"exact dependency endpoints");
        std::vector<T*> extra;
        switch(arm){
            case 0:break;
            case 1:extra={p.routed};break;
            case 2:extra={p.shared};break;
            case 3:extra={p.gate};break;
            case 4:extra={p.shared,p.gate};break;
            case 5:extra={p.routed,p.shared};break;
            case 6:extra={p.routed,p.shared,p.gate};break;
        }
        if(!extra.empty()){s.keep(p.dst,extra);expected_deps+=extra.size();}
    });
    require(sched->callbacks()==1&&sched->dependencies()==expected_deps,"actual callback count");
    Plan after;const bool matched=matches(g,find(g,mul),after);
    require(matched==(arm<7),"post allocation structural guard");
    unsigned mask=0;
    if(matched){
        for(const auto*v:{after.routed,after.shared,after.gate,after.mul,after.dst})
            require(v&&v->data&&v->buffer,"allocated roots");
        mask=(!disjoint(after.dst,after.routed)?1u:0u)|(!disjoint(after.dst,after.shared)?2u:0u)|(!disjoint(after.dst,after.gate)?4u:0u);
        require(allocated(after)==(mask==0),"alias consistency");
    }
    Cell c{matched&&allocated(after),mask,sched->bytes()};
    if(arm==6)require(c.admitted,"all three dependencies did not clear alias");
    if(arm>=7)require(!c.admitted&&expected_deps==2,"negative arm admitted");
    std::printf("Q4R_HC_LATE_TAIL_SCHED E=%d K=%d T=%d arm=%d admitted=%d alias_mask=%u arena=%zu deps=%zu\n",
                E,K,N,arm,int(c.admitted),mask,c.arena,sched->dependencies());
    sched.reset();ggml_free(ctx);return c;
}
int main(){
    try{
        int admitted[10]{},base_masks[8]{},zero[7]{};
        long long low[7]{},high[7]{};
        bool first=true;
        for(int e:{2048,2560})for(int k:{2,8})for(int t:{1,2,4,8}){
            Cell base=run(e,k,t,0);admitted[0]+=base.admitted;++base_masks[base.mask];
            for(int arm=1;arm<10;++arm){
                Cell c=run(e,k,t,arm);admitted[arm]+=c.admitted;
                if(arm>=7)continue;
                auto delta=static_cast<long long>(c.arena)-static_cast<long long>(base.arena);
                zero[arm]+=delta==0;
                if(first){low[arm]=high[arm]=delta;}
                else{low[arm]=std::min(low[arm],delta);high[arm]=std::max(high[arm],delta);}
            }
            first=false;
        }
        require(admitted[6]==16&&!admitted[7]&&!admitted[8]&&!admitted[9],"complete dependency grid");
        for(int m=0;m<8;++m)std::printf("Q4R_HC_LATE_TAIL_SCHED_BASE mask=%d cells=%d\n",m,base_masks[m]);
        for(int a=1;a<7;++a)std::printf("Q4R_HC_LATE_TAIL_SCHED_DELTA arm=%d admitted=%d zero=%d min=%lld max=%lld\n",a,admitted[a],zero[a],low[a],high[a]);
        std::printf("Q4R_HC_LATE_TAIL_SCHED_COMPLETE PASS cells=160 normal=%d routed=%d shared=%d gate=%d shared_gate=%d routed_shared=%d all=%d negative=48 physical_gpu=NOT_RUN\n",
            admitted[0],admitted[1],admitted[2],admitted[3],admitted[4],admitted[5],admitted[6]);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
