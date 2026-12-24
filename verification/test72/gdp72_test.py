"""CPU-Simulation der beiden Kernel. Optional die erzeugte Test71-mmvq.cu angeben."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile

import gdp72
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'test69'),str(here.parent/'test70')]
import hip69,hip70

DRIVER=r"""
#include <cassert>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>
#define __global__
#define __launch_bounds__(...)
#define GGML_PAD(a,b) (((a)+(b)-1)/(b)*(b))
enum {GGML_TYPE_Q8_0, QK8_0=32, QK8_1=32, MATRIX_ROW_PADDING=512, MMVQ_PARAMETERS_RDNA3_5=35};
template<int> struct ggml_cuda_type_traits {static constexpr int qi=8;};
constexpr int calc_nwarps(int,int,int){return 1;}
constexpr int calc_rows_per_block(int,int,int){return 1;}
constexpr int get_vdr_mmvq(int){return 2;}
struct dim {int x,y;};
static dim blockIdx,threadIdx;
struct block_q8_0 {int16_t d; int8_t qs[32];};
struct block_q8_1 {int16_t ds[2]; int8_t qs[32];};
static_assert(sizeof(block_q8_0)==34 && sizeof(block_q8_1)==36 && sizeof(int)==4);
static int weights,activations;
static int word(const int8_t *p,int i){
    assert(i>=0 && i<8);
    int w;
    memcpy(&w,p+4*i,4);
    return w;
}
static int get_int_b2(const int8_t *p,int i){++weights;return word(p,i);}
static int get_int_b4(const int8_t *p,int i){++activations;return word(p,i);}
static float __low2half(const int16_t *ds){return ds[0];}
template<typename T,int n> static T vec_dot_q8_0_q8_1_impl(int *v,int *u,T dx,T dy){
    int dot=0;
    for(int i=0;i<n;++i) for(int b=0;b<4;++b)
        dot+=int8_t(uint32_t(v[i])>>(8*b))*int8_t(uint32_t(u[i])>>(8*b));
    return dx*dy*dot;
}
// Eigenständiges Skalarprodukt für den Einzeilenkernel.
static float vec_dot_q8_0_q8_1(const block_q8_0 *w,const block_q8_1 *x,int k,int q){
    int sum=0;
    for(int i=4*q;i<4*q+8;++i) sum+=w[k].qs[i]*x->qs[i];
    return float(w[k].d)*x->ds[0]*sum;
}
static int index72;
static float lanes72[8][32];
template<int type,int width> static float mmvq_warp_reduce_sum(float a){
    static_assert(type==GGML_TYPE_Q8_0 && width==32);
    assert(index72<8);
    float *v=lanes72[index72++];
    v[threadIdx.x]=a;
    if(threadIdx.x) return -1;
    for(int d=16;d;d/=2) for(int i=0;i<d;++i) v[i]+=v[i+d];
    return v[0];
}
@KERNEL@
@POLICY@
static int select72(int t,bool overlap,bool disable){
@GATE@
    return run72 ? 72 : run70 ? 70 : 67;
}
[[maybe_unused]] static bool compare72(int which){
    const int size=4,t=2;
    std::vector<float> a(size),b(size),previous(size);
    if(which&1) a.back()=-0.0f;
    if(which&2) previous.back()=-0.0f;
    bool different=memcmp(a.data(),b.data(),size*sizeof(float))!=0;
    std::atomic<bool> bad{false},bad72{false};
    bool run72=true;
@CHECK@
    }();
    return bad72.load()==bool(which) && bad.load()==bool(which&2) && failed==bool(which);
}

