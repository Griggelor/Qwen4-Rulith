"""CPU checks for generated mappings and admission. No GPU or model required."""
from pathlib import Path
import ast
import inspect
import os
import subprocess
import sys
import tempfile

import hip70
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'test69'))
import hip69

def compile_run(source, cases=None, capture=False):
    lines=[]
    with tempfile.TemporaryDirectory() as work:
        cpp=Path(work)/'main.cpp'
        exe=Path(work)/'sim'
        cpp.write_text(source)
        subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror',
                        '-Wno-unknown-pragmas','-fsanitize=undefined','-fno-sanitize-recover=all',
                        str(cpp),'-o',str(exe)],check=True)
        for enabled,overrides in cases or [(True,{})]:
            env={k:v for k,v in os.environ.items() if not k.startswith(('Q4R_','NEMO_','GGML_'))}
            env.update(overrides)
            result=subprocess.run([exe,str(int(enabled))],env=env,check=True,
                                  capture_output=capture,text=True)
            if capture:
                lines.extend(result.stderr.splitlines())
    return lines

def prefill():
    # Reuse the C++20 lane coroutine simulator and the *generated* queue producer.
    src=inspect.getsource(hip69.prefill)
    ns=dict(vars(hip69))
    exec(src[:src.index('    s=once(s,list68')]+'    return list68,queue\n',ns)
    prior=here.parent/'test68'
    device=(prior/'hip68.cuh').read_text(encoding='utf-8')
    old,new=ns['prefill'](device)
    device=hip70.once(device,old,new.replace('q4r69_lists','q4r68_lists'))
    src=inspect.getsource(hip70.prefill)
    ns=dict(vars(hip70))
    exec(src[:src.index('    # Only widen')]+'    return s\n',ns)
    device=ns['prefill'](device+'\n(desc>>9)&32767u (d>>9)&32767u desc>>24)+1 d>>24)+1')
    for fragment in ('(desc>>9)&65535u','(d>>9)&65535u','desc>>25)+1','d>>25)+1'):
        assert fragment in device
    body=device[device.index('static __device__'):device.index('#else')]
    body=body.replace('static __global__ void q4r68_lists','static Fiber q4r68_lists')+'#endif\n}\n'
    tree=ast.parse((prior/'test_hip68.py').read_text())
    driver,=[ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)
             and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='driver']
    driver=driver[:driver.index('    constexpr int I=128')]+driver[driver.index('    mt19937 gen'):]
    driver=driver.replace('rows<=2048','rows<=4096').replace('int n=20480;', 'int n=40960;')
    driver=driver.replace('uint32_t(e)|(uint32_t(j)<<16)',
        'uint32_t(e)|(uint32_t(bounds[e]+64*j)<<9)|(uint32_t(min(64,ns[e]-j*64)-1)<<25)')
    driver=driver.replace('assert(out[offset+j]==queue->at(j)',r'''const auto d=out[offset+j];
            const int e=int(d&511u), first=int((d>>9)&65535u), live=int(d>>25)+1;
            assert(bounds[e]<=first && (first-bounds[e])%64==0);
            assert(live==min(64,bounds[e+1]-first) && live>0 && live<=64);
            assert((live<=32)==(queue==&shorts) && !(d>>31));
            assert(out[offset+j]==queue->at(j)''')
    driver=driver.replace('PASS68 3 P1 tile bijections, 2049','PASS70 4097')
    compile_run(driver.replace('@DEVICE@',body))


