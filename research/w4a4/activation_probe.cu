// Separate research executable. Reuse the exact packed WMMA implementation;
// do not add a new production GGML dependency or model loading path.
#define main q4r_prepacked_probe_main
#include "scaled_probe.cu"
#undef main

struct activation_fixture {
    std::vector<float> a,clips;
    std::vector<uint16_t> channel;
};
activation_fixture load_activation(const char * path,const fixture &x){
    std::ifstream f(path,std::ios::binary);char magic[8];read(f,magic,8);
    if(std::memcmp(magic,"Q4RACT01",8))throw std::runtime_error("activation magic");
    uint32_t d[4];read(f,d,4);std::array<uint8_t,32> source;read(f,source.data(),32);
    if(d[0]!=x.n||d[1]!=x.k||d[2]!=x.g||d[3]!=x.ng||source!=x.source)
        throw std::runtime_error("activation identity mismatch");
    activation_fixture a;
    readvec(f,a.a,size_t(x.n)*x.k);readvec(f,a.clips,x.ng);readvec(f,a.channel,x.k);
    if(f.peek()!=EOF)throw std::runtime_error("activation tail");
    for(float v:a.a)if(!std::isfinite(v)||std::abs(v)>1000)throw std::runtime_error("activation bounds");
    for(float c:a.clips)if(c!=.5f&&c!=.625f&&c!=.75f&&c!=.875f&&c!=1.f)throw std::runtime_error("clip bounds");
    for(uint16_t u:a.channel)if(!(scale(u)>=.0625f&&scale(u)<=16.f))throw std::runtime_error("channel scale bounds");
    return a;
}

// One wave per activation row/group. Keep the scaled float values in
// registers, reduce both signed extrema, round the scale to stored FP16
// before quantizing, and write compact words without atomics or LDS.
static __global__ __launch_bounds__(128) void quantize_activation(
    const float *a,const float *clips,const uint16_t *channel,const int32_t *map,
    uint32_t *a4,uint32_t *a8,uint16_t *sa,int n,int k,int g,int ng,int n4,int n8){
    const int job=blockIdx.x*4+threadIdx.x/32,lane=threadIdx.x%32;
    if(job>=n*ng)return;
    const int row=job/ng,group=job%ng,index=map[group],start=group*g;
    const bool four=index>=0;
    const int bits=four?4:8,lo=four?-8:-128,hi=four?7:127;
    float values[4]={},pos=0,neg=0;
#pragma unroll
    for(int chunk=0;chunk<4;++chunk){
        const int c=chunk*32+lane;
        if(c<g){
            const float v=a[size_t(row)*k+start+c];
            values[chunk]=four?v/scale(channel[start+c]):v;
            pos=fmaxf(pos,values[chunk]);neg=fmaxf(neg,-values[chunk]);
        }
    }
#pragma unroll
    for(int off=16;off;off>>=1){
        pos=fmaxf(pos,__shfl_xor(pos,off,32));
        neg=fmaxf(neg,__shfl_xor(neg,off,32));
    }
    const float bound=fmaxf(pos/float(hi),neg/float(-lo));
    uint16_t ds=__builtin_bit_cast(uint16_t,(_Float16)(bound*(four?clips[group]:1.f)));
    if(ds==0&&bound>0)ds=1; // exact minimum positive FP16 subnormal
    const float d=scale(ds);
    if(lane==0)sa[size_t(row)*ng+group]=ds;
    const int per=32/bits;
    const uint32_t mask=(1u<<bits)-1;
    uint32_t *dst=four?a4+(size_t(row)*n4+index)*(g/8):a8+(size_t(row)*n8+(-1-index))*(g/4);
#pragma unroll
    for(int chunk=0;chunk<4;++chunk){
        if(chunk*32<g){
            const int c=chunk*32+lane;
            int q=0;
            if(c<g&&d!=0){
                q=__float2int_rn(values[chunk]/d);
                q=q<lo?lo:q>hi?hi:q;
            }
            // Source lanes share the same chunk register in every call.
            uint32_t word=0;
            const int first=(lane/per)*per;
#pragma unroll
            for(int j=0;j<8;++j){
                if(j<per)word|=(uint32_t(__shfl(q,first+j,32))&mask)<<(j*bits);
            }
            if(c<g&&lane%per==0)dst[c/per]=word;
        }
    }
}