template<int n> static bool test(bool mutate){
    constexpr int rows=16896,sz=rows*n;
    std::vector<block_q8_0> q(3072*96),k(9216*96),v(4608*96);
    std::vector<block_q8_1> x(n*96);
    std::mt19937 rng(1701+n);
    for(auto weights : {&q,&k,&v}) for(auto &b:*weights){
        b.d=int(rng()%199)-99;
        for(auto &c:b.qs) c=int(rng()%256)-128;
    }
    for(auto &b:x){
        b.ds[0]=rng()%100;
        b.ds[1]=-9;
        for(auto &c:b.qs) c=int(rng()%256)-128;
    }
    std::vector<float> ref(sz+2,1.25f),out(sz+2,2.25f);
    weights=activations=0;
    for(int g=0;g<2112;++g) for(int wave=0;wave<4;++wave){
        threadIdx.y=wave;
        for(int i=0;i<2;++i){
            blockIdx.x=g*2+wave/2;
            threadIdx.y=(wave%2)*2+i;
            for(int lane=31;lane>=0;--lane){
                threadIdx.x=lane;
                index72=0;
                q4r70_gdp<n>(q.data(),k.data(),v.data(),x.data(),ref.data()+1);
                assert(index72==n);
            }
        }
        blockIdx.x=g;
        threadIdx.y=wave;
        for(int lane=31;lane>=0;--lane){
            threadIdx.x=lane;
            index72=0;
            q4r72_gdp<n>(q.data(),k.data(),v.data(),x.data(),out.data()+1);
            assert(index72==2*n);
        }
        if(mutate && g==0 && wave==0) return out[2]==ref[2];
    }
    assert(weights==rows*3072/4 && activations==n*weights/2);
    assert(out.front()==2.25f && out.back()==2.25f);
    assert(ref.front()==1.25f && ref.back()==1.25f);
    return !memcmp(out.data()+1,ref.data()+1,sz*sizeof(float));
}

@GRAPH@
int main(int argc,char **argv){
    if(argc==3){graph_test(atoi(argv[2]));return 0;}
    if(argc>1){
        const int chosen=atoi(argv[1]);
        for(int t=1;t<=6;++t){
            assert(select72(t,false,false)==(t>=2 && t<=4 ? chosen : 67));
            assert(select72(t,true,false)==67);
            assert(select72(t,false,true)==(t>=2 && t<=4 && chosen!=67 ? 70 : 67));
        }
        return 0;
    }
#ifdef MUTATION
    assert(!test<2>(true));
#else
    for(int i=0;i<4;++i) assert(compare72(i));
    assert(test<2>(false) && test<3>(false) && test<4>(false));
    graph_test(true);
#endif
}
"""

GRAPH=r"""
enum {GGML_OP_MUL_MAT,GGML_OP_CONCAT,GGML_TYPE_F32=3,GGML_HINT_SRC0_IS_HADAMARD=4,
      GGML_OP_NONE,GGML_BACKEND_BUFFER_USAGE_WEIGHTS,GGML_CUDA_CC_OFFSET_AMD=0x1000000};
