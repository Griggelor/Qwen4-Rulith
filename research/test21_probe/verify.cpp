// Run the staged graph fragment with synthetic raw keys. No model or HIP execution.
#include "ggml-impl.h"
#include "ggml-cpu.h"
#include "q4r_rank_cache.hpp"
#include <cassert>
#include <climits>
#include <cstdio>
#include <numeric>
using half=uint16_t;
#include "native.inc"

static void probe(int n_blocks) {
    constexpr int idx_dim=128,r=4,n_stream=1,n_query=3,n_tps=3,n_idx_h=4,first=0,il=3;
    const int score_blocks=n_blocks,kv=r*n_blocks;
    auto * ctx0=ggml_init({size_t(n_blocks==8192?512:1536)<<20,nullptr,false});
    assert(ctx0);
    auto * k_all=ggml_new_tensor_3d(ctx0,GGML_TYPE_F16,idx_dim,kv,1);
    auto * norm=ggml_new_tensor_1d(ctx0,GGML_TYPE_F32,idx_dim);
    auto * data=static_cast<uint16_t *>(k_all->data);
    for (int i=0;i<kv*idx_dim;++i) data[i]=uint16_t(0x3000u+(uint32_t(i)*7919u)%4093u);
    for (int j=0;j<idx_dim;++j) static_cast<float*>(norm->data)[j]=.8f+.002f*j;
    struct Memory {
        ggml_tensor * keys;
        ggml_tensor * get_kb(int i) const {assert(i==3);return keys;}
    } mem{ggml_new_tensor_2d(ctx0,GGML_TYPE_F16,idx_dim,kv)};
    auto * mctx_hyb=&mem;
    struct HP {int n_layer()const{return 40;}} hparams;
    auto ints=[&](int n){return ggml_new_tensor_1d(ctx0,GGML_TYPE_I32,n);};
    struct Input {
        ggml_tensor * blk_cells,* blk_pos,* rank_rows,* rank_cells,* rank_pos,* rank_dst;
        bool rank_full;
        std::vector<ggml_tensor *> rank_keys,rank_proof;
    } in{ints(4*n_blocks),ints(4*n_blocks),ints(n_blocks),ints(32),ints(32),ints(8),true,{},{}};
    auto * inp=&in;
    auto build_block_keys=[&](ggml_tensor * ids,ggml_tensor * pos,int64_t n) {
        auto * m=ggml_reshape_4d(ctx0,ggml_get_rows(ctx0,k_all,ids),idx_dim,4,n,1);
        ggml_tensor * v=nullptr;
        for(int i=0;i<4;i++) {
            auto * z=ggml_cont(ctx0,ggml_view_3d(ctx0,m,idx_dim,n,1,m->nb[2],m->nb[3],i*m->nb[1]));
            v=v?ggml_add(ctx0,v,z):z;
        }
        auto * scaled=ggml_scale(ctx0,v,.25f);
        auto * pk=ggml_mul(ctx0,ggml_rms_norm(ctx0,scaled,1.e-6f),norm);
        int sections[4]={11,11,10,0};
        pk=ggml_rope_multi(ctx0,ggml_reshape_3d(ctx0,pk,idx_dim,1,n),pos,nullptr,64,sections,
                           40,1048576,1.e7f,1.f,0.f,1.f,32.f,1.f);
        return ggml_reshape_3d(ctx0,pk,idx_dim,n,1);
    };
    q4r_rank_cache::Plan plan;
    std::vector<int32_t> members(kv),axes(kv);
    std::iota(members.begin(),members.end(),0);
    for(int i=0;i<kv;i++)axes[i]=(i%n_blocks)*4+(i/n_blocks);
    auto put=[](ggml_tensor * t,const auto & v){assert(ggml_nbytes(t)==v.size()*sizeof(v[0]));std::memcpy(t->data,v.data(),ggml_nbytes(t));};
    for (bool full:{true,false}) {
        inp->rank_full=full;inp->rank_keys.clear();inp->rank_proof.clear();
        auto * gf=ggml_new_graph(ctx0);
        ggml_tensor * pooled=nullptr;
#include "candidate.inc"
        assert(inp->rank_proof.size()==1);
        ggml_build_forward_expand(gf,pooled);
        for(int pass=0;pass<(full?1:6);++pass) {
            plan.begin(true);
            int w=kv-3-7*pass;
            plan.writes={w,w+1,w+2};
            for(auto id:plan.writes) data[id*idx_dim+17]^=0x8000;
            if(!full) {
                std::swap(members[8+pass],members[14+pass]);
                axes[(pass%4)*n_blocks+33]+=17;
            }
            plan.cells=members;plan.pos=axes;
            assert(plan.plan(n_blocks,kv) && plan.full==full);
            put(inp->blk_cells,members);put(inp->blk_pos,axes);put(inp->rank_rows,plan.rows);
            if(!full) {put(inp->rank_cells,plan.dc);put(inp->rank_pos,plan.dp);put(inp->rank_dst,plan.dest);}
            assert(ggml_graph_compute_with_ctx(ctx0,gf,2)==GGML_STATUS_SUCCESS);
            assert(!std::memcmp(mem.keys->data,inp->rank_proof.front()->data,ggml_nbytes(inp->rank_proof.front())));
            plan.submitted=true;assert(plan.commit(true));
        }
        auto * q=ggml_new_tensor_3d(ctx0,GGML_TYPE_F32,idx_dim,n_idx_h,n_query);
        auto * score_keys=pooled;
        ggml_tensor * score=nullptr;
#include "score.inc"
        auto * out=qwen4exp_apply_compact_visibility(ctx0,score,ints(n_blocks+3),n_blocks,0,n_query);
        auto * g=ggml_new_graph(ctx0);
        ggml_build_forward_expand(g,ggml_cont(ctx0,ggml_top_k(ctx0,out,2048)));
        int hits=0;
        for(int i=0;i<g->n_nodes;i++){
            ggml_cuda_idx_dec_match match;
            if(ggml_cuda_match_idx_score_dec(g,i,match)){
                assert(match.a.out==out && match.a.kb->op==GGML_OP_SET_ROWS && match.a.rows==inp->rank_rows);
                ++hits;
            }
        }
        assert(hits==1);
    }
    ggml_free(ctx0);
}
int main(){
    probe(8192);probe(31616);
    std::puts("PASS CPU full and incremental F16 pooling, normalization, four-axis RoPE and structural matcher");
}
