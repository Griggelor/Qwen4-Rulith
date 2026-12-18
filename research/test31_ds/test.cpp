#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>
#include <array>
#define GGML_ASSERT assert
#define GGML_ABORT(x) std::abort()
#include "lru.inc"
#include "seed.inc"
int main() {
    std::mt19937 rng(31);
    for (int slots:{12,64,259,512}) {
        moe_cache_lru l;
        const int layers=4, experts=128;
        l.init(layers,experts,slots);
        std::vector<std::vector<int32_t>> map(layers,std::vector<int32_t>(experts,l.empty));
        std::vector<std::array<int,3>> mem(slots);
        for (int i=0;i<layers;i++) l.slot_map[i]=map[i].data();
        q4r_seed31 work;
        auto check=[&]{
            int count=0;
            for (int i=0;i<layers;++i) for (int e=0;e<experts;++e) {
                const int s=map[i][e];
                if (s==l.empty) continue;
                assert(s>=0 && s<slots && l.key_of[s]==l.make_key(i,e));
                for (int p=0;p<3;++p) assert(mem[s][p]==3*l.make_key(i,e)+p+1);
                ++count;
            }
            assert(count==l.n_filled);
            int total=0;
            for(int c=0;c<l.n_class;c++){
                int prev=-1;
                for(int s=l.head[c];s>=0;s=l.next[s]){
                    assert(++total<=slots && l.prev[s]==prev && l.list_of[s]==c);
                    prev=s;
                }
                assert(prev==l.tail[c]);
            }
            assert(total==slots);
        };
        auto part=[&](int i,int p,const std::vector<int> & hits,bool ok=true) {
            if (!work.prepare(l,i,layers,p,hits)) return false;
            return work.stage(l,i,p,[&](int e,int s,int n){
                for (int j=0;j<n;++j) {
                    assert(hits[e+j] && l.key_of[s+j]<0);
                    mem[s+j][p]=3*l.make_key(i,e+j)+p+1;
                }
                return ok;
            });
        };
        std::vector<int> full(experts,1);
        full[90]=500;
        assert(!part(0,0,full) && !part(0,2,full) && !part(0,1,full,false));
        assert(l.n_filled==0);
        assert(!part(0,1,full) && !part(1,2,full) && !part(1,1,full));
        work.clear();
        for(int i=0;i<layers;i++){
            assert(!part(i,2,full) && !part(i,2,full) && !part(i,0,full));
            assert(part(i,1,full));
            assert(map[i][88]!=l.empty);
            check();
        }
        const int first=l.n_filled;
        assert(first==layers*((slots-slots/16)/layers));
        for(int i=0;i<layers;i++) for(int p=0;p<3;p++) assert(!part(i,p,full));
        assert(l.n_filled==first);
        for(int step=0;step<500;step++){
            int i=int(rng()%layers);
            work.clear();
            std::vector<moe_cache_lru::fill> fills,cpu;
            size_t hit=0;
            int32_t ids[6];
            for(int & id:ids) id=int(rng()%experts);
            assert(l.plan(i,ids,6,1,6,0,[](size_t){return size_t(0);},fills,cpu,hit));
            for(auto f:fills) for(int p=0;p<3;p++) mem[f.slot][p]=3*l.make_key(i,f.expert)+p+1;
            check();
        }
        std::printf("DS31 cache PASS slots=%d prefill=%d decode=500\n",slots,first);
    }
}
