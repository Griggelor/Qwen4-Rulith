// Real llama_kv_cells metadata, exact extracted restore/active-block methods.
// Mock state I/O and GPU/cache ownership boundary. No model or tensor data.
#include "llama-kv-cells.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
struct llama_io_read_i {};
struct RestoreInput {
    std::vector<llama_kv_cells> source;
    std::vector<std::vector<uint32_t>> ids;
    int fail=0;
    bool empty=false;
    std::vector<int> calls;
};
struct llama_kv_cache {
    using slot_info_vec_t=std::vector<int>;
    std::vector<llama_kv_cells> streams;
    RestoreInput* input=nullptr;
    int role=0;
    bool regions=false,mrope=false;
    llama_kv_cache(int n,RestoreInput&in,int r,bool m):streams(n),input(&in),role(r),mrope(m){
        for(auto&c:streams)c.resize(2048);
    }
    uint32_t get_n_stream()const{return uint32_t(streams.size());}
    llama_kv_cells& get_cells(llama_seq_id s){return streams.at(streams.size()==1?0:size_t(s));}
    const llama_kv_cells& get_cells(llama_seq_id s)const{return streams.at(streams.size()==1?0:size_t(s));}
    uint32_t n_pos_per_embd()const{return mrope?4:1;}
    bool get_regions()const{return regions;}
    void seq_rm(llama_seq_id s,llama_pos,llama_pos){
        input->calls.push_back(1);
        for(auto&c:streams){
            for(uint32_t i=0;i<c.size();++i)
                if(!c.is_empty(i)&&c.seq_has(i,s))c.seq_rm(i,s);
        }
    }
    void state_read_sinfo(llama_io_read_i&,llama_seq_id,llama_state_seq_flags,
                         slot_info_vec_t*out,const slot_info_vec_t*in){
        input->calls.push_back(role);
        if(input->fail==role)throw std::runtime_error("injected boundary failure");
        if(input->empty){if(in)require(in->empty(),"empty slot agreement");return;}
        if(role==4)require(in&&in->size()==streams.size(),"index adopts attention slots");
        for(size_t i=0;i<streams.size();++i){
            auto snapshot=input->source[i].cp(input->ids[i]);
            streams[i].set(input->ids[i],snapshot);
            if(out)out->push_back(int(i));
        }
    }
};
struct Recurrent {
    RestoreInput* input;
    void state_read(llama_io_read_i&,llama_seq_id,llama_state_seq_flags){
        input->calls.push_back(3);
        if(input->fail==3)throw std::runtime_error("injected recurrent boundary failure");
    }
};
static bool hybrid_idx_no_recr(Recurrent*p){return p==nullptr;}
struct llama_memory_hybrid_idx {
    RestoreInput* input;
    llama_kv_cache attn,idx;
    llama_kv_cache*mem_idx=&idx;
    Recurrent recr;
    bool kb_dup=false;
    int stale=0,forgot=0,marked=0,dropped=0;
    llama_memory_hybrid_idx(int n,RestoreInput&in,bool m):input(&in),attn(n,in,2,m),idx(n,in,4,m),recr{&in}{}
    void share_forget(llama_seq_id){++forgot;input->calls.push_back(5);}
    void kb_mark_stale(llama_seq_id){++marked;input->calls.push_back(6);}
    void mem_idx_stale_set(llama_seq_id,int n){require(n==0,"stale reset");++stale;input->calls.push_back(7);}
    llama_kv_cache*get_mem_attn(){return &attn;}
    const llama_kv_cache*get_mem_idx()const{return mem_idx;}
    Recurrent*get_mem_recr(){return &recr;}
    bool kb_pos_dup()const{return kb_dup;}
    void state_drop(llama_seq_id){++dropped;input->calls.push_back(8);for(auto&c:attn.streams)c.reset();for(auto&c:idx.streams)c.reset();}
    void state_read(llama_io_read_i&,llama_seq_id,llama_state_seq_flags);
};
struct llama_ubatch {uint32_t n_tokens=0;llama_pos*pos=nullptr;llama_seq_id**seq_id=nullptr;int32_t*n_seq_id=nullptr;};
struct IdxView {int64_t n_kv=2048;int64_t get_n_kv()const{return n_kv;}};
struct llama_memory_hybrid_idx_context {
    llama_memory_hybrid_idx*mem;
    bool full_cache=false,scalar=true;
    IdxView view;
    uint32_t get_n_stream()const{return mem->idx.get_n_stream();}
    const IdxView*get_idx()const{return &view;}
    bool qsa_scalar_visibility(const llama_ubatch&)const{return scalar;}
    int64_t qsa_active_blocks(const llama_ubatch&,uint32_t,int64_t)const;
    int64_t original_active_blocks(const llama_ubatch&,uint32_t,int64_t)const;
};
static int ranking_markers=0;
static void LLAMA_LOG_INFO(const char*msg){
    require(std::string(msg)=="Q4R_QSA_RESTORE_LAYOUT schema=1 ranked=1\n","unexpected restore marker");
    ++ranking_markers;
}
#include "actual.inc"

