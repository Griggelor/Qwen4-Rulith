// Standalone FP32 check for a *proposed* rectangular Nano recurrence.
// One head, post-convolution inputs. No WMMA, LoRA, snapshots, or engine calls.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>

constexpr int D=128, V=64, R=3;
using key=std::array<float,D>;
using val=std::array<float,V>;
using state=std::array<key,V>;
using square=std::array<key,D>;
struct token {
    key q, k[R];
    val v[R];
    float decay, beta[R];
};

static float dot(const key &a,const key &b) {
    float x=0;
    for (int i=0;i<D;++i) x=std::fma(a[i],b[i],x);
    return x;
}

static std::vector<val> padded(const std::vector<token> &in, square &s) {
    std::vector<key> out(in.size()*R);
    for (size_t r=0;r<out.size();++r) {
        const auto &x=in[r/R];
        const int j=int(r%R);
        const float g=j==0?x.decay:1.f;
        const key q=j==R-1?x.q:key{};
        for (int c=0;c<D;++c) {
            float v=c<V?x.v[j][c]:0.f;
            const float delta=std::fma(-g,dot(s[c],x.k[j]),v)*x.beta[j];
            for (int i=0;i<D;++i)
                s[c][i]=std::fma(g,s[c][i],x.k[j][i]*delta);
            out[r][c]=dot(s[c],q)/std::sqrt(float(D));
        }
    }
    std::vector<val> selected(in.size());
    for (size_t t=0;t<in.size();++t)
        std::copy_n(out[R*t+R-1].begin(),V,selected[t].begin());
    return selected;
}

// Each band has independent state columns and can process time in order.
static void striped(const std::vector<token> &in,state &s,std::vector<val> &out,
                    int begin,int end,int width) {
    assert(width>0 && V%width==0);
    for (int band=0;band<V;band+=width)
        for (int t=begin;t<end;++t) {
            const auto &x=in[t];
            for (int c=band;c<band+width;++c) {
                for (int j=0;j<R;++j) {
                    const float g=j?1.f:x.decay;
                    const float err=std::fma(-g,dot(s[c],x.k[j]),x.v[j][c]);
                    const float step=x.beta[j]*err;
                    for (int i=0;i<D;++i)
                        s[c][i]=std::fma(g,s[c][i],step*x.k[j][i]);
                }
                out[t][c]=dot(s[c],x.q)/std::sqrt(float(D));
            }
        }
}

int main() {
    uint32_t seed=39;
    auto sample=[&] {
        seed=1664525u*seed+1013904223u;
        return float(seed>>8)/8388608.f-1.f;
    };
    auto normalized=[&](key &a) {
        for (float &f:a) f=sample();
        const float scale=1.f/std::sqrt(dot(a,a)+1.e-6f);
        for (float &f:a) f*=scale;
    };
    for (int n:{1,5,6,15,16,17,31,32,33,127,2048}) {
        std::vector<token> in(n);
        state init{};
        for (auto &row:init) for (float &f:row) f=sample()*0.1f;
        for (auto &x:in) {
            normalized(x.q);
            x.decay=0.95f+sample()*0.05f;
            for (int j=0;j<R;++j) {
                normalized(x.k[j]);
                for (float &f:x.v[j]) f=sample();
                x.beta[j]=0.5f+sample()*0.5f;
            }
        }
        square full{};
        std::copy(init.begin(),init.end(),full.begin());
        const auto ref=padded(in,full);
        for (int c=V;c<D;++c) for (float z:full[c]) assert(z==0.f);
        for (int width:{16,32}) {
            state compact=init;
            std::vector<val> out(n);
            // Resume at an odd boundary independent of the 16-step WY tiles.
            const int cut=std::min(n,11);
            striped(in,compact,out,0,cut,width);
            striped(in,compact,out,cut,n,width);
            for (int t=0;t<n;++t) {
                for (float z:out[t]) assert(std::isfinite(z));
                assert(!std::memcmp(ref[t].data(),out[t].data(),V*sizeof(float)));
            }
            for (int c=0;c<V;++c)
                assert(!std::memcmp(full[c].data(),compact[c].data(),D*sizeof(float)));
        }
        std::printf("tokens=%d state+output PASS widths=16,32\n",n);
    }
}