# Compile actual host-side admission, with a stub for every external facility.
POLICY=r"""
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <atomic>
#include <initializer_list>
#include <vector>
#define GGML_USE_HIP
#define CUDA_CHECK(expr) assert((expr)==0)
enum {GGML_OP_MUL_MAT, GGML_OP_CONCAT, GGML_TYPE_Q8_0,GGML_TYPE_F32,GGML_OP_NONE,
      GGML_HINT_SRC0_IS_HADAMARD,GGML_BACKEND_BUFFER_USAGE_WEIGHTS,GGML_CUDA_CC_OFFSET_AMD};
struct ggml_backend_cuda_buffer_context {int device=0;};
static ggml_backend_cuda_buffer_context dev;
struct Buffer { void * context=&dev; };
static Buffer buf;
struct ggml_tensor {
    int op=GGML_OP_NONE, type=GGML_TYPE_F32;
    int64_t ne[2]={3072,2048};
    ggml_tensor * src[2]={}, * view_src=nullptr;
    int op_params[3]={};
    Buffer * buffer=&buf;
    void * data=&buf;
    bool supported=true, contiguous=true, bf=false;
};
struct ggml_cgraph {int n_nodes=5; ggml_tensor * nodes[5];};
struct ggml_backend_cuda_context {
    int device=0,curr_stream_no=0;
    int stream(){return 1;}
    ggml_backend_cuda_context & stream_context(){return *this;}
    std::vector<int> concurrent_events;
};
struct Info { struct Dev {int cc=GGML_CUDA_CC_OFFSET_AMD+0x1151,warp_size=32;} devices[1]; };
static Info info;
static Info & ggml_cuda_info(){return info;}
static bool graph_ok=true, mem_ok=true;
static bool ggml_can_fuse_subgraph(ggml_cgraph *,int,std::initializer_list<int>,std::initializer_list<int>){return graph_ok;}
static bool ggml_cuda_check_fusion_memory_ranges(ggml_cgraph *,int,int,const int *,int){return mem_ok;}
static bool ggml_backend_buffer_is_cuda(Buffer *){return true;}
static bool ggml_is_matrix(const ggml_tensor *){return true;}
static bool ggml_is_contiguous(const ggml_tensor * p){return p->contiguous;}
static bool ggml_cuda_mean4_ranges_overlap(const ggml_tensor *,const ggml_tensor *){return false;}
static bool ggml_cuda_mmb_is_bf16_only(const ggml_tensor * p){return p->bf;}
static int ggml_backend_buffer_get_usage(Buffer *){return GGML_BACKEND_BUFFER_USAGE_WEIGHTS;}
static bool ggml_cuda_mmb_supported_mm(const ggml_tensor * p,ggml_tensor *,ggml_tensor *){return p->supported;}
enum hipStreamCaptureStatus {hipStreamCaptureStatusNone};
static int hipStreamIsCapturing(int,hipStreamCaptureStatus *){return 0;}
static int marks=0,runs=0;
static void q4r70_interval(int i){assert(i==1);++marks;}
@POLICY@
bool q4r70_mmb_project(ggml_backend_cuda_context &, const ggml_tensor *,
        const ggml_tensor * const *,ggml_tensor *,bool){++runs;return true;}
int main(int argc,char ** argv) {
    assert(argc==2);
    const bool active=atoi(argv[1]);
    ggml_backend_cuda_context ctx;
    ggml_tensor x, q,k,v,qk,out,wq,wk,wv;
    ggml_cgraph graph{5,{&q,&k,&qk,&v,&out}};
    k.ne[0]=9216; v.ne[0]=4608; out.ne[0]=16896;
    q.src[0]=&wq; k.src[0]=&wk; v.src[0]=&wv;
    for(auto * p : {&q,&k,&v}) {
        p->src[1]=&x;
        p->src[0]->type=GGML_TYPE_Q8_0;
        p->src[0]->ne[1]=p->ne[0];
    }
    qk.src[0]=&q; qk.src[1]=&k; out.src[0]=&qk; out.src[1]=&v;
    int expected=0;
    auto run=[&](bool enabled=false) {
        expected+=int(enabled && active);
        assert(q4r70_prefill(ctx,&graph,0)==(enabled && active));
        assert(marks==expected && runs==expected);
    };
    for(int t:{127,128,396,511,512,1024,1905,2047,2048,2049,4096,5632}) {
        for(auto * p:{&q,&x,&k,&v,&out})p->ne[1]=t;
        run(t==512 || t==1024 || t==2048 || (t==4096 && getenv("Q4R_WIDE70")));
    }
    for(auto * p:{&q,&x,&k,&v,&out}) p->ne[1]=2048;
    for(int mask=0;mask<8;++mask) {
        wq.supported=mask&1;wk.supported=mask&2;wv.supported=mask&4;
        run(mask==7);
    }
    graph_ok=false;run();graph_ok=true;
    mem_ok=false;run();mem_ok=true;
    out.bf=true;run();out.bf=false;
    wk.contiguous=false;run();wk.contiguous=true;
    graph.n_nodes=4;run();graph.n_nodes=5;
    x.view_src=&v;v.bf=true;run();v.bf=false;
    qk.src[1]=&v;run();qk.src[1]=&k;
    ctx.curr_stream_no=1;run();ctx.curr_stream_no=0;
    ctx.concurrent_events.push_back(1);run();ctx.concurrent_events.clear();
    info.devices[0].warp_size=64;run();info.devices[0].warp_size=32;
    dev.device=1;run();dev.device=0;
    run(true);
}
"""


