// Simulate the gfx1151 instructions observed in Test23. In the first XOR
// step one operand arrives via a cross-lane shuffle after FP32 rounding.
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <random>

static uint16_t bits(float x) {
    _Float16 h=(_Float16)x;
    uint16_t b;
    std::memcpy(&b,&h,2);
    return b;
}

static float root(const float * x, bool fused) {
    float q[4];
    for (int j=0;j<4;++j) {
        float a[32];
        for (int i=0;i<32;++i) {
            float v=x[j*32+i];
            a[i]=v*v;
        }
        for (int k=16;k;k/=2) for(int i=0;i<k;++i) {
            float v=x[j*32+i];
            a[i]=fused && k==16 ? std::fma(v,v,a[i+k]) : a[i]+a[i+k];
        }
        q[j]=a[0];
    }
    const float sum=(q[0]+q[2])+(q[1]+q[3]);
    return 1.0f/std::sqrt(sum/128.0f+1.e-6f);
}
int main() {
    std::mt19937 g(1151);
    auto sample=[&](){return float((_Float16)(int(g()%65535)-32767))/16384.f;};
    float x[128];
    int scale_changes=0,half_changes=0;
    for(int b=0;b<31680;++b) {
        for(float &v:x) {
            v=0;
            for (int j=0;j<4;++j) v+=sample();
            v*=0.25f;
        }
        float ref=root(x,false),mix=root(x,true);
        if(ref!=mix)++scale_changes;
        for(int i=64;i<128;++i) {
            const auto a=bits(x[i]*ref),c=bits(x[i]*mix);
            if(a!=c && ++half_changes==1) std::printf("first block=%d channel=%d mean=%a ref=%a mix=%a half=%04x/%04x\n",b,i,x[i],ref,mix,unsigned(a),unsigned(c));
        }
    }
    std::printf("CPU witness blocks=31680 changed_scales=%d changed_unrotated_halves=%d\n",scale_changes,half_changes);
    return !half_changes;
}
