#include "epilogue.hpp"
#include <cstdio>
#include <cstring>
#include <limits>
#include <random>
#include <vector>
#include <stdexcept>
using namespace q4r;
static void check(float x,float y){
    if(std::isnan(x)&&std::isnan(y))return;
    if(std::memcmp(&x,&y,4)!=0)throw std::runtime_error("finite/inf/zero mismatch");
}
int main(){
    std::mt19937 rng(1151);std::uniform_real_distribution<float>d(-8,8);
    int64_t hc_count=0,gdn_count=0;
    for(int q=1;q<=8;++q)for(int e:{2048,2560}){
        std::vector<float> res(q*4*e),moe(q*e),shared(q*e),gate(q),inj(q*4),mix(q*e),weights(q*4);
        for(auto*p:{&res,&moe,&shared,&gate,&inj})for(auto&v:*p)v=d(rng);
        gate[0]=-0.0f;inj[0]=0.0f;moe[0]=-0.0f;shared[0]=-0.0f;
        for(int t=0;t<q;++t){
            const float s=1.0f/(1.0f+expf(-gate[t]));
            for(int j=0;j<e;++j){float v=shared[t*e+j]*s;mix[t*e+j]=moe[t*e+j]+v;}
            for(int c=0;c<4;++c){float a=0.25f*inj[t*4+c]+0.0f;float b=1.0f/(1.0f+expf(-a));weights[t*4+c]=2.0f*b+0.0f;}
        }
        for(int t=0;t<q;++t)for(int j=0;j<e;++j){
            float v=block_out(moe[t*e+j],shared[t*e+j],gate[t]);
            for(int c=0;c<4;++c){
                auto i=(t*4+c)*e+j;float staged=res[i]+mix[t*e+j]*weights[t*4+c];
                check(staged,combine(res[i],v,inject_weight(inj[t*4+c])));++hc_count;
            }
        }
    }
    const float inf=std::numeric_limits<float>::infinity(),nan=std::numeric_limits<float>::quiet_NaN();
    std::vector<float> special={-inf,-100.f,-20.f,-0.f,0.f,20.f,std::nextafter(20.f,inf),100.f,inf,nan};
    for(int q=1;q<=8;++q)for(int h:{32,48,64})for(int padding:{0,7}){
        const int stride=2*h+padding;
        std::vector<float> merged(q*stride,1234.f),dt(h),a(h);
        for(auto&v:dt)v=d(rng);
        for(auto&v:a)v=-std::abs(d(rng));
        for(int t=0;t<q;++t)for(int j=0;j<2*h;++j)merged[t*stride+j]=j<int(special.size())?special[j]:d(rng);
        for(int t=0;t<q;++t)for(int j=0;j<h;++j){
            float beta=merged[t*stride+j],alpha=merged[t*stride+h+j];
            float b=1.0f/(1.0f+expf(-beta));
            float biased=alpha+dt[j];
            float sp=biased>20.f?biased:logf(1.f+expf(biased));
            auto g=merged_gate(beta,alpha,dt[j],a[j]);
            check(b,g.beta);check(sp*a[j],g.decay);gdn_count+=2;
        }
    }
    std::printf("Q4R_HC_GDN_HOST hc_values=%lld gdn_values=%lld PASS physical_gpu=NOT_RUN\n",(long long)hc_count,(long long)gdn_count);
}
