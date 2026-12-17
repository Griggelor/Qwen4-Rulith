// Hot-cache host cost of one full fit update on synthetic 20 x 10 rows.
// Build with the staged sampler.inc on the include path. Not model inference.
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <random>
#include <chrono>
#include <cassert>
using llama_token=int32_t;
#define GGML_ASSERT assert
#include "sampler.inc"
#include "../test30_rate/fit.inc"
int main(){
    std::vector<llama_token_data> q(10),p(20);
    for(int i=0;i<20;i++) p[i]={19-i,0,.05f};
    for(int i=0;i<10;i++) q[i]={i,-i*.18f,0};
    llama_token_data_array target{p.data(),20,-1,true};
    using clock=std::chrono::steady_clock;
    double us[9];
    q4r_fit30 f;
    for(double & x:us){
        auto start=clock::now();
        for(int i=0;i<120000;i++){
            q[1].logit=-.17f-.001f*(i%11);
            f.observe(i%3,target,q,.60f);
        }
        x=std::chrono::duration<double,std::micro>(clock::now()-start).count()/120000;
    }
    std::sort(us,us+9);
    assert(f.pos[1].count==360000);
    std::printf("20 x 10 synthetic full-fit us/row median %.4f range %.4f-%.4f delta %.6f\n",
                us[4],us[0],us[8],f.pos[1].gain[f.pos[1].best]);
}
