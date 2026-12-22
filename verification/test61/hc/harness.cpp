#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <vector>
using std::exp;
struct dim { int x=0,y=0; } blockIdx, blockDim, threadIdx;
static void ggml_cuda_pdl_lc() {}
static void ggml_cuda_pdl_sync() {}
// KERNELS

static float value(int i, int salt) { return float(((i*37 + salt*17) % 211) - 105) / 71.0f; }
static double max_abs=0, max_rel=0; static int checks=0;
static void check(float actual, double expected) {
    if (!std::isfinite(actual) || !std::isfinite(expected)) { std::fprintf(stderr,"nonfinite\n"); std::exit(1); }
    double e=std::abs(double(actual)-expected), r=e/std::max(1e-6,std::abs(expected));
    max_abs=std::max(max_abs,e); max_rel=std::max(max_rel,r); ++checks;
    if (e > 2e-6 + 2e-6*std::abs(expected)) { std::fprintf(stderr,"mismatch actual=%g expected=%.12g error=%g\n",actual,expected,e); std::exit(1); }
}
static void run(int E,int H,int T,bool gated,bool comb) {
    // Deliberately padded input/weight/output strides exercise generic indexing.
    int sx1=E+2,sx2=sx1*H+3, sw0=gated?1:2, sw1=gated?E+1:2*H+1, sw2=sw1*H+2;
    int sd1=E+3;
    std::vector<float> x(sx2*T), w(gated?sw2*T:sw1*T), out(sd1*T,-99);
    for(int t=0;t<T;t++) for(int h=0;h<H;h++) for(int e=0;e<E;e++) {
        x[t*sx2+h*sx1+e]=value(e+13*h+7*t,1);
        if(gated) w[t*sw2+h*sw1+e]=value(e+5*h+3*t,2);
    }
    if(!gated) for(int t=0;t<T;t++) for(int h=0;h<H;h++) w[t*sw1+h*sw0]=value(h+3*t,2);
    const float scale=gated?0.7f:1.0f;
    blockDim.x=256;
    for(int i=0;i<E*T;i++) { blockIdx.x=i/256; threadIdx.x=i%256;
        if(gated) dsv4_hc_pre_f32<true>(x.data(),w.data(),out.data(),E,H,T,1,sx1,sx2,sw0,sw1,sw2,1,sd1,scale);
        else dsv4_hc_pre_f32<false>(x.data(),w.data(),out.data(),E,H,T,1,sx1,sx2,sw0,sw1,sw2,1,sd1,scale);
    }
    for(int t=0;t<T;t++) for(int e=0;e<E;e++) {
        double sum=0; for(int h=0;h<H;h++) { double z=w[gated?t*sw2+h*sw1+e:t*sw1+h*sw0]; sum += double(x[t*sx2+h*sx1+e])*(gated?1.0/(1.0+exp(-z)):z); }
        check(out[t*sd1+e],double(scale)*sum);
    }
    int sr1=E+2,sr2=sr1*H+3, sc0=2,sc1=2*H+1,sc2=sc1*H+2,sp0=2,sp1=2*H+1, so1=E+1,so2=so1*H+1;
    std::vector<float> r(sr2*T), c(sc2*T), p(sp1*T), dst(so2*T,-99);
    for(int t=0;t<T;t++) for(int h=0;h<H;h++) { p[t*sp1+h*sp0]=value(h+7*t,3); for(int e=0;e<E;e++) r[t*sr2+h*sr1+e]=value(e+7*h+5*t,4); for(int j=0;j<H;j++) c[t*sc2+h*sc1+j*sc0]=value(j+11*h+3*t,5); }
    float gi=0.8f,go=1.3f;
    for(int i=0;i<E*H*T;i++) { blockIdx.x=i/256; threadIdx.x=i%256;
#define CALL(C,G) dsv4_hc_post_f32<C,G>(out.data(),r.data(),p.data(),c.data(),dst.data(),E,H,T,1,sd1,1,sr1,sr2,sp0,sp1,sc0,sc1,sc2,1,so1,so2,gi,go)
        if(comb) { if(gated) CALL(true,true); else CALL(true,false); }
        else { if(gated) CALL(false,true); else CALL(false,false); }
#undef CALL
    }
    for(int t=0;t<T;t++) for(int h=0;h<H;h++) for(int e=0;e<E;e++) {
        double pv=p[t*sp1+h*sp0]; if(gated) pv=double(go)/(1+exp(-double(gi)*pv));
        double v=double(out[t*sd1+e])*pv;
        if(comb) for(int j=0;j<H;j++) v+=double(r[t*sr2+j*sr1+e])*c[t*sc2+j*sc1+h*sc0]; else v+=r[t*sr2+h*sr1+e];
        check(dst[t*so2+h*so1+e],v);
    }
}
static void specialized(int T) {
    const int E=3072,H=3; std::vector<float> x(E*T),r(E*H*T),p(H*T),c(H*H*T),o(E*H*T);
    for(size_t i=0;i<x.size();i++)x[i]=value(i,1);
    for(size_t i=0;i<r.size();i++)r[i]=value(i,2);
    for(size_t i=0;i<p.size();i++)p[i]=value(i,3);
    for(size_t i=0;i<c.size();i++)c[i]=value(i,4);
    blockDim.x=256;
    for(int t=0;t<T;t++) for(int e=0;e<E;e++){blockIdx.y=t;blockIdx.x=e/256;threadIdx.x=e%256;hc_post_3(x.data(),r.data(),p.data(),c.data(),o.data());}
    for(int t=0;t<T;t++)for(int h=0;h<H;h++)for(int e=0;e<E;e++){
        double v=double(x[t*E+e])*p[t*H+h]; for(int j=0;j<H;j++)v+=double(r[t*E*H+j*E+e])*c[t*H*H+j*H+h]; check(o[t*E*H+h*E+e],v);
    }
}
int main(){for(int E:{1,7,31,3072})for(int H:{1,3,4})for(int T:{1,2,16,65})for(int g=0;g<2;g++)for(int c=0;c<2;c++)run(E,H,T,g,c); specialized(16);specialized(65);std::printf("PASS checks=%d max_abs=%.9g max_rel=%.9g (FP64 oracle; host emulation)\n",checks,max_abs,max_rel);}