def admission():
    base=dict(Q4R_P170='1',Q4R_NANO_P1_67='1')
    checks=dict(base,Q4R_NANO_CHECK67='1')
    cases=[(True,base),(True,dict(base,Q4R_WIDE70='1')),(False,checks),
           (True,dict(checks,GGML_CUDA_DISABLE_GRAPHS='1')),(False,{})]
    for key in ('Q4R_P170','Q4R_TEST67','Q4R_TEST68','Q4R_TEST69','Q4R_TEST70',
                'Q4R_NANO_P1_67','Q4R_PROFILE','NEMO_QKV_PACK','Q4R_COMPAT45'):
        cases.append((False,{**base,key:'1' if key=='Q4R_COMPAT45' else '0'}))
    compile_run(POLICY.replace('@POLICY@',hip70.DISPATCH.replace('return report(9,', 'q4r70_interval(1);return report(9,')),cases)
    print('PASS70',len(cases),'dispatch profiles, shapes, MMB eligibility masks, alias/storage controls')

# Mock WMMA and the inner product separately. Verify actual thread-to-input
# mappings and complete write coverage without claiming device arithmetic.
MAPPING=r"""
#include <cassert>
#include <cstdint>
#include <cstddef>
#include <vector>
#include <iostream>
using std::size_t;
#define __global__
#define __launch_bounds__(...)
#define __shared__ static
#define __align__(n)
#define GGML_PAD(a,b) (((a)+(b)-1)/(b)*(b))
constexpr int MMB_LDS_STRIDE=72,MMB_NT=256;
constexpr int rows=16896, inner=3072, pitch=inner/32*34;
struct {int x,y;} threadIdx,blockIdx;
static std::vector<uint8_t> Q(3072*pitch),K(9216*pitch),V(4608*pitch);
static std::vector<int> seen;
static const uint16_t mock_x=0;
static float mock_d;
static int total=0;
template<int bm,int bn,int wm,int wn,int type,bool tail,class Read,class Write>
void mmb_tile_gemm(const uint8_t * w,size_t bytes,int valid,const uint16_t * x,int k,Read read,
        float * dst,uint16_t * dh,bool store,int stride,Write write,int m,int n,
        uint16_t * a,uint16_t * b,int ld) {
    static_assert(bm==128 && bn==256 && wm==64 && wn==64 && type==1 && !tail);
    assert(bytes==pitch && valid==bm && k==inner && n==bn && ld==inner+64);
    assert(x==&mock_x && dst==&mock_d && !dh && store && stride==rows && a && b);
    assert(m%bm==0 && m>=0 && m+bm<=rows);
    if(m<3072)assert(w==Q.data()+m*pitch);
    else if(m<12288)assert(w==K.data()+(m-3072)*pitch);
    else assert(w==V.data()+(m-12288)*pitch);
    const int first=read(0);
    assert(first%bn==0 && first>=0 && first+bn<=total);
    assert(++seen.at((first/bn)*(rows/bm)+m/bm)==1);
    for(int j=0;j<bn;++j) assert(read(j)==first+j && write(j)==first+j);
}
@MMB@
using block_q8_0=char;
using block_q8_1=uint16_t;
constexpr int QK8_0=32,QK8_1=32,GGML_TYPE_Q8_0=0,MMVQ_PARAMETERS_RDNA3_5=1,MATRIX_ROW_PADDING=512;
constexpr int calc_nwarps(int,int,int){return 1;}
constexpr int calc_rows_per_block(int,int,int){return 1;}
constexpr int get_vdr_mmvq(int){return @VDR@;}
template<int> struct ggml_cuda_type_traits {static constexpr int qi=8;};
static std::vector<char> q(3072*96),k(9216*96),v(4608*96);
static std::vector<uint16_t> activations(96*4);
static int lane_id,token_count,dots,output;
static float vec_dot_q8_0_q8_1(const block_q8_0 * w,const block_q8_1 * x,int idx,int offset) {
    constexpr int vdr=@VDR@;
    const auto * matrix=output<3072 ? q.data()+output*96 : output<12288 ?
        k.data()+(output-3072)*96 : v.data()+(output-12288)*96;
    assert(w==matrix);
    assert(idx==((lane_id+32*(dots/token_count))*vdr)/8 && idx>=0 && idx<96);
    assert(offset==(lane_id*vdr)%8);
    assert(x==activations.data()+(dots%token_count)*96+idx);
    ++dots;
    return 1.0f;
}
template<int,int> float mmvq_warp_reduce_sum(float a){return a;}
@GDP@
int main(){
    for(int n:{512,1024,2048,4096}) {
        total=n;
        seen.assign((rows/128)*(n/256),0);
        for(int y=0;y<n/512;++y)for(int x=0;x<264;++x){
            blockIdx={x,y};
            q4r70_mmb_qkv(Q.data(),K.data(),V.data(),&mock_x,&mock_d,inner+64);
        }
        for(int count:seen)assert(count==1);
    }
    for(int t:{2,3,4}) {
        token_count=t;
        std::vector<float> out(rows*t+2,-1.f);
        for(int row=0;row<rows;++row) for(int lane=0;lane<32;++lane){
            blockIdx={row/4,0}; threadIdx={lane,row%4};
            lane_id=lane;output=row;dots=0;
            auto run=[&](auto n) {
                q4r70_gdp<decltype(n)::value>(q.data(),k.data(),v.data(),activations.data(),out.data()+1);
            };
            if(t==2)run(std::integral_constant<int,2>{});
            if(t==3)run(std::integral_constant<int,3>{});
            if(t==4)run(std::integral_constant<int,4>{});
            assert(dots==t*24/@VDR@);
        }
        for(int i=1;i<=rows*t;++i)assert(out[i]==24/@VDR@);
        assert(out[0]==-1.f && out.back()==-1.f);
    }
    std::cout<<"PASS70 MMB 4 shapes, GDP 3 widths, VDR=@VDR@"<<std::endl;
}
"""

