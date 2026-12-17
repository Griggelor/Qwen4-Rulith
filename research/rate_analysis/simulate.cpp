// Compile against the Test30 harness prefix, including the staged controller.
// Input per request: rounds, cumulative prefix hit counts, time of the widest pass (us).
#include "harness.inc"
#include <iostream>
#include <iomanip>
struct Result {
    long long tokens=0;
    double us=0;
    double rate() const { return 1e6*double(tokens)/us; }
};
int main(int argc,char **argv){
    if(argc!=3) return 2;
    const int top=std::atoi(argv[1]);
    const double ratio=std::atof(argv[2]);
    assert((top==2 || top==3) && ratio>.5 && ratio<1.);
    Result sum[5];
    std::mt19937 rng(4819);
    int rounds;
    while(std::cin>>rounds){
        int hits[4]{};
        for(int d=1;d<=top;d++) std::cin>>hits[d];
        double wide;
        std::cin>>wide;
        assert(std::cin && wide>0);
        // Equal absolute marginal time per position. No shape switch penalty.
        double cost[4]{};
        for(int d=1;d<=top;d++) cost[d]=wide*(1.-(top-d)*(1.-ratio));
        for(int rep=0;rep<1000;rep++){
            Simulation sims[2];
            sims[0].slots[0].enabled30=false;
            for(int step=0;step<rounds;step++){
                int k=std::uniform_int_distribution<int>(0,rounds-1)(rng);
                int accepted=0;
                for(int d=1;d<=top;d++) accepted+=(k<hits[d]);
                auto record=[&](int i,int d){
                    sum[i].tokens+=1+std::min(d,accepted);
                    sum[i].us+=cost[d];
                };
                for(int d=1;d<=top;d++) record(d+1,d);
                for(int i=0;i<2;++i){
                    auto &s=sims[i];
                    s.spec_adapt_tick();
                    s.q4r_single_reset(s.slots[0]);
                    int d=s.spec_adapt_choose(1,top,top);
                    s.spec_adapt.t_gen_rows=d+1;
                    s.spec_adapt.t_pure=true;
                    s.slots[0].stats.n_gen+=1+std::min(d,accepted);
                    s.clock_us+=std::llround(cost[d]);
                    s.spec_adapt_done();
                    record(i,d);
                }
            }
        }
    }
    std::cout<<std::fixed<<std::setprecision(3)<<top<<" "<<ratio;
    for(int i=0;i<=top+1;++i) std::cout<<" "<<sum[i].rate();
    std::cout<<std::endl;
}
