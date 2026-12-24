"""Run both actual MXFP4 loop bodies in a CPU Wave32 harness. This is not GPU parity."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import decode71

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'test69'),str(here.parent/'test67')]
import experts67,hip69

# One lane at a time. Compare all inputs to the unchanged shuffle reduction.
# Its stub returns the lane index, so the final output also checks writer lanes.
DRIVER=r"""
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <algorithm>
#include <random>
#include <vector>
#define __global__
#define __launch_bounds__(...)
struct dim {int x,y;};
static dim blockIdx,threadIdx;
enum {GGML_TYPE_MXFP4=39, QK_MXFP4=32, QK8_1=32, VDR_MXFP4_Q8_1_MMVQ=2};
template<int> struct ggml_cuda_type_traits {static constexpr int qi=4;};
struct block_mxfp4 { uint8_t e,qs[16]; };
struct block_q8_1 { float ds; int qs[8]; };
struct q4r_q8_reuse_job { int count,expert,slot[8]; };
struct int2 {int x,y;};
static_assert(sizeof(block_mxfp4)==17 && sizeof(block_q8_1)==36 && sizeof(int)==4);
constexpr int kvalues_mxfp4[16]={0,1,2,3,4,6,8,12,0,-1,-2,-3,-4,-6,-8,-12};
static float ggml_cuda_e8m0_to_fp32(uint8_t e) {
    const uint32_t bits=e?uint32_t(e)<<23:0x00400000u;
    float x;
    std::memcpy(&x,&bits,4);
    return x;
}
static unsigned scales,dots;
static float __low2float(float x) {++scales;return x;}
static int get_int_b1(const uint8_t *base,int idx) {
    assert(idx>=0 && idx<4);
    int v;
    std::memcpy(&v,base+4*idx,4);
    return v;
}
static int2 get_int_from_table_16(uint32_t q,const int *table) {
    uint32_t lo=0,hi=0;
    for(int p=0;p<4;++p) {
        const auto b=q>>(8*p);
        lo|=uint32_t(uint8_t(table[b&15]))<<(8*p);
        hi|=uint32_t(uint8_t(table[(b>>4)&15]))<<(8*p);
    }
    return {int(lo),int(hi)};
}
static int ggml_cuda_dp4a(uint32_t a,uint32_t b,int x) {
    ++dots;
    for(int i=0;i<4;i++) x+=int(int8_t(a>>(8*i)))*int(int8_t(b>>(8*i)));
    return x;
}
static int which,output,calls,slot_count;
static float input[2][2][4][32];
template<int type,int width> static float mmvq_warp_reduce_sum(float a) {
    static_assert(type==GGML_TYPE_MXFP4 && width==32);
    const int row=which ? calls%2 : output, j=which ? calls/2 : calls;
    assert(j<slot_count);
    input[which][row][j][threadIdx.x]=a;
    ++calls;
    return float(threadIdx.x+1);
}
@OLD@
@KERNEL@
@POLICY@
#define GGML_CUDA_CC_OFFSET_AMD 0x1000000
static bool paired(int cc,bool down67,bool stripes69) {
    const struct {int cc;} dev={cc};
@GATE@
    return pair71;
}

static int waves=0;
static unsigned long long tested=0,scale_total=0;
template<int cap,bool down> void run(int tokens) {
    constexpr int rows=down ? 768 : 4096, blocks=down ? 128 : 24;
    std::mt19937 g(666+10*tokens+int(down));
    std::vector<block_mxfp4> w(2*rows*blocks);
    for(auto &b:w) {
        b.e=(g()%19==0)?0:110+g()%32;
        for(auto &q:b.qs) q=uint8_t(g());
    }
    std::vector<float> out[2];
    for(auto &v:out) v.resize(rows*tokens*10+2);
    q4r_q8_reuse_job jobs[40]{};
    // Empty jobs have no valid input. A speculative read would fail.
    threadIdx={0,0}; blockIdx={0,0};
    q4r71_dual<cap,down>(nullptr,nullptr,jobs,nullptr,0,0);
    for(int hits=1;hits<=cap;++hits) {
        slot_count=hits;
        const int job_index=tokens*10-1;
        auto &job=jobs[job_index];
        job={hits,1,{0,tokens*10-1,9,10}};
        const int channel=blocks+(hits%2?0:8),token=channel*(down?10:1);
        std::vector<block_q8_1> a(token*tokens);
        for(size_t k=0;k<a.size();++k) {
            auto &b=a[k];
            b.ds=(k%7==0)?-0.0f:float(int(g()%32766)-16383)/1024.f;
            for(int p=0;p<8;++p)
                b.qs[p]=(k%9==0 || p%4==0 || k%blocks==4) ? 0 : int(g());
        }
        // Include all-zero W2/Q8 blocks across every hit, and mixed zero pairs.
        for(int r=0;r<tokens*10;r++) {
            auto &b=a[(r/10)*token+(down?(r%10)*channel:0)+1];
            for(int &q:b.qs) q=0;
        }
        for(auto &v:out) std::fill(v.begin(),v.end(),-1.f);
        for(int row=0; row<rows; row+=2) {
            unsigned before_scales=0,before_dots=0;
            for(which=0;which<=1;++which) {
                scales=dots=0;
                for(output=0;output<(which?1:2);++output) {
                    const int index=which ? row/2 : row+output;
                    blockIdx={index/4,job_index};
                    for(int lane=0;lane<32;++lane) {
                        calls=0;
                        threadIdx={lane,index%4};
                        auto *dest=out[which].data()+1;
                        if(which) q4r71_dual<cap,down>(w.data(),a.data(),jobs,dest,token,channel);
                        else if constexpr (down) q4r69_stripes<cap,true>(w.data(),a.data(),jobs,dest,token,channel);
                        else q4r67_expert<cap,false>(w.data(),a.data(),jobs,dest,token,channel);
                        assert(calls==hits*(which+1));
                    }
                }
                if(!which) {before_scales=scales;before_dots=dots;}
                else {
                    assert(scales*2==before_scales && scales==unsigned(2*blocks*hits));
                    assert(dots==before_dots && dots);
                }
            }
            for(int i=0;i<2;++i)
                for(int j=0;j<hits;++j)
                    assert(!std::memcmp(input[0][i][j],input[1][i][j],32*sizeof(float)));
            tested+=2*hits*32;
            scale_total+=before_scales;
            ++waves;
        }
        assert(out[0]==out[1] && out[1].front()==-1.f && out[1].back()==-1.f);
        for(int r=0;r<tokens*10;r++) {
            const bool hit=std::find(job.slot,job.slot+hits,r)!=job.slot+hits;
            for(int row=0;row<rows;row++)
                assert(out[1][1+r*rows+row]==(hit?float(1+row%2):-1.f));
        }
    }
}