template<class T> void compare_bytes(device<T>&gpu,const std::vector<T>&want){
    if(want.empty())return;
    std::vector<T> got(want.size());
    gpu.download(got);
    if(std::memcmp(got.data(),want.data(),want.size()*sizeof(T)))throw std::runtime_error("dynamic packed activation/scale parity failed");
}
struct dynamic_case {
    gpu_case mma;
    const fixture &x;
    const device<float> &raw,&clips;
    const device<uint16_t> &channel;
    dynamic_case(const fixture &f,const device<float>&a,const device<float>&c,const device<uint16_t>&s):
        mma(f),x(f),raw(a),clips(c),channel(s){}
    void pack(){
        quantize_activation<<<(x.n*x.ng+3)/4,128>>>(raw.p,clips.p,channel.p,mma.map.p,mma.a4.p,mma.a8.p,mma.sa.p,
            x.n,x.k,x.g,x.ng,x.n4,x.n8);
        HIP(hipGetLastError());
    }
    void check(){
        pack();
        compare_bytes(mma.a4,x.a4);compare_bytes(mma.a8,x.a8);compare_bytes(mma.sa,x.sa);
        mma.check();
        std::cout<<"Q4R_DYNAMIC_PACK_PARITY pass=1 M="<<x.m<<" N="<<x.n<<" K="<<x.k<<" group="<<x.g
                 <<" protected="<<x.n8<<" scales="<<x.sa.size()<<"\n";
    }
    void launch(int arm){
        if(arm!=1)pack();
        if(arm!=0)mma.launch();
    }
};
int main(int argc,char**argv){
    try{
        if(argc!=5)throw std::runtime_error("usage: activation-probe activation.bin all4.bin mixed.bin all8.bin");
        hipDeviceProp_t prop{};HIP(hipGetDeviceProperties(&prop,0));
        if(std::strncmp(prop.gcnArchName,"gfx1151",7)||prop.warpSize!=32)throw std::runtime_error("gfx1151 wave32 required");
        HIP(hipSetDevice(0));
        std::array<fixture,3> f{load(argv[2]),load(argv[3]),load(argv[4])};
        for(auto&x:f)if(x.m!=f[0].m||x.n!=f[0].n||x.k!=f[0].k||x.g!=f[0].g||x.source!=f[0].source)
            throw std::runtime_error("different synthetic source or geometry");
        if(f[0].n8||!f[1].n4||!f[1].n8||f[2].n4)throw std::runtime_error("expected all4, mixed, all8 order");
        const auto a=load_activation(argv[1],f[0]);
        device<float> raw(a.a),clips(a.clips);device<uint16_t> channel(a.channel);
        dynamic_case c0(f[0],raw,clips,channel),c1(f[1],raw,clips,channel),c2(f[2],raw,clips,channel);
        dynamic_case *cases[3]={&c0,&c1,&c2};
        for(auto*c:cases)c->check();
        hipEvent_t start,stop;HIP(hipEventCreate(&start));HIP(hipEventCreate(&stop));
        std::array<std::vector<float>,9> times;
        // Each (precision, measured arm) appears in every round position.
        // Warm each arm, then measure on the same stream without H2D/D2H.
        for(int round=0;round<9;++round)for(int pos=0;pos<9;++pos){
            int i=(round+pos)%9,j=i/3,arm=i%3;
            cases[j]->launch(arm);HIP(hipEventRecord(start));
            for(int rep=0;rep<20;++rep)cases[j]->launch(arm);
            HIP(hipEventRecord(stop));HIP(hipEventSynchronize(stop));float ms;
            HIP(hipEventElapsedTime(&ms,start,stop));times[i].push_back(ms/20);
        }
        HIP(hipEventDestroy(start));HIP(hipEventDestroy(stop));
        const char *names[]={"pack","wmma","pack_wmma"};
        for(int i=0;i<9;++i){
            auto&x=f[i/3];auto&t=times[i];std::sort(t.begin(),t.end());
            std::cout<<"Q4R_DYNAMIC_PACK_TIMING synthetic=1 M="<<x.m<<" N="<<x.n<<" K="<<x.k<<" group="<<x.g
                <<" protected="<<x.n8<<" arm="<<names[i%3]<<" median_ms="<<t[4]<<" min_ms="<<t.front()<<" max_ms="<<t.back()<<"\n";
        }
        for(auto*c:cases)c->check();
        std::cout<<"Q4R_DYNAMIC_PACK_PROBE PASS synthetic_only=1\n";return 0;
    }catch(const std::exception&e){std::cerr<<"Q4R_DYNAMIC_PACK_PROBE FAIL: "<<e.what()<<"\n";return 1;}
}
