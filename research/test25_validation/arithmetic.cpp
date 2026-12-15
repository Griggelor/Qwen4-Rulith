// Host-only arithmetic check. Include the literal device function extracted
// from hip.inc, then replay each wave twice. Collect all lane inputs to the
// shuffles on pass zero. Supply the reduced values to every lane on pass one.
// This cannot check HIP intrinsics, FP contraction on device or stream ordering.
#include <cmath>
#include <random>
#include <vector>
#include <cstring>
#include <cassert>
#include <cstdio>
#define __global__
using half=_Float16;
static inline half __float2half(float f){return (half)f;}
static inline float __half2float(half h){return (float)h;}
#define rsqrtf q4r_host_rsqrtf
static inline float q4r_host_rsqrtf(float f){return 1.f/sqrtf(f);}
static struct {int x;} blockIdx,threadIdx;
static int pass,index_q;
static float vals[4][32],sumq[4];
template<int W> float warp_reduce_sum(float t){
    assert(W==32);
    if (!pass) vals[index_q][threadIdx.x%32]=t;
    return sumq[index_q++];
}
#define __device__
#define __forceinline__ inline
struct int4 { int x,y,z,w; };
struct float2 { float x,y; };
static int4 make_int4(int a,int b,int c,int d){return {a,b,c,d};}
static float2 make_float2(float a,float b){return {a,b};}
static unsigned collected,mask;
static bool collect;
static unsigned __ballot(int changed){
    if(collect){
        if(changed) collected|=1u<<(threadIdx.x%32);
        return 0;
    }
    return mask;
}
#include "host_kernel.inc"
static q4r_angles24 table;
static void reduce_ref(float* a){
    for(int k=16;k;k/=2){
        float old[32];
        memcpy(old,a,sizeof(old));
        for(int i=0;i<32;i++)a[i]=old[i]+old[i^k];
    }
}
int main(){
    std::mt19937 gen(1151);
    std::uniform_real_distribution<float> d(-2.2,2.2);
    const float freq=powf(1e7f,-2.f/64.f),eps=1e-6f;
    float w[128];for(auto& x:w)x=d(gen);
    for(int n:{8192,31680,35553,65536}){
        std::vector<half> raw(4*128*n),out(128*n);
        std::vector<int> ids(4*n),pos(4*n);
        for(auto& a:raw)a=(half)d(gen);
        for(auto& a:pos)a=gen()%262144;
        for(auto& a:ids)a=gen()%(4*n);
        auto update=[&](int origin) {
            blockIdx.x=origin/128;
            collected=mask=0;
            for(int step=0;step<2;step++){
                collect=step==0;
                for(int t=0;t<32;t++){
                    threadIdx.x=origin%128+t;
                    q4r_update25(&table,pos.data(),n,freq);
                }
                mask=collected;
            }
            return collected;
        };
        for(int base=0;base<n;base+=32){
            update(base);
            assert(!update(base));
            const int last=std::min(31,n-1-base);
            for (int axis=0;axis<3;++axis){
                auto& v=pos[axis*n+base+last];
                ++v;
                assert(update(base)==(1u<<last));
                assert(!update(base));
                --v;
                assert(update(base)==(1u<<last));
            }
        }
        for(int b=0;b<n;b++){
            // Materialize all intermediates. Reduce eight 32-lane groups including padding.
            float mean[128],x[128],tmp[256]={},sum[32]={};half want[128];
            for(int c=0;c<128;c++){
                float s=(float)raw[ids[4*b]*128+c];
                for(int r=1;r<4;r++)s+=(float)raw[ids[4*b+r]*128+c];
                mean[c]=s*.25f+0.f;
                tmp[c]=mean[c]*mean[c];
            }
            for(int j=0;j<8;j++){reduce_ref(tmp+j*32);sum[j]=tmp[32*j];}
            reduce_ref(sum);
            float scale=rsqrtf(sum[0]/128.f+eps);
            for(int c=0;c<128;c++){x[c]=scale*mean[c]*w[c];want[c]=(half)x[c];}
            for(int c=0;c<64;c+=2){
                int j=c/2;
                int axis=(j%3==1 && j<33)?1:(j%3==2 && j<30)?2:(j%3==0 && j<33)?0:3;
                float theta=pos[axis*n+b]*powf(freq,c/2.0f);
                want[j]=(half)std::fma(x[j],cosf(theta),-x[j+32]*sinf(theta));
                want[j+32]=(half)std::fma(x[j+32],cosf(theta),x[j]*sinf(theta));
            }
            // Replay the fused kernel and compare the final 128 half values.
            blockIdx.x=b/4;
            for(pass=0;pass<2;pass++){
                for(int t=0;t<32;t++){
                    threadIdx.x=32*(b%4)+t;index_q=0;
                    q4r_verify25(raw.data(),ids.data(),w,&table,out.data(),n,eps);
                    assert(index_q==4);
                }
                if (!pass)for(int j=0;j<4;j++){reduce_ref(vals[j]);sumq[j]=vals[j][0];}
            }
            if (memcmp(want,out.data()+b*128,sizeof(want))) {printf("mismatch n=%d b=%d\n",n,b);return 1;}
        }
        printf("PASS emulated blocks=%d values=%d\n",n,n*128);
    }
}
