// Response of the two staged controllers to changes inside one request.
// Inputs are synthetic except for aggregate per-width times and hit counts.
// Never treat these results as hardware measurements or counterfactual logs.
#include <cassert>
#include <cstdio>
#include <random>
#include "muse39.h"
#include "draft42.h"

constexpr int runs=2000;
constexpr int phases[]={0,128,160,256,384};
constexpr int periods=4;
constexpr double costs[]={0,22987620./240,74723810./774,108557476./1076};
constexpr double hits[4][3]={{},{141./240},{398./774,214./774},{702./1076,506./1076,398./1076}};
constexpr double original=1606./3228;
struct Stats {
    long long n[4]{},tok=0, offered=0, kept=0;
    double us=0;
    void add(int d,int emitted){
        ++n[d];
        tok+=emitted;
        us+=costs[d];
        if(d==3){offered+=d; kept+=emitted-1;}
    }
    void show() const {
        const double count=n[1]+n[2]+n[3];
        assert(count>0 && us>0 && count+kept<=tok);
        std::printf(" %.2f/%.2f/%.2f %.3f %.3f",100*n[1]/count,100*n[2]/count,100*n[3]/count,
                    1e6*tok/us,100.*kept/offered);
    }
};
static void test(double rate) {
    Stats all[2][periods];
    // Identical indexed uniforms for both controllers. Draw a confirmed prefix
    // using observed marginal survival probabilities, including position 3.
    // After 128 rounds only depth 3 changes. Scale all three probabilities alike.
    for (int seed=0;seed<runs;seed++) {
        std::mt19937 rng(910000+seed);
        muse42_switch policy[2];
        for(int i=0;i<2;i++) {
            policy[i].enabled=i==1;
            policy[i].reset(seed,0,true,false);
        }
        for(int p=0;p<periods;p++) for(int step=phases[p];step<phases[p+1];step++) {
            const double u=rng()/4294967296.;
            for(int i=0;i<2;i++) {
                const int d=policy[i].choose(1,3);
                assert(d>=1 && d<=3);
                const double factor=(d==3 && p>0) ? rate/original : 1.;
                int keep=0;
                for(int j=0;j<d;j++) keep+=u<hits[d][j]*factor;
                policy[i].observe(d,1+keep,costs[d]);
                all[i][p].add(d,1+keep);
            }
        }
    }
    std::printf("target3=%.3f%%, 1/2/3 %% | modeled token/s | realized 3 %%\n",100*rate);
    for(int p=0;p<periods;p++) {
        std::printf("rounds %d..%d  old",phases[p]+1,phases[p+1]);
        all[0][p].show();
        std::printf("  new");
        all[1][p].show();
        std::puts("");
    }
}
int main(){
    for(double target : {original,0.30,0.25,0.15}) test(target);
}