def mapping():
    mmb=hip70.MMB
    mmb=mmb[mmb.index('static __global__'):mmb.index('static __global__ void q4r70_bits')]
    driver=MAPPING.replace('@MMB@',mmb).replace('@GDP@',hip70.GDP)
    assert 'dim3(264,t/512)' in hip70.MMB and 'stride/4,dim3(32,4)' in hip70.GDP_CALL
    for vdr in (2,4,8):
        compile_run(driver.replace('@VDR@',str(vdr)))

def wide_gate():
    # q4r_pair54_enabled and mxfp4_tail_width are upstream decisions.
    # Inject their outcomes separately from the new launch/profile guards.
    driver=r"""
#include <cassert>
#include <cstdlib>
#include <cstdint>
#include <cstring>
constexpr int GGML_CUDA_CC_OFFSET_AMD = 0x1000000;
static bool q4r_pair54_enabled(){return std::getenv("Q4R_NANO_PAIR54");}
static int mxfp4_tail_width(){return std::getenv("NEMO_MMQ_SMALL") ? 48 : 16;}
@PAIR@
int main(int argc,char **argv){
    assert(argc==2);
    const int cc=GGML_CUDA_CC_OFFSET_AMD+0x1151;
    const bool active=std::atoi(argv[1]);
    for(int rows=1;rows<=8192;++rows) {
        const bool extra=q4r70_pair_extra(rows,cc,32);
        assert(extra==(active && rows>2048 && rows<=4096));
        assert(!q4r70_pair_extra(rows,cc,64) && !q4r70_pair_extra(rows,cc-1,32));
        if(!extra) continue;
        const int routes=rows*10, grid=(routes+63)/64, capacity=grid+511;
        assert(routes<=65536 && grid<=640 && capacity<=1151);
        if(rows==4096) assert(grid==640 && capacity+2==1153);
    }
}
"""
    base=dict(Q4R_NANO_PAIR54='1',Q4R_WIDE70='1',Q4R_PACK69='1',Q4R_HIP68='1',Q4R_NANO_P2_67='1')
    cases=[(True,base)]
    for key in base:
        cases.append((False,{k:v for k,v in base.items() if k!=key}))
    for key in ('Q4R_TEST70','Q4R_TEST69','Q4R_TEST68','Q4R_TEST67','Q4R_TEST60',
                'Q4R_NANO_W1_60','Q4R_PROFILE','NEMO_MMQ_SMALL','GGML_CUDA_MMQ_PREC'):
        cases.append((False,{**base,key:'0'}))
    cases.append((False,{**base,'Q4R_COMPAT45':'1'}))
    compile_run(driver.replace('@PAIR@',hip70.PAIR70),cases)

    print("PASS70 16 wide pitch profiles, rows 1–8192")

