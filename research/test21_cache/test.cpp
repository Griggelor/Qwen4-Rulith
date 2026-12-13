#include "q4r_rank_cache.hpp"
#include <cassert>
#include <cstdio>
#include <set>
#include <random>
using q4r_rank_cache::Plan;
int main() {
    Plan p;
    constexpr int n=32768,kv=4*n;
    std::vector<int32_t> c(kv),r(kv);
    for(int i=0;i<kv;++i) c[i]=i;
    auto run=[&](bool full,int count,bool ok=true) {
        p.begin(true);p.writes={kv-3,kv-2,kv-1};p.cells=c;p.pos=r;
        assert(p.plan(n,kv) && p.full==full && p.dirty==count);
        if (!full) {
            assert(std::set<int32_t>(p.dest.begin(),p.dest.end()).size()==8);
            for(int i=0;i<8;i++) for(int j=0;j<4;j++) {
                assert(p.dc[4*i+j]==c[4*p.dest[i]+j]);
                assert(p.dp[j*8+i]==r[j*n+p.dest[i]]);
            }
        }
        p.submitted=true;assert(p.commit(ok)==ok);
    };
    run(true,n); run(false,1);
    std::swap(c[12],c[13]); run(false,2);
    for(int a=0;a<4;a++){r[a*n+21]++; run(false,2);}
    for(int i=0;i<7;i++) r[i]++;
    run(false,8);
    for(int i=0;i<8;i++) r[i]++;
    run(true,n);run(false,1,false);run(true,n);
    p.begin(true);p.begin(true);assert(!p.valid);p.invalidate();
    run(true,n);p.begin(false);run(true,n);
    p.begin(true);p.cells=c;p.pos=r;p.writes={0,0,1};assert(!p.plan(n,kv));
    p.writes={1,2,kv};assert(!p.plan(n,kv));p.invalidate();
    // Independently model physical raw writes, padding and reordered blocks.
    std::mt19937 rng(458);
    std::vector<int> version(kv), saved(kv), rotated(kv);
    for(int t=0;t<400;++t) {
        p.begin(true);p.cells=c;p.pos=r;
        int w=rng()%(kv-3);
        p.writes={w,w+1,w+2};
        for(auto id:p.writes) ++version[id];
        if(t%3==0) std::swap(p.cells[rng()%kv],p.cells[rng()%kv]);
        if(t%7==0) p.pos[rng()%kv]++;
        if(t%19==0) std::fill(p.cells.end()-128,p.cells.end(),0);
        assert(p.plan(n,kv));
        for(int i=0;i<(p.full?n:8);i++) {
            int b=p.full?i:p.dest[i];
            for(int j=0;j<4;j++){
                saved[4*b+j]=version[p.cells[4*b+j]];
                rotated[j*n+b]=p.pos[j*n+b];
            }
        }
        for(int i=0;i<kv;i++){assert(saved[i]==version[p.cells[i]]);assert(rotated[i]==p.pos[i]);}
        p.submitted=true;assert(p.commit(true));
    }
    std::puts("Q4R_RANK_PLAN PASS 400 randomized rounds, host only");
}
