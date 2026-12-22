// Scalar host stand-ins. This tree reduction and reciprocal square root are
// a test model of the missing device operations, not a HIP implementation.
static float partial[1024], reduced;
static bool collect;
static float rsqrtf(float x) { return 1.0f/std::sqrt(x); }
// NORM_BODY

static float tree32(float * v) {
    for(int step=16;step;step/=2) for(int i=0;i<step;++i) v[i]+=v[i+step];
    return v[0];
}
static void fused(int T, int stride) {
    constexpr int E=3072,H=3;
    constexpr float eps=1e-5f;
    std::vector<float> x(E*H*T), w(stride*T,-30), gain(E), dest(E*T,NAN);
    for(int e=0;e<E;++e) gain[e]=1+value(e,7)*0.4f;
    for(int t=0;t<T;++t) for(int j=0;j<H;++j) {
        w[stride*t+j]=t==0?0:value(t*7+j,8);
        for(int e=0;e<E;++e) x[(t*H+j)*E+e]=value(e+9*t+15*j,6)*(t%4==1?1e-4f:1.0f);
    }
    blockDim.x=1024;
    for(int t=0;t<T;++t) {
        blockIdx.x=t;
        auto pass=[&](bool first) {
            collect=first;
            for(int i=0;i<1024;++i) {
                threadIdx.x=i;
                hc_pre_norm_3(x.data(),w.data(),gain.data(),dest.data(),stride,eps);
            }
        };
        pass(true);
        float groups[32];
        for(int g=0;g<32;++g) groups[g]=tree32(partial+32*g);
        reduced=tree32(groups);
        pass(false);
        double square=0, expected[E];
        for(int e=0;e<E;++e) {
            double m=0;
            for(int j=0;j<H;++j) m+=double(x[(t*H+j)*E+e])*w[stride*t+j];
            expected[e]=m;
            square+=m*m;
        }
        double rms=std::sqrt(square/E+eps);
        for(int e=0;e<E;++e) check(dest[t*E+e],expected[e]*gain[e]/rms);
    }
}
int main() {
    for(int t:{1,32,64,65,128,256,512,1024,2048}) {
        fused(t,3);
        fused(t,9);
    }
    std::printf("PASS fused host checks=%d max_abs=%.9g max_rel=%.9g\n",checks,max_abs,max_rel);
}