TELEMETRY=r'''#include <vector>
#include <cstdint>
#include <cstdio>
#include <cassert>
struct Cap {
    std::vector<std::pair<size_t,int>> routes70;
    std::vector<int> keys;
    int64_t rows=2048;
};
static Cap cap;
static Cap * g_strix_tl_cur=nullptr;
static bool enabled=true;
bool q4r_timeline62(){return enabled;}
@TRACE@
int main(){
    auto & c=cap;
    q4r70_interval(5);
    g_strix_tl_cur=&cap;
    enabled=false;
    q4r70_interval(4);
    assert(c.routes70.empty());
    enabled=true;
    q4r70_interval(4);
    q4r70_interval(4);
    assert(c.routes70.size()==1);
    c.keys.push_back(1);
    q4r70_interval(3);
    q4r70_interval(2);
    assert(c.routes70.size()==2 && c.routes70[1].second==0);
    c.keys.push_back(1);
    q4r70_interval(1);
    c.keys.push_back(1);
    q4r70_interval(8);
    c.keys.push_back(1);
    q4r70_interval(7);
    c.keys.push_back(1);
    q4r70_interval(9);
    std::vector<uint64_t> ts={0,0,100,202,303,402,100};
    const double us=0.01;
    unsigned sample=0;
    int computes=1;
    for(const char * mode70:{"capture","replay","direct"}) {
        @SAMPLE@
        ++computes;
        ++sample;
    }
}
'''

def telemetry():
    source=TELEMETRY.replace('@TRACE@',hip70.TRACE).replace('@SAMPLE@',hip70.SAMPLE)
    rows=compile_run(source,capture=True)
    assert len(rows)==12
    for i,mode in enumerate(('capture','replay','direct')):
        panel=[dict(x.split('=') for x in row.split()[1:]) for row in rows[i*4:i*4+4]]
        assert all(r['mode']==mode and r['count']=='1' for r in panel)
        assert {r['path']:r['raw_us'] for r in panel}=={'mmb':'1.01','vision':'0.99','gdp':'1.00','mixed':'1.02'}
    print('PASS70 synthetic mode combinations, duplicate collapse, mixed tag, invalid timestamp and incomplete interval filtered')

if __name__=='__main__':
    telemetry()
    wide_gate()
    prefill()
    admission()
    mapping()
