#include "planner.hpp"
#include "selection.hpp"
#include <algorithm>
#include <cassert>
#include <iostream>
#include <random>
using namespace q4r_ranked;
static Block block(uint32_t row,uint32_t start,uint64_t version=1,int32_t rope=0){
    Block b{row,0,{rope,rope,rope,rope},{}};
    for(uint32_t j=0;j<4;++j)b.members.push_back({start+j,version});
    return b;
}
template<class F>static void reject(F f){
    bool failed=false;try{f();}catch(const std::exception&){failed=true;}assert(failed);
}
static void planner_test(){
    Cache c(0,4,262144);
    std::vector<Block> v;for(uint32_t i=0;i<33792;++i)v.push_back(block(i*4,i*4,1,int32_t(i*4)));
    auto p=c.prepare(v,8);assert(p.full&&p.dirty.size()==v.size());assert(c.valid_rows()==0);
    reject([&]{c.prepare(v,8);});c.complete(p.ticket,true);assert(c.valid_rows()==v.size());
    p=c.prepare(v,8);assert(!p.full&&p.dirty.empty()&&p.hits==v.size());c.complete(p.ticket,true);
    v.push_back(block(135168,135168,1,135168));
    p=c.prepare(v,8);assert(!p.full&&p.dirty==std::vector<uint32_t>{135168});c.complete(p.ticket,true);
    ++v[5].members[3].raw_version;
    p=c.prepare(v,8);assert(p.dirty==std::vector<uint32_t>{20});c.complete(p.ticket,true);
    std::swap(v[7].members[0],v[7].members[1]);++v[8].rope[2];
    p=c.prepare(v,8);assert((p.dirty==std::vector<uint32_t>{28,32}));c.complete(p.ticket,true);
    // Insertion/deletion shifting every later rank group.
    for(std::size_t i=0;i<v.size();++i)v[i]=block(uint32_t(i*4),uint32_t(i*4+1),1,int32_t(i*4));
    p=c.prepare(v,8);assert(p.full&&p.dirty.size()==v.size());c.complete(p.ticket,true);
    p=c.prepare(v,8);c.complete(p.ticket,false);assert(c.valid_rows()==0);
    p=c.prepare(v,8);assert(p.full);c.invalidate();reject([&]{c.complete(p.ticket,true);});
    p=c.prepare(v,8);c.complete(p.ticket,true);
    auto invalid=v;invalid[1].row=invalid[0].row;reject([&]{c.prepare(invalid,8);});
    invalid=v;invalid[1].members[0]=invalid[0].members[0];reject([&]{c.prepare(invalid,8);});
    invalid=v;invalid[0].members[0].raw_version=0;reject([&]{c.prepare(invalid,8);});
    invalid=v;invalid[0].seq=1;reject([&]{c.prepare(invalid,8);});
    p=c.prepare(v,8);assert(p.dirty.empty());c.complete(p.ticket,true);
    // Differential metadata replay against complete recomputation.
    Cache small(0,4,512);std::vector<Block> desired;for(uint32_t i=0;i<32;++i)desired.push_back(block(i*4,i*4));
    std::map<uint32_t,Block> simulated;
    std::mt19937 rng(4381);
    for(int step=0;step<256;++step){
        if(step%17==0){small.invalidate();simulated.clear();}
        ++desired[rng()%desired.size()].members[rng()%4].raw_version;
        if(step%7==0)std::swap(desired[0].members[0],desired[0].members[1]);
        if(step%11==0)++desired[1].rope[3];
        auto plan=small.prepare(desired,step%5);
        for(auto row:plan.dirty){
            auto it=std::find_if(desired.begin(),desired.end(),[&](const Block& b){return b.row==row;});
            assert(it!=desired.end());simulated[row]=*it;
        }
        for(const auto& b:desired)assert(simulated.at(b.row)==b);
        small.complete(plan.ticket,true);
    }
}
static void selection_test(){
    const float inf=std::numeric_limits<float>::infinity();
    auto s=canonical_share({4,2,2,-1,0,9,3},{0,-inf,0,-inf,0});assert(s.usable&&(s.cells==std::vector<int32_t>{0,2,4}));
    assert(!canonical_share({0},{-inf}).usable);assert(!canonical_share({0},{1}).usable);
    assert(!canonical_share({0},{-0.0f}).usable);assert(!canonical_share({0},{std::numeric_limits<float>::quiet_NaN()}).usable);
    assert(!canonical_share({}, {0}).usable);
    std::mt19937 rng(613);
    for(int t=0;t<512;++t){
        std::vector<float> mask(4096);
        for(auto& m:mask)m=rng()%3==0?-inf:0.0f;
        std::vector<int32_t> picks(2115);
        for(auto& i:picks)i=int32_t(rng()%4200)-50;
        // Exact set produced by original top_k_mask's copy of live mask cells.
        std::vector<float> dense(mask.size(),-inf);
        for(int32_t i:picks)if(i>=0&&size_t(i)<mask.size())dense[i]=mask[i];
        std::vector<int32_t> expected;
        for(size_t i=0;i<dense.size();++i)if(dense[i]==0)expected.push_back(int32_t(i));
        auto got=canonical_share(picks,mask);
        assert(got.usable==!expected.empty());assert(got.cells==expected);
    }
}
int main(){planner_test();selection_test();std::cout<<"Q4R_RANKED_REUSE_REFERENCE PASS metadata_replay=256 selection_replay=512 physical_gpu=NOT_RUN\n";}
