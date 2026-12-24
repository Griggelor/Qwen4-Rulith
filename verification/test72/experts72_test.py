"""UBSan host test. Optional argument points to the pinned Test71 ggml-cuda directory."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import experts72 as gen

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'test69'))
import hip69

mock = r"""
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#define GGML_ABORT(msg) throw msg
#define CUDA_CHECK(expr) do { assert((expr)==0); } while(0)
using cudaStream_t=int;
enum hipStreamCaptureStatus {hipStreamCaptureStatusNone};
int hipStreamIsCapturing(int,hipStreamCaptureStatus *) {return 0;}
struct q4r_q8_reuse_job {int count,expert,slot[8];};
struct hipEvent_t {int id=-1;};
int created,recorded,released,fences,copies;
int hipEventCreate(hipEvent_t *p) {p->id=created++;return 0;}
int hipEventRecord(hipEvent_t p,int) {assert(recorded++==p.id);return 0;}
int hipEventElapsedTime(float *ms,hipEvent_t a,hipEvent_t b) {
    assert(a.id+1==b.id && b.id<recorded && fences>0);
    *ms=float(b.id);return 0;
}
int hipEventDestroy(hipEvent_t p) {assert(p.id==released++);return 0;}
int cudaStreamSynchronize(int) {++fences;return 0;}
constexpr int cudaMemcpyDeviceToHost=1;
int cudaMemcpyAsync(void *d,const void *s,size_t n,int,int) {++copies;memcpy(d,s,n);return 0;}
struct Buffer {
    uint32_t data[7]={2,3,7u|(63u<<25),9u|(64u<<9)|(47u<<25),11u|(112u<<9)|(31u<<25),12u|(144u<<9)|(15u<<25),13u|(160u<<9)|(9u<<25)};
    uint32_t * get() {return data;}
};
"""

driver = r"""
#define GGML_USE_HIP
constexpr int GGML_CUDA_CC_OFFSET_AMD=10000,GGML_TYPE_MXFP4=99;
int cudaGetLastError(){return 0;}
bool q4r67_check(int){abort();}
struct job_buffer {
    q4r_q8_reuse_job data[40]={};
    q4r_q8_reuse_job *get() { return data; }
};
void observe(bool compare67,bool pair71,bool down67,int ncols_dst,int cc) {
    struct {int cc;} dev{cc};
    int stream=0,ne01=down67?768:4096;
    job_buffer jobs67;
    for(int i=0;i<10;++i) {
        jobs67.data[i].count=ncols_dst;
        jobs67.data[i].expert=10+i;
        for(int j=0;j<ncols_dst;++j) jobs67.data[i].slot[j]=i+10*j;
    }
    OBSERVE
}
void control(int ncols_dst,int ne02) {
    struct {int cc;} dev{GGML_CUDA_CC_OFFSET_AMD+0x1151};
    struct Tensor {int type;} in{GGML_TYPE_MXFP4};
    Tensor *src0=&in;
    const bool ids=true,fusion=false;
    const int ne00=768,ne01=4096,nchannels_y=1,nchannels_dst=10,stream=0;
    NATIVE
}
void grid(int ne12,bool pack71,bool expect) {
    const int grid54=(ne12*10+63)/64;
    GRID
    const bool wide=expect && pack71 && ne12==2048;
    assert(grid72==wide);
    assert(up_grid71==(pack71 ? std::min(grid54,wide?96:48) : grid54));
    assert(down_grid71==(pack71 ? std::min(grid54,wide?192:96) : grid54));
}
void trace(bool pack71,bool check67) {
    int ne12=17,stream=0,capacity=5,up_grid71=3,down_grid71=3;
    bool grid72=false;
    Buffer descriptors;
    START
    if(pack71) {
        if(detail72) CUDA_CHECK(hipEventRecord(marks72[1],stream));
        if(detail72) CUDA_CHECK(hipEventRecord(marks72[2],stream));
        if(detail72) CUDA_CHECK(hipEventRecord(marks72[3],stream));
        if(detail72) CUDA_CHECK(hipEventRecord(marks72[4],stream));
        END
    }
}
template<class F> void reject(F fn) {
    try { fn(); } catch(const char *) { return; }
    assert(false);
}
int main(int argc,char **argv) {
    assert(argc==3);
    const bool enabled=atoi(argv[1]);
    assert(q4r_moe72_enabled()==enabled);
    for(int n=17;n<=4096;++n) for(bool active:{false,true}) grid(n,active,atoi(argv[2]));
    trace(false,true);trace(true,false);
    assert(!(created|recorded|released|fences|copies));
    trace(true,true);
    assert(created==(enabled?6:0) && created==recorded && recorded==released);
    assert(fences==int(enabled) && copies==int(enabled));
    trace(true,true); // Third eligible invocation is not sampled.
    assert(fences==int(enabled));
    constexpr int cc=GGML_CUDA_CC_OFFSET_AMD+0x1151;
    observe(false,true,true,4,cc);
    observe(true,true,false,2,cc-1);
    control(6,512);control(7,512);control(5,128);
    assert(fences==int(enabled) && copies==int(enabled));
    observe(true,true,true,4,cc);
    observe(true,false,false,2,cc);
    assert(fences==3*int(enabled) && copies==3*int(enabled));
    if(!enabled) return 0;
    float times[4]={};
    Buffer b;
    reject([&]{q4r_moe72_lists(b.get(),4,17,3,3,times);});
    b.data[0]=1;b.data[1]=4;
    reject([&]{q4r_moe72_lists(b.get(),5,17,3,3,times);});
    b=Buffer{};b.data[5]|=1u<<24;
    reject([&]{q4r_moe72_lists(b.get(),5,17,3,3,times);});
    b=Buffer{};b.data[5]-=1u<<25;
    reject([&]{q4r_moe72_lists(b.get(),5,17,3,3,times);});
    // Aggregate live rows still sum to 170, but 48 physical slots are duplicated.
    b=Buffer{};b.data[3]-=64u<<9;
    reject([&]{q4r_moe72_lists(b.get(),5,17,3,3,times);});
    uint32_t full[322]={320,0};
    for(int j=0;j<320;++j) full[2+j]=j|((64*j)<<9)|(63u<<25);
    q4r_moe72_lists(full,320,2048,96,192,times);
    q4r_q8_reuse_job jobs[40]={};
    for(int i=0;i<10;++i) {
        jobs[i].count=4; jobs[i].expert=i%8;
        for(int j=0;j<4;++j) jobs[i].slot[j]=i+10*j;
    }
    q4r_moe72_jobs(jobs,4,512,"w1");
    q4r_moe72_jobs(jobs,4,96,"w2");
    jobs[0].slot[2]=30;
    reject([&]{q4r_moe72_jobs(jobs,4,512,"w1");});
    jobs[0].slot[2]=20;jobs[0].count=3;
    reject([&]{q4r_moe72_jobs(jobs,4,512,"w1");});
    jobs[0].count=4;jobs[0].expert=512;
    reject([&]{q4r_moe72_jobs(jobs,4,512,"w1");});
    jobs[0].expert=1;
    reject([&]{q4r_moe72_jobs(jobs,2,512,"w1");});
}
"""


def verify(s):
    assert s.count('native=1')==1
    for line in [
        'route=w1 rows=6 check=0 enqueue=1 capture=0 calls=1 native=1',
        'route=w2 rows=4 check=1 enqueue=1 capture=0 calls=2 pair=1 grid=96',
        'route=w1 rows=2 check=1 enqueue=1 capture=0 calls=1 pair=0 grid=1024',
        'h1=0 h2=10 h3=0 h4=0 groups=20480 busy=10240 weight_reuse=10',
        'list=long tiles=2 full=1 live=112 slots=112 j16=0 j32=0 j48=1 j64=1 groups=96 busy=64 passes=1 last_groups=64 list_us=1000.000',
        'list=short tiles=3 full=0 live=58 slots=64 j16=2 j32=1 j48=0 j64=0 groups=18 busy=18 passes=1 last_groups=18 list_us=5000.000',
        'groups=3072 busy=3072 passes=4 last_groups=1024',
        'groups=1152 busy=1152 passes=2 last_groups=768',
        'groups=1152 busy=0 passes=0 last_groups=0',
        'distinct=8 multi=8 repeated=32 jobs=10 h1=0 h2=0 h3=0 h4=10 groups=20480 busy=5120 weight_reuse=30',
        'groups=3840 busy=960 weight_reuse=30',
    ]:
        assert line in s, line


def main():
    if len(sys.argv)>1:
        for unit in gen.PINS:
            text=(Path(sys.argv[1])/(unit+'.cu')).read_bytes().decode()
            op=getattr(gen,unit)
            out=op(text)
            assert out.count('Q4R_MOE72 phase=')>=3
            for drift in [text+' ',out]:
                try:
                    op(drift)
                except ValueError:
                    continue
                raise AssertionError('drift accepted')
            if unit=='mmq':
                assert all(out.count('hipEventRecord(marks72[%d]'%i)==1 for i in range(6))
                assert out.index('q4r_moe72_lists(host72') < out.index('if (scan68) {\n                    w1_lists60<<<')
                assert 'const bool pack69=scan68 && p269;' in out and 'const bool scan68=split67 && q4r68_enabled();' in out
        print('PASS pinned Test71 adapters + drift')
    gate=(here.parent/'test67/experts67_check.cuh').read_text()
    gate=gate[gate.index('static bool q4r67_trial'):gate.index('static bool q4r67_check')]
    src=mock+gate+hip69.flag+gen.COMMON+gen.TILES+gen.JOBS
    src+=driver.replace('GRID',gen.GRID).replace('OBSERVE',gen.OBSERVE).replace('NATIVE',gen.NATIVE).replace('START',gen.START).replace('END',gen.END)
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'test'
        subprocess.run(['g++','-std=c++17','-Wall','-Wextra','-Werror','-O1','-fsanitize=undefined',
                        '-fno-sanitize-recover=all','-x','c++','-','-o',str(path)],input=src,text=True,check=True,timeout=60)
        env={k:v for k,v in os.environ.items() if not k.startswith('Q4R_')}
        env.update(Q4R_MOE72='1',Q4R_TEST72='1',Q4R_GRID72='1')
        cases=[({},1,1),({'Q4R_GRID72':'0'},1,0),({'Q4R_GRID72':None},1,0),
               ({'Q4R_COMPAT45':'1'},0,0),({'Q4R_PROFILE':'0'},0,0)]
        cases+=[({key:'0'},0,0) for key in ['Q4R_MOE72']+['Q4R_TEST%d'%i for i in range(67,73)]]
        cases+=[({key:None},0,0) for key in ['Q4R_MOE72','Q4R_TEST72']]
        for flags,active,wide in cases:
            e={k:v for k,v in {**env,**flags}.items() if v is not None}
            r=subprocess.run([str(path),str(active),str(wide)],env=e,text=True,capture_output=True,timeout=15,check=True)
            if active:
                verify(r.stderr)
            else:
                assert not r.stderr
        print('PASS',len(cases),'profiles x 4080 widths x 2 paths, mock events, lists, jobs, 9 invalid states')


if __name__=='__main__':
    main()
