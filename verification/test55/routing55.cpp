#include "tools/server/realtime45.h"
#include <cassert>
#include <vector>
#include <string>
using namespace q4r45;

struct base {
    struct { int chain_hits=0, pending_at=0; } copy42;
    int candidate[7]{11,12,13,14,15,16,17}; int width=1;
    int result=0; bool chain=false;
    template<class H> int find(const H &,int,int) { if(chain) ++copy42.chain_hits; return result; }
};
struct chat {
    int which=1; int resets=0;
    template<class H,class V> int fallback(const H &,int,int,double,int,bool,V) { return 0; }
    base & active(base & b) { return b; }
    void begin() { ++resets; }
};
int main() {
    q4r55::policy p;
    // Insufficient evidence must retain old decisions, including after ten rounds.
    for(int i=0;i<10;++i) p.record(arm::counter,2,2,0,1,2000);
    assert(p.use(arm::counter,2,1.0,false,true));
    for(int i=0;i<6;++i) p.record(arm::counter,2,2,0,1,2000);
    assert(!p.use(arm::counter,2,1.0,false,true));
    bool probed=false;
    for(int i=0;i<32;++i) probed |= p.use(arm::counter,2,1.0,false,true);
    assert(probed);
    // Confirmed exact continuation overrides the earlier cost veto.
    assert(p.use(arm::exact,3,1.0,true,false));
    assert(!p.use(arm::exact,3,1.0,false,false));
    q4r55::policy d;
    for(int i=0;i<16;++i) { d.record(arm::exact,3,3,3,4,4000); d.record(arm::exact,2,2,2,3,1500); }
    assert(d.depth(arm::exact,3)==2);
    assert(d.depth(arm::exact,1)==1);
    realtime r; base b; chat c; std::vector<int> h(20,1);
    int64_t t=10; auto clock=[&](){return t++;};
    auto valid=[](int x){return x>=0 && x<100;}; auto digit=[](int){return -1;}; auto text=[](int){return "x";};
    r.dictionary=true; r.enabled55=true; r.model=arm::mtp; b.result=3; b.chain=true;
    assert(r.begin55(3,3,h,1,valid,digit,text,b,c,clock)==3);
    assert(r.copy() && r.copies[0]==11 && r.hits55[3]==1 && r.selected55[3]==1);
    r.finish(3,2,3,100);
    assert(r.offered_pos55[3][2]==1 && r.kept_pos55[3][1]==1 && r.kept_pos55[3][2]==0);
    // A shadow hit is counted but never submitted.
    r.shadow=true; b.chain=true;
    r.begin55(3,3,h,1,valid,digit,text,b,c,clock);
    assert(!r.copy() && r.hits55[3]==2 && r.selected55[3]==1);
    r.shadow=false;
    // An invalid token or zero capacity never initiates a search.
    r.begin55(3,0,h,1,valid,digit,text,b,c,clock);
    r.begin55(3,3,h,-1,valid,digit,text,b,c,clock);
    assert(r.searches==2);
    // Explicit match ranking veto remains authoritative for the new route.
    r.rank49=true;
    r.begin55(3,3,h,1,valid,digit,text,b,c,clock,false,
        +[](base &,int,double,int){return 0;});
    assert(!r.copy() && r.declined49==1);
    r.rank49=false;
    // Disabled dictionary remains on model/AR path and does not search.
    r.dictionary=false; b.result=3;
    r.begin55(3,3,h,1,valid,digit,text,b,c,clock);
    assert(!r.copy() && r.searches==3);
    // No false counter proposal for negative or multi-token spellings: target
    // verification still decides any proposal the existing finder can produce.
    advanced a;
    std::vector<int> seq={1,99,2};
    auto token=[&](int i){return seq[i];};
    auto digits=[](int x){return x>=0 && x<=9?x:-1;};
    auto q=a.find(int(seq.size()),3,token,digits);
    assert(q.count==0); // next digit was not observed
    seq={3,99,1,99,2};
    q=a.find(int(seq.size()),3,token,digits);
    assert(q.source==2 && q.count==2 && q.ids[0]==99 && q.ids[1]==3);
    // A fixed-width 09 -> 10 transition preserves the width.
    seq={1,0,99,0,8,99,0,9};
    q=a.find(int(seq.size()),3,token,digits);
    assert(q.source==2 && q.count==3 && q.ids[0]==99 && q.ids[1]==1 && q.ids[2]==0);
    // New counter supports signed and arbitrary constant steps, using only
    // observed pieces; token boundaries may cover several decimal digits.
    const std::vector<std::string> vocab={"-","1","3","5",","," ","|","10","12","14","2","0","+","8","9"};
    auto piece=[&](int id){return vocab.at(size_t(id)).c_str();};
    q4r55::counter counter;
    auto run=[&](std::vector<int> input,const std::string & expected) {
        auto get=[&](int i){return input[size_t(i)];};
        auto result=counter.find(int(input.size()),7,get,piece);
        assert(result.source==2 && result.count>0);
        std::string got; for(int i=0;i<result.count;++i) got+=piece(result.ids[i]);
        assert(got==expected);
    };
    run({3,6,0,1,4,5,0,2},", -5"); // -1, -3 -> -5
    run({2,6,0,1,4,5,1},", 3"); // -1, 1 -> 3
    run({9,6,7,4,8},",14"); // atomic 10,12 -> 14
    run({0,3,6,2,4,1},",-1"); // 3,1 -> -1
    run({3,6,1,4,2},",5"); // positive step 2
    run({1,11,6,11,13,4,11,14},",10"); // 08,09 -> 10
    run({3,6,12,1,4,12,2},",+5"); // explicit positive sign
    run({9,6,7,5,8}," 14"); // spaces without punctuation
    // Descending negative numbers are not misidentified as positive counters.
    seq={88,1,99,88,2}; q=a.find(int(seq.size()),3,token,digits);
    assert(q.source!=2);
    // Adjacent digits without a separator, and atomic multi-digit tokens, do
    // not satisfy the existing decimal grammar.
    seq={1,2,3}; q=a.find(int(seq.size()),3,token,digits); assert(q.source!=2);
    seq={110,99,111}; q=a.find(int(seq.size()),3,token,digits); assert(q.source!=2);
    // x, inserted-token, y, z can supply z after a later x, y.
    seq={1,88,2,3,77,1,2}; q=a.find(int(seq.size()),3,token,digits);
    assert(q.source==1 && q.count>0 && q.ids[0]==3);
}
