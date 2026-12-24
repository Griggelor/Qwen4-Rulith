// CPU replay only. A 256-thread group runs the extracted kernels, including
// their real synchronization points. Synthetic dots isolate stores and tails.
#include <barrier>
#include <thread>
#define __global__
#define __launch_bounds__(...)
#define __shared__
#define GGML_UNUSED(x) (void)(x)
#define GGML_PAD(n,s) ((((n)+(s)-1)/(s))*(s))
constexpr int MMQ_TILE_Y_K=36, MMQ_TILE_NE_K=32, QK8_1_MMQ=128;
constexpr int DATA_LAYOUT_J_MAJOR=1;
enum ggml_type {GGML_TYPE_MXFP4,GGML_TYPE_NVFP4};
enum ggml_prec {GGML_PREC_Q8};
template<ggml_type> struct ggml_cuda_type_traits {static constexpr int qk=32;};
constexpr int ggml_cuda_get_physical_warp_size() {return 32;}
constexpr int ggml_cuda_mmq_get_nthreads(ggml_type,int,bool,ggml_prec) {return 256;}
constexpr int ggml_cuda_mmq_get_rows_per_warp(ggml_type,int,bool,ggml_prec) {return 16;}
constexpr int ggml_cuda_mmq_get_I(ggml_type,int,bool,ggml_prec) {return 128;}
constexpr int ggml_cuda_mmq_get_K_vram(ggml_type,int,bool,ggml_prec) {return 256;}
constexpr int ggml_cuda_mmq_get_sram_stride(ggml_type,int,bool,ggml_prec) {return 76;}

struct float4 {float x,y,z,w;};
struct char4 {signed char x,y,z,w;};
static float4 make_float4(float x,float y,float z,float w) {return {x,y,z,w};}
struct coord {int x,y;};
thread_local coord threadIdx,blockIdx;
constexpr coord gridDim{1,1};
alignas(64) int data_mul_mat_q[64+64*128+1];
static int tid() {return threadIdx.x+32*threadIdx.y;}
static std::barrier group(256);
static std::barrier<> waves[8]{std::barrier<>(32),std::barrier<>(32),std::barrier<>(32),std::barrier<>(32),
                               std::barrier<>(32),std::barrier<>(32),std::barrier<>(32),std::barrier<>(32)};
static float mailbox[256];
thread_local int barriers;
static void __syncthreads() {
    ++barriers;
    group.arrive_and_wait();
}
static float __shfl_xor(float a,int mask,int width) {
    assert(width==32);
    mailbox[tid()]=a;
    auto & wave=waves[threadIdx.y];
    wave.arrive_and_wait();
    const float result=mailbox[tid()^mask];
    wave.arrive_and_wait();
    return result;
}

// A bijective 16x16 store map. No claim about the physical order of WMMA registers.
template<int NI,int NJ,typename T,int layout> struct tile {
    static constexpr int I=NI,J=NJ,ne=I*J/32;
    static int get_i(int l) {return 2*l+threadIdx.x/16;}
    static int get_j(int) {return threadIdx.x%16;}
};
#include "store.inc"

static float synthetic(int offset,int row,int i) {
    return float((offset%991+row*37+i*13+32)%991-495)*0.05f;
}
static void load(const char *,int * x,int offset,int imax,int stride) {
    assert(imax==127 && (stride==24 || stride==128));
    x[tid()]=offset;
}
template<int J> static void dot(const int * x,const int * y,float * sum,int k) {
    if(k==0) return;
    assert(k==32);
    using t=tile<16,16,int,DATA_LAYOUT_J_MAJOR>;
    for(int col=0;col<J;col+=t::J)
        for(int l=0;l<t::ne;++l)
            sum[(col/t::J)*t::ne+l]=synthetic(x[255-tid()],y[(col+t::get_j(l))*36],
                                                16*threadIdx.y+t::get_i(l));
}
using ggml_cuda_mmq_load_tiles_t=decltype(&load);
using ggml_cuda_mmq_vec_dot_t=decltype(&dot<16>);
using ggml_cuda_mmq_write_back_t=decltype(&ggml_cuda_mmq_write_back_mma<GGML_TYPE_MXFP4,16,false,GGML_PREC_Q8>);
template<ggml_type,int,bool,ggml_prec> constexpr auto ggml_cuda_mmq_get_load_tiles() {return load;}
template<ggml_type,int J,bool,ggml_prec> constexpr auto ggml_cuda_mmq_get_vec_dot() {return dot<J>;}
template<ggml_type T,int J,bool F,ggml_prec P> constexpr auto ggml_cuda_mmq_get_write_back() {
    return ggml_cuda_mmq_write_back_mma<T,J,F,P>;
}
#include "replay.inc"

