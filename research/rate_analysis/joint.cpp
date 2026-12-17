// Compare joint pair frequencies for a toy Markov target sampled via 1-3 step
// proposals, rejection, bonus tokens and live scale changes. No model or logs.
#include <cstdint>
#include <cassert>
#include <cmath>
#include <vector>
#include <algorithm>
#include <random>
#include <cstdio>
using llama_token=int32_t;
#define GGML_ASSERT assert
#include "sampler.inc"
#include "../test30_rate/fit.inc"
int main(){
    using C=llama_token_data;
    std::mt19937 draft(765), verify(869);
    std::vector<double> w;
    unsigned pairs[4][4]{}, total[4]{};
    // Relative offsets 0,1,2,3. Offset 3 is never in the proposal support.
    float p[4]={.51f,.27f,.15f,.07f};
    q4r_fit30 fit;
    int prev=0, selected[3]{}, reached[3]{};
    for(int step=0;step<300000;step++){
        int depth=step%3+1;
        std::vector<C> q[3];
        int x[3], prefix=prev;
        for(int i=0;i<depth;i++){
            // Alternate overconfident and underconfident phases. Scale can
            // only be fitted to verified rows, never unvisited draft suffixes.
            float gap=(step/2500)%2 ? 1.65f : .07f;
            C c[]={{prefix,0,0},{(prefix+1)%4,-gap,0},{(prefix+2)%4,-gap*2,0}};
            llama_token_data_array a{c,3,-1,true};
            selected[i]+=fit.pos[i].scale!=1.f;
            prefix=x[i]=common_sampler_spec_draw_q(&a,.60f,20,.95f,0.f,fit.pos[i].scale,draft,q[i]);
        }
        for(int i=0;i<=depth;i++){
            C target[4];
            for(int j=0;j<4;j++) target[j]={(prev+j)%4,0,p[j]};
            llama_token_data_array a{target,4,-1,true};
            if(i<depth){
                reached[i]++;
                fit.observe(i,a,q[i],.60f);
            }
            bool stop;
            auto j=spec_select(a,i<depth?&q[i]:nullptr,i<depth?x[i]:-1,verify,w,&stop);
            pairs[prev][j]++;
            total[prev]++;
            prev=target[j].id;
            if(stop) break;
        }
    }
    double max_err=0.;
    for(int prev_id=0;prev_id<4;prev_id++) {
        assert(total[prev_id]>100000);
        for(int j=0;j<4;j++) max_err=std::max(max_err,std::abs(double(pairs[prev_id][j])/total[prev_id]-p[j]));
    }
    assert(max_err<.006);
    for(int i=0;i<3;i++) assert(selected[i]>10000 && fit.pos[i].count==reached[i]);
    std::printf("PASS 300000 rounds, emitted=%u, reached=%d,%d,%d, non-unit=%d,%d,%d, max conditional error=%.6f\n",
        total[0]+total[1]+total[2]+total[3],reached[0],reached[1],reached[2],selected[0],selected[1],selected[2],max_err);
}