static void fill(llama_kv_cells&c,const std::vector<uint32_t>&ids,int layout,llama_seq_id seq){
    for(size_t i=0;i<ids.size();++i){
        auto pos=llama_pos(layout==1?i/4:layout==2?i*2:i);
        auto cell=ids[ids.size()-1-i]; // physical order deliberately reversed
        c.pos_set(cell,pos);
        c.ext_set(cell,{pos+(layout==3?1:0),pos,LLAMA_TOKEN_NULL});
        c.seq_add(cell,seq);
    }
}
static RestoreInput source(int n,int layout,llama_seq_id s){
    RestoreInput in;in.source.resize(n);in.ids.resize(n);
    for(int i=0;i<n;++i){
        in.source[i].resize(2048);
        for(uint32_t j=0;j<520;++j)in.ids[i].push_back(17+j*2);
        // All streams populated; one designated stream/sequence gets layout.
        fill(in.source[i],in.ids[i],n==1||i==s?layout:0,n==1?s:i);
    }
    return in;
}
static void compare(const llama_kv_cells&a,const llama_kv_cells&b,llama_seq_id s){
    require(a.seq_pos_cells(s)==b.seq_pos_cells(s),"actual restored position index");
    require(a.seq_cell_count(s)==b.seq_cell_count(s),"actual restored count");
    for(auto [p,i]:a.seq_pos_cells(s)){
        require(b.pos_get(i)==p&&a.ext_get(i).x==b.ext_get(i).x&&a.ext_get(i).y==b.ext_get(i).y,"actual restored metadata");
    }
}
static int64_t blocks_for(llama_memory_hybrid_idx_context&ctx,llama_seq_id s,int ratio,bool old){
    llama_pos pos=2047;llama_seq_id* seq=&s;int32_t n=1;
    llama_ubatch ub{1,&pos,&seq,&n};
    return old?ctx.original_active_blocks(ub,ratio,64):ctx.qsa_active_blocks(ub,ratio,64);
}
int main(){
    try{
        int cases=0,old_under=0;
        for(int layout=0;layout<4;++layout)for(bool mrope:{false,true})
        for(int n:{1,3})for(bool all:{false,true})for(bool sticky:{false,true}){
            llama_seq_id s=n==1?7:2;
            auto in=source(n,layout,s);llama_memory_hybrid_idx mem(n,in,mrope);mem.kb_dup=sticky;
            llama_io_read_i io;
            const int markers_before=ranking_markers;
            mem.state_read(io,all?-1:s,0);
            bool ranked=sticky||layout==1||layout==2||(layout==3&&mrope);
            require(mem.kb_dup==ranked,"actual restore classification");
            require(ranking_markers-markers_before==int(ranked&&!sticky),"bounded ranking transition marker");
            require(mem.forgot==1&&mem.marked==1&&mem.stale==1&&!mem.dropped,"actual restore invalidation");
            require(in.calls==std::vector<int>({5,6,2,3,4,7}),"actual restore order");
            compare(mem.idx.get_cells(s),in.source[n==1?0:s],s);
            compare(mem.attn.get_cells(s),mem.idx.get_cells(s),s);
            llama_memory_hybrid_idx_context ctx{&mem,false,true,{}};
            if(n!=1){require(blocks_for(ctx,s,4,false)==0,"multi-stream reservation fallback");}
            else for(int ratio:{2,4,8,16,32,64}){
                const auto bound=blocks_for(ctx,s,ratio,false);
                require((bound?bound:(ctx.view.n_kv+ratio-1)/ratio)>=520/ratio,"patched active reservation underbounds complete blocks");
                // Force the stale layout flag to false: defense in depth.
                bool saved=mem.kb_dup;mem.kb_dup=false;
                const auto old=blocks_for(ctx,s,ratio,true);
                const auto fixed=blocks_for(ctx,s,ratio,false);
                require((fixed?fixed:(ctx.view.n_kv+ratio-1)/ratio)>=520/ratio,"physical count bound under stale flag");
                old_under+=old>0&&old<520/ratio;
                mem.kb_dup=saved;
            }
            ++cases;
        }
        // Real copy/set metadata with shared cells, another sequence and
        // physical moves. Distinguish unique physical cells from memberships.
        auto in=source(1,1,7);auto&src=in.source[0];
        for(uint32_t i:in.ids[0])src.seq_add(i,8);
        llama_memory_hybrid_idx mem(1,in,false);llama_io_read_i io;
        mem.state_read(io,-1,0);require(mem.kb_dup,"all sequence restore");
        compare(mem.idx.get_cells(7),src,7);compare(mem.idx.get_cells(8),src,8);
        auto &c=mem.idx.get_cells(7);
        c.mv(in.ids[0][0],0);
        require(c.seq_cell_count(7)==520&&c.seq_cell_count(8)==520,"actual shared move membership");
        require(hybrid_idx_restored_needs_ranking(c,7,false),"actual moved repeated positions");
        ++cases;
        // Exact method failure cleanup and partial-only/empty restore paths.
        for(int fail:{2,3,4}){
            auto bad=source(1,1,7);bad.fail=fail;llama_memory_hybrid_idx m(1,bad,false);
            bool threw=false;try{m.state_read(io,7,0);}catch(const std::runtime_error&){threw=true;}
            require(threw&&m.dropped==1&&m.idx.get_cells(7).get_used()==0&&m.attn.get_cells(7).get_used()==0,"actual catch cleanup");
            require(m.stale==0,"failed restore stale reset");++cases;
        }
        auto partial=source(1,1,7);llama_memory_hybrid_idx m(1,partial,false);
        m.state_read(io,7,LLAMA_STATE_SEQ_FLAGS_PARTIAL_ONLY);
        require(partial.calls==std::vector<int>({5,6,3})&&!m.kb_dup&&!m.stale,"partial only");
        ++cases;
        auto empty=source(1,1,7);empty.empty=true;llama_memory_hybrid_idx e(1,empty,false);
        e.state_read(io,7,0);require(!e.kb_dup&&!e.stale,"empty restore");
        ++cases;
        require(old_under>0,"old bound regression not reproduced");
        std::printf("Q4R_RESTORE_ACTUAL_HOST PASS cases=%d old_underbound=%d actual_cells=1 actual_restore_method=1 actual_active_blocks=1 io_boundary_mock=1 physical_gpu=NOT_RUN\n",cases,old_under);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