static void replay() {
    // All four J choices, with small -> large and large -> small transitions.
    const std::array<int,12> lives{33,49,48,64,33,64,1,17,16,32,1,32};
    std::vector<uint32_t> queue{6,6};
    std::vector<int> experts;
    int e=511;
    for(int live:lives) {
        queue.push_back(uint32_t(e) | (uint32_t(experts.size())<<9) | uint32_t(live-1)<<25);
        experts.insert(experts.end(),live,e--);
    }
    const int routes=int(experts.size());
    std::vector<int> ids(routes),input((32*routes+127)*36);
    for(int row=0;row<routes;++row) ids[row]=routes-row-1;
    for(int i=0;i<32*routes;++i) input[i*36]=i%routes;
    constexpr int bx=1,dx=5;
    std::vector<block_q8_1_mmq> expected((bx+1)*routes+1);
    std::vector<float> scatter(routes*768+1,-999.f);
    for(int row=0;row<routes;++row) {
        float raw[128];
        for(int i=0;i<128;++i) {
            raw[i]=synthetic((experts[row]*4096+128*bx)*24+16,row,i);
            scatter[ids[row]*768+128*dx+i]=synthetic((experts[row]*768+128*dx)*128+120,row,i);
        }
        expected[bx*routes+row]=reference(raw);
    }
    std::vector<std::vector<block_q8_1_mmq>> hidden(2,std::vector<block_q8_1_mmq>(expected.size()));
    std::vector<float> output[2]{std::vector<float>(scatter.size(),-999.f),std::vector<float>(scatter.size(),-999.f)};
    std::fill_n(data_mul_mat_q,std::size(data_mul_mat_q),-1);
    auto worker=[&](int lane) {
        threadIdx={lane%32,lane/32};
        for(int v=0;v<=1;++v) {
            auto run=[&](auto up,auto down) {
                group.arrive_and_wait();
                blockIdx={bx,0};
                barriers=0;
                up(nullptr,input.data(),nullptr,queue.data(),hidden[v].data(),routes,16,0,true);
                assert(barriers==6*(4*3+1+1-v)+5);
                group.arrive_and_wait();
                blockIdx={dx,0};
                barriers=0;
                down(nullptr,input.data(),ids.data(),nullptr,queue.data(),0,output[v].data(),routes);
                assert(barriers==6*(4*16+1-v)+5);
            };
            run(v ? q4r71_up<true> : q4r69_up<true>,v ? q4r71_down<true> : q4r69_down<true>);
            run(v ? q4r71_up<false> : q4r69_up<false>,v ? q4r71_down<false> : q4r69_down<false>);
        }
    };
    std::vector<std::thread> threads;
    for(int lane=0;lane<256;++lane) threads.emplace_back(worker,lane);
    for(auto & thread:threads) thread.join();
    for(int v=0;v<=1;++v) {
        assert(!std::memcmp(hidden[v].data(),expected.data(),expected.size()*sizeof(expected[0])));
        assert(!std::memcmp(output[v].data(),scatter.data(),scatter.size()*sizeof(float)));
    }
    assert(data_mul_mat_q[64+64*128]==-1);
    printf("PASS71 P2 pinned MMQ CPU replay, 256 threads, %d routes, 48 tiles, controls, reuse and scatter\n",routes);
}