int main(int argc,char **argv) {
    if(argc==2) {
        const bool enabled=bool(std::atoi(argv[1]));
        const int arch=GGML_CUDA_CC_OFFSET_AMD+0x1151;
        assert(q4r71_decode_enabled()==enabled);
        for(bool down : {false,true}) for(bool stripe : {false,true}) {
            assert(paired(arch,down,stripe)==(enabled && (!down || stripe)));
            assert(!paired(arch-1,down,stripe));
        }
        return 0;
    }
    for(int t=1;t<=5;++t) for(int stride : {9,10,16,512,513}) {
        const bool valid=t>=2 && t<=4 && stride>=10 && stride<=512;
        assert(q4r67_expert_shape(768,4096,512,t,10,1,stride,true,false)==valid);
        assert(q4r67_expert_shape(4096,768,512,t,10,10,stride,false,true)==valid);
        assert(!q4r67_expert_shape(4096,768,512,t,10,1,stride,false,true));
        assert(!q4r67_expert_shape(768,4096,512,t,10,1,stride,false,true));
        assert(!q4r67_expert_shape(768,4096,256,t,10,1,stride,true,false));
        assert(!q4r67_expert_shape(768,4096,512,t,8,1,stride,true,false));
    }
    run<2,false>(2);run<2,true>(2);
    run<4,false>(3);run<4,true>(3);
    run<4,false>(4);run<4,true>(4);
    std::printf("PASS71 E1/E2 %d paired waves, %llu equal lane inputs, Q8 scales %llu to %llu\n",
            waves,tested,scale_total,scale_total/2);
}
"""

def simulate():
    p=here.parent/'test67'
    s=hip69.decode((p/'experts67.cuh').read_text(encoding='utf-8')+experts67.EXPERT)
    old=s[s.index('static bool q4r67_expert_shape('):s.index('#endif')]
    s=(p/'experts67_check.cuh').read_text(encoding='utf-8')
    trial=s[s.index('static bool q4r67_trial'):s.index('static bool q4r67_check')]
    src=DRIVER.replace('@OLD@',trial+old).replace('@KERNEL@',decode71.KERNEL).replace('@POLICY@',decode71.POLICY)
    src=src.replace('@GATE@',decode71.GATE)
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_'))}
    cases=[(False,{}),(False,dict(Q4R_DECODE71='0')),(False,dict(Q4R_DECODE71='yes')),
           (True,dict(Q4R_DECODE71='1')),(True,dict(Q4R_DECODE71='1',Q4R_TEST71='1',Q4R_TEST70='1'))]
    for key in ('Q4R_TEST67','Q4R_TEST68','Q4R_TEST69','Q4R_TEST70','Q4R_TEST71','Q4R_PROFILE','Q4R_NANO_EXPERT63',
                'STRIX_MMVQ_SK','STRIX_MMVQ_MOE_R4','STRIX_MMVQ_I8_CHECK','Q4R_COMPAT45'):
        cases.append((False,{'Q4R_DECODE71':'1',key:'1' if key=='Q4R_COMPAT45' else '0'}))
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'lanes.cpp'
        exe=path.with_suffix('')
        path.write_text(src)
        subprocess.run(['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
            '-fsanitize=undefined','-fno-sanitize-recover=all',str(path),'-o',str(exe)],check=True)
        for enabled,overrides in cases:
            subprocess.run([exe,str(int(enabled))],check=True,env={**env,**overrides})
        subprocess.run([exe],check=True,env=env)
    print('PASS71',len(cases),'Nano policy cases')
    if len(sys.argv)>1:
        s=Path(sys.argv[1]).read_text(encoding='utf-8')
        assert old in s and trial in s
        out=decode71.transform(s)
        assert out.count('q4r71_dual<cap67,second67>')==1 and 'q4r70_interval(down67 ? 14 : 13)' in out
        assert hashlib.sha256(out.encode()).hexdigest()=='0e843bd43b3d3bdad22aaedbce29571f548fe52c977562c4097fb9ade62f6c91'
        print('PASS71 exact source replay and previous kernels')

if __name__=='__main__':simulate()
