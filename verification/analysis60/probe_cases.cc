// Artificial per-committed-token cost units. No model or wall-clock observations.
#include "policy60.h"
#include <cassert>
#include <cstdio>
using namespace q4r56;
template<class Policy>
void run(const char *label,int count,int cheapest,bool pressure){
    Policy policy;
    int by[3]{}, first_df=-1;
    unsigned long long units=0;
    for(int i=0;i<count;++i){
        policy.begin(33,4096+i,false);
        auto ticket=policy.choose({true,true,3,3,4096,4096,!pressure});
        int owner=int(ticket.arm.owner);
        if(owner==2 && first_df<0) first_df=i+1;
        if(pressure) assert(owner!=2);
        // Hold acceptance fixed to isolate the policy's decision delay.
        unsigned cost=owner==cheapest?50:100;
        if(owner==2 && cheapest==2 && ticket.arm.width!=1) cost=90;
        ++by[owner];units+=cost;
        policy.observe(ticket,{ticket.arm.width,0,1,cost,0,true,true});
    }
    assert(by[0]+by[1]+by[2]==count);
    std::printf("%s,%d,%d,%d,%d,%d,%d,%d,%llu\n",label,count,cheapest,int(pressure),by[0],by[1],by[2],first_df,units);
}
int main(){
    std::puts("controller,cycles,cheapest,pressure,target,mtp,dflash,first_dflash,synthetic_units");
    for(int n:{64,512,2048}) for(int best:{0,1,2}) for(bool pressure:{false,true}){
        run<q4r56::Controller>("Test59",n,best,pressure);
        run<q4r60::Controller>("Test60",n,best,pressure);
    }
}
