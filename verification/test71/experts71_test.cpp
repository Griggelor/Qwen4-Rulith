// Build via experts71_test.py. The runner includes the generated device and host snippets.
#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <random>
#include <vector>

#define RDNA3_5
#define AMD_WMMA_AVAILABLE
#define __device__
#define __forceinline__ inline
static inline float __fmul_rn(float a,float b) {
    volatile float rounded=a*b;
    return rounded;
}
#include "policy.inc"

constexpr int GGML_CUDA_CC_OFFSET_AMD=0x10000;
constexpr int target=GGML_CUDA_CC_OFFSET_AMD+0x1151;
struct plan { bool enabled; int base,up,down; };
static int interval;
static void q4r70_interval(int n) { interval=n; }
static plan select_plan(int ne12,bool pack69=true,bool pair54=true,int cc=target) {
    const int grid54=(ne12*10+63)/64;
    const bool check67=true;
#include "gate.inc"
#include "report.inc"
    assert(interval==(pack71 ? 12 : 3));
    return {pack71,grid54,up_grid71,down_grid71};
}

static void test_grids(bool enabled,bool thorough) {
    std::array<int,2> max_groups{};
    for(int n=17;n<=4096;++n) {
        const auto p=select_plan(n);
        assert(p.enabled==enabled);
        assert(p.up==(enabled ? std::min(p.base,48) : p.base));
        assert(p.down==(enabled ? std::min(p.base,96) : p.base));
        for(auto q:{select_plan(n,false),select_plan(n,true,false),select_plan(n,true,true,target-1)})
            assert(!q.enabled && q.base==q.up && q.base==q.down);
        if(!thorough) continue;
        const int cap=std::min(n*10,p.base+511);
        for(int step:{p.up,p.down}) {
            for(int count:{0,1,step-1,step,step+1,2*step,2*step+1,std::min(512,cap),cap-1,cap}) {
                std::vector<int> seen(count);
                int active=0,transitions=0;
                for(int y=0;y<step;++y) {
                    active+=y<count;
                    for(int i=y;i<count;i+=step) {
                        ++seen[i];
                        if(i+step<count) ++transitions;
                    }
                }
                assert(active+transitions==count);
                for(int c:seen) assert(c==1);
            }
        }
        max_groups={2*38*p.base,2*(32*p.up+6*p.down)};
        if(n==2048) assert(max_groups[0]==24320 && max_groups[1]==4224);
    }
    if(thorough) {
        assert(max_groups[0]==48640 && max_groups[1]==4224);
        puts("PASS71 P2 independent W1/W2 grid strides for 4080 sizes and uneven/empty queues");
    }
}

// Deliberately keep the original store to FP32 before the scale pass.
static float old_act(float x) {
    const float positive=fmaxf(tanhf(x*(1.0f/16.0f))*16.0f,0.0f);
    volatile float out=positive*positive;
    return out;
}
static bool same(float a,float b) {
    return std::bit_cast<uint32_t>(a)==std::bit_cast<uint32_t>(b);
}
struct block_q8_1_mmq {float d4[4]; signed char qs[128];};
static_assert(sizeof(block_q8_1_mmq)==144);
static block_q8_1_mmq reference(const float * x) {
    block_q8_1_mmq result{};
    for(int g=0;g<4;++g) {
        float a[32],peak=0;
        for(int k=0;k<32;++k) {
            a[k]=old_act(x[g*32+k]);
            peak=fmaxf(peak,a[k]);
        }
        const float inv=peak==0 ? 0.f : 127.f/peak;
        result.d4[g]=peak==0 ? 0.f : 1.f/inv;
        for(int k=0;k<32;++k) result.qs[g*32+k]=static_cast<signed char>(roundf(a[k]*inv));
    }
    return result;
}
static void test_activation() {
    using f=std::numeric_limits<float>;
    for(float a:{0.f,-0.f,-16.f,16.f,1.f,-1.f,f::denorm_min(),f::min(),f::max(),-f::max(),
                 f::quiet_NaN(),f::infinity(),-f::infinity()}) assert(same(old_act(a),q4r71_positive_square(a)));
    std::mt19937 rnd(0x71);
    for(int i=0;i<8192;++i) {
        float x[128],a[128],m[32];
        for(int k=0;k<128;++k) {
            x[k]=float(int(rnd()%20001)-10000)/(i%2 ? 257.f : 127e6f);
            if(i%8==0) x[k]=-fabsf(x[k]);
            if(i%8==1) x[k]=i%16==1 ? +0.f : -0.f;
            a[k]=q4r71_positive_square(x[k]);
            assert(same(old_act(x[k]),a[k]));
        }
        const auto expected=reference(x);
        for(int lane=0;lane<32;++lane) {
            const float * v=a+lane*4;
            m[lane]=fmaxf(fmaxf(v[0],v[1]),fmaxf(v[2],v[3]));
        }
        for(int mask:{4,2,1}) {
            float tmp[32];
            for(int lane=0;lane<32;++lane) tmp[lane]=fmaxf(m[lane],m[lane^mask]);
            std::copy_n(tmp,32,m);
        }
        for(int lane=0;lane<32;++lane) {
            const float inv=m[lane]==0 ? 0.f : 127.f/m[lane];
            assert(same(expected.d4[lane/8],m[lane]==0 ? 0.f : 1.f/inv));
            for(int k=lane*4;k<lane*4+4;++k) assert(expected.qs[k]==roundf(a[k]*inv));
        }
    }
    puts("PASS71 P2 1048576 FP32 activations, 32768 D4 scales and quantized bytes");
}

#ifdef REPLAY
#include "experts71_replay.inc"
#endif
int main(int argc,char ** argv) {
    assert(argc==3);
    const bool thorough=std::atoi(argv[2]);
    test_grids(std::atoi(argv[1]),thorough);
    if(thorough) {
        test_activation();
#ifdef REPLAY
        replay();
#endif
    }
}
