// A deliberately synthetic traffic sensitivity study. No model or SSD benchmark.
// 40 x 384 equally sized experts, top 6, 20 decoder layers with a 140-row tail.
// Replace route law, tail and effective pass sizes when a device trace is available.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
#include <cstdint>
#include <cassert>
#define GGML_ASSERT assert
#define GGML_ABORT(x) std::abort()
#include "lru.inc"
#include "../test31_ds/seed.inc"
constexpr int N=32768, E=384;
using Row=std::array<int,6>;
int main(){
    for (int skew:{0,1}){
        std::mt19937 rng(31);
        std::vector<Row> routes(N);
        for(auto & row:routes){
            for(int j=0;j<6;){
                // Stress two extremes. Eighty percent of picks in the hot quarter or fully uniform.
                int e=(skew && rng()%5!=0) ? rng()%(E/4) : rng()%E;
                if(std::find(row.begin(),row.begin()+j,e)==row.begin()+j)row[j++]=e;
            }
        }
        for(const auto cfg:{std::array<int,3>{2048,2048,0},{2048,2048,1},{8192,8192,1},{16384,8192,1}}) {
            int logical=cfg[0], physical=cfg[1];
            long long misses=0,reused=0;
            for(int kind=0;kind<2;kind++) {
                // One representative layer from each half, repeated with identical routes.
                int capacity=cfg[2] ? (physical==2048?181:157) : 0;
                moe_cache_lru l;
                l.init(1,E,capacity);
                std::vector<int32_t> slots(E,l.empty);
                l.slot_map[0]=slots.data();
                for(int start=0;start<N;start+=physical){
                    int end=start+physical;
                    int first=kind?std::max(start,((start/logical)+1)*logical-140):start;
                    if(first>=end)continue;
                    std::vector<int> hits(E);
                    for(int t=first;t<end;t++)for(int e:routes[t])hits[e]++;
                    for(int e=0;e<E;e++)if(hits[e]){
                        if(slots[e]<l.n_slots)reused+=20;else misses+=20;
                    }
                    if(capacity){
                        q4r_seed31 q;
                        for(int ip:{0,1,2})if(q.prepare(l,0,1,ip,hits))
                            q.stage(l,0,ip,[](int,int,int){return true;});
                    }
                }
            }
            const double mib_row=178.*1024*misses/(40*E*N);
            std::printf("skew=%d b=%d ub=%d seed=%d misses=%lld reused=%lld MiB/row=%.2f required GiB/s @ 500=%.2f\n",
                        skew,logical,physical,cfg[2],misses,reused,mib_row,mib_row*500/1024);
        }
    }
}
