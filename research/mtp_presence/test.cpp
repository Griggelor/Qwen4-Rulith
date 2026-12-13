// Synthetic cases exercise the staged sampler functions. No weights or user prompts.
#include "q4r_presence.hpp"
#include <cstdint>
#include <cassert>
#include <cstdio>
#include <random>
#include <limits>
using llama_token = int32_t;
#define GGML_ASSERT(x) assert(x)
#include "sampler.inc"

int main() {
    using C=llama_token_data;
    std::vector<int> hist(64,101);
    hist[0]=1; hist[1]=1; hist[63]=2;
    std::array<C,10> out{};
    C input[]={{1,3,0},{2,2,0},{3,1.5f,0},{4,0,0}};
    auto adjust=[&](std::vector<int> prefix,size_t n=4){
        return q4r_presence::adjust(input,n,hist,prefix,out);
    };
    assert(adjust({}));
    assert(out[0].id==1 && out[0].logit==1.5f && out[1].id==3 && out[2].id==2);
    assert(adjust({3})); // evict 2, add 3
    assert(out[0].id==2 && out[0].logit==2 && out[2].id==3 && out[2].logit==0);
    assert(input[0].logit==3 && input[1].logit==2 && input[2].logit==1.5f);
    assert(!adjust({2,3}) && !adjust({},11) && !adjust({},1));
    hist.pop_back(); assert(!adjust({})); hist.push_back(4);
    input[1].id=1; assert(!adjust({})); input[1].id=2;
    input[1].logit=4; assert(!adjust({}));
    input[1].logit=std::numeric_limits<float>::quiet_NaN(); assert(!adjust({}));
    input[1].logit=2;
    assert(adjust({}));
    llama_token_data_array candidates{out.data(),4,-1,true};
    std::mt19937 draft(458), verify(1979);
    std::vector<C> q;
    std::vector<double> w;
    // Include a target-only token, almost disjoint support and a mixed distribution.
    C target[]={{1,0,.1f},{2,0,.2f},{3,0,.3f},{9,0,.4f}};
    llama_token_data_array p{target,4,-1,true};
    for (int scenario=0;scenario<3;++scenario) {
        if (scenario==1) {
            target[0].p=target[1].p=target[2].p=0;
            target[3].p=1;
        }
        if (scenario==2) {
            target[0].p=.8f; target[1].p=.2f; target[3].p=0;
        }
        constexpr int N=200000;
        int counts[4]={};
        for (int j=0;j<N;++j) {
            const int token=common_sampler_spec_draw_q(&candidates,.6f,20,.95f,0,1,draft,q);
            assert(spec_q_of(q,token)>0 && q[0].id==2 && q[0].logit==2);
            bool stop=false;
            auto idx=spec_select(p,&q,token,verify,w,&stop);
            assert(idx<4);
            ++counts[idx];
        }
        for (int i=0;i<4;++i) {
            const double tolerance=target[i].p==0 || target[i].p==1 ? 0 : .006;
            assert(std::fabs(double(counts[i])/N-target[i].p)<=tolerance);
        }
    }
    std::puts("PASS proposal guards, ties, eviction, 600000 synthetic draws through staged spec_select");
}