struct ggml_backend_cuda_buffer_context {int device;};
struct buffer_t {ggml_backend_cuda_buffer_context *context;};
struct ggml_tensor {
    buffer_t *buffer;
    int type,ne[2],stride;
    void *data;
    ggml_tensor *src[2]{};
    int op_params[2]{},op=GGML_OP_NONE;
};
struct ggml_cgraph {int n_nodes;ggml_tensor *nodes[5];};
struct ggml_backend_cuda_context {
    int curr_stream_no=0,device=0;
    std::vector<int> concurrent_events;
    auto & stream_context(){return *this;}
};
struct info {struct {int cc,warp_size;} devices[1];};
info &ggml_cuda_info(){static info state{{{GGML_CUDA_CC_OFFSET_AMD+0x1151,32}}};return state;}
bool GGML_CUDA_CC_IS_RDNA3_5(int){return true;}
bool ggml_can_fuse_subgraph(ggml_cgraph*,int,std::initializer_list<int>,std::initializer_list<int>){return true;}
bool ggml_is_matrix(const ggml_tensor*){return true;}
bool ggml_is_contiguous(const ggml_tensor *p){return p->stride==p->ne[0];}
bool ggml_cuda_should_use_mmvq(int,int,int){return true;}
bool ggml_cuda_check_fusion_memory_ranges(ggml_cgraph*,int,int,const int*,int){return true;}
bool ggml_backend_buffer_is_cuda(buffer_t*){return true;}
bool ggml_cuda_mean4_ranges_overlap(const ggml_tensor*,ggml_tensor*){return false;}
bool ggml_cuda_mmb_supported_mm(const ggml_tensor*,ggml_tensor*,ggml_tensor*){return false;}
int ggml_backend_buffer_get_usage(buffer_t*){return GGML_BACKEND_BUFFER_USAGE_WEIGHTS;}
bool q4r_gdp67_project(ggml_backend_cuda_context &,ggml_tensor *x,const ggml_tensor **,ggml_tensor *,bool overlap,bool){
    return select72(x->ne[1],overlap,false)==72;
}
@FUNCTION@
void graph_test(bool enabled){
    ggml_backend_cuda_context ctx{};
    ggml_backend_cuda_buffer_context dev{0};
    buffer_t buf{&dev};
    for(int t=1;t<=6;++t){
        auto tensor=[&](int w,int h,int type=GGML_TYPE_F32){return ggml_tensor{&buf,type,{w,h},w,&buf};};
        auto wq=tensor(3072,3072,0),wk=tensor(3072,9216,0),wv=tensor(3072,4608,0);
        auto x=tensor(3072,t),q=tensor(3072,t),k=tensor(9216,t),v=tensor(4608,t);
        auto qk=tensor(12288,t),out=tensor(16896,t);
        q.src[0]=&wq;k.src[0]=&wk;v.src[0]=&wv;
        q.src[1]=k.src[1]=v.src[1]=&x;
        qk.src[0]=&q;qk.src[1]=&k;out.src[0]=&qk;out.src[1]=&v;
        ggml_cgraph graph{5,{&q,&k,&qk,&v,&out}};
        auto actual=[&](){return q4r_gdp67(ctx,&graph,0);};
        assert(actual()==(enabled && t>=2 && t<=4));
        for(auto p:{&q,&k,&v,&wq,&wk,&wv,&x,&out}){
            ++p->stride;assert(!actual());--p->stride;
        }
        auto &gpu=ggml_cuda_info().devices[0];
        gpu.warp_size=64;assert(!actual());gpu.warp_size=32;
        ++gpu.cc;assert(!actual());--gpu.cc;
        ++ctx.curr_stream_no;assert(!actual());--ctx.curr_stream_no;
        ++dev.device;assert(!actual());--dev.device;
        assert(actual()==(enabled && t>=2 && t<=4));
    }
}
"""

def simulate(unit=None):
    trial=(here.parent/'test67/experts67_check.cuh').read_text(encoding='utf8')
    trial=trial[trial.index('static bool q4r67_trial'):trial.index('static bool q4r67_check')]
    gate=hip70.GDP_CALL.split('    if(run70) {')[0]+gdp72.GATE
    graph='void graph_test(bool){}'
    if unit:
        src=unit.read_bytes().decode()
        import hip72
        out=hip72.combine(src)
        for part in (hip70.GDP,gdp72.KERNEL,gdp72.LAUNCH,gdp72.CHECK,gate,trial,hip69.flag):
            assert part in out,part[:80]
        assert 'q4r70_interval(run72 ? 15 : run70 ? 4 : overlap ? 10 : 9);' in out
        outer=unit.with_name('ggml-cuda.cu').read_bytes()
        assert hashlib.sha256(outer).hexdigest()=='f5f0e5d20e65fadc2b480c3fa855ffb9dae369729a0191dc530841a89f2d76cd'
        s=hip72.dispatch(outer.decode())
        names=s.split('static const char * names70[]=',1)[1].split('};',1)[0].split(',')
        assert names[15]=='"gdp72"' and 'Q4R_SAMPLE72' in s
        a=s.index('static bool q4r_gdp67(')
        graph=GRAPH.replace('@FUNCTION@',s[a:s.index('\n}',a)+2])
    check='const bool failed=[&]()->bool{\n'+gdp72.CHECK.split(' else if(run70)')[0]+'\nreturn false;'
    code=DRIVER.replace('@KERNEL@',hip70.GDP+gdp72.KERNEL).replace('@POLICY@',trial+hip69.flag)
    code=code.replace('@GATE@',gate.replace('    const bool run72=', '    bad72.store(disable);\n    const bool run72='))
    code=code.replace('@GRAPH@',graph).replace('@CHECK@',check)
    env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','STRIX_','NEMO_','GGML_'))}
    fast=dict(Q4R_GDP67='1',Q4R_GDP70='1',Q4R_TEST72='1',Q4R_GDP72='1')
    cases=[(72,fast),(67,{}),(72,dict(fast,Q4R_TEST71='1'))]
    for key in ('Q4R_TEST72','Q4R_GDP72','Q4R_GDP70'):
        fallback=67 if key=='Q4R_GDP70' else 70
        cases.append((fallback,{k:v for k,v in fast.items() if k!=key}))
        for invalid in ('','0','01','yes'):
            cases.append((fallback,{**fast,key:invalid}))
    for key in ('Q4R_TEST67','Q4R_TEST68','Q4R_TEST69','Q4R_TEST70','Q4R_TEST71','STRIX_MMVQ_SK'):
        cases.append((70 if key=='Q4R_TEST71' else 67,{**fast,key:'0'}))
    graph_cases=[(False,{'Q4R_GDP67':'0'}),(False,{'Q4R_PROFILE':'0'}),
                 (False,{'Q4R_COMPAT45':'1'}),(False,{'NEMO_QKV_PACK':'0'}),
                 (False,{'STRIX_MMVQ_I8':'0'}),(False,{'STRIX_MMVQ_I8_CHECK':'0'}),
                 (False,{'Q4R_NANO_CHECK67':'1'}),(True,{'Q4R_NANO_CHECK67':'1','GGML_CUDA_DISABLE_GRAPHS':'1'}),
                 (False,{'Q4R_GDP_PARALLEL67':'1','GGML_CUDA_DISABLE_GRAPHS':'1'})]
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'probe.cpp'
        exe=path.with_suffix('')
        build=['g++','-std=c++17','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
               '-fsanitize=undefined','-fno-sanitize-recover=all','-ffp-contract=off',str(path),'-o',str(exe)]
        for mutate in (True,False):
            if mutate:
                assert code.count('W[k+i*blocks]')==1
                path.write_text('#define MUTATION\n'+code.replace('W[k+i*blocks]','W[k]'))
            else:
                path.write_text(code)
            subprocess.run(build,check=True,timeout=90)
            if not mutate:
                for expected,overrides in cases:
                    subprocess.run([exe,str(expected)],env={**env,**overrides},check=True,timeout=10)
                if unit:
                    for enabled,overrides in graph_cases:
                        subprocess.run([exe,'graph',str(int(enabled))],env={**env,**fast,**overrides},check=True,timeout=10)
            run=subprocess.run([exe],env={**env,**fast},check=True,timeout=90,stderr=subprocess.PIPE,text=True)
            if not mutate:
                assert run.stderr.count('equal=1')==1 and run.stderr.count('equal=0')==3,run.stderr
                assert run.stderr.count('fallback=gdp70')==1 and run.stderr.count('fallback=native')==2,run.stderr
            else:
                assert not run.stderr,run.stderr
    print('PASS72 GDP',len(cases),'policies, 152064 outputs, mutation and mismatch fallback, graph:',
          f'PASS (+{len(graph_cases)} veto/check cases)' if unit else 'NOT_RUN')

if __name__=='__main__':
    simulate(Path(sys.argv[1]) if len(sys.argv)>1 else None)
