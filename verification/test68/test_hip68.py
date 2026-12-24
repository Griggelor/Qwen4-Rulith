"""Simulate the device descriptor kernel lane by lane with a coroutine per lane.
Requires a C++20 compiler only for the test. The HIP payload stays C++17.
"""
from pathlib import Path
import tempfile, subprocess, re
here=Path(__file__).resolve().parent
device=(here/'hip68.cuh').read_text(encoding='utf-8')
code=(here/'hip68.py').read_text(encoding='utf-8')
expression,=re.findall(r"'(row=\(blockIdx.x>>2\)\*I, col=.+?)'",code)
assert 'q4r68_qkv<<<dim3(528,ne11/512)' in code
assert 'i+int(gridDim.y)<total' in code
assert 'scan68 && !check67 ? capacity+2' in code
assert 'const int head68=scan68 ? 0 : capacity' in code
assert 'routes, min_width, head68, split60' in code
assert 'descriptors.get(),head68,dst67,routes' in code
assert code.index('q4r68_event::scan,check67') < code.index('w1_lists60<<<1,512,0,stream>>>')
body=device[device.index('static __device__'):device.index('#else')]
assert body.count('__syncthreads();')==2
body=body.replace('static __global__ void q4r68_lists','static Fiber q4r68_lists')+'#endif\n}\n'
driver=r"""
#include <algorithm>
#include <cassert>
#include <coroutine>
#include <cstdint>
#include <random>
#include <vector>
#include <iostream>
using namespace std;
struct Fiber {
    struct promise_type {
        Fiber get_return_object(){return {coroutine_handle<promise_type>::from_promise(*this)};}
        suspend_always initial_suspend(){return {};}
        suspend_always final_suspend() noexcept {return {};}
        void return_void(){}
        void unhandled_exception(){abort();}
    };
    coroutine_handle<promise_type> h;
};
struct {int x;} threadIdx;
static int phase;
#define __device__
#define __forceinline__ inline
#define __shared__ static
#define __syncthreads() co_await suspend_always{}
#define RDNA3_5 1
#define AMD_WMMA_AVAILABLE 1
namespace q4r_w1_60 {
    int tails(int n){return (n&63)>0 && (n&63)<=32;}
    int queue_index(int d,int s,int l,bool t){return t?l+s:d-s;}
}
// Lanes run in ascending order between barriers. Retain the pre-shuffle
// value from each lane at each separate shuffle instruction.
static uint32_t __shfl_up(uint32_t x,int d,int width) {
    static uint32_t state[2][17][512];
    const int e=threadIdx.x;
    assert(width==32 && phase<2 && d>0 && d<=16 && !(d&(d-1)));
    state[phase][d][e]=x;
    return (e&31)<d ? x : state[phase][d][e-d];
}
@DEVICE@
static void test(vector<int> ns) {
    int32_t bounds[513]{};
    vector<uint32_t> longs,shorts;
    for(int e=0;e<512;++e) {
        bounds[e+1]=bounds[e]+ns[e];
        for (int j=0;j*64<ns[e];++j)
            (ns[e]-j*64<=32?shorts:longs).push_back(uint32_t(e)|(uint32_t(j)<<16));
    }
    const int n=bounds[512],grid=(n+63)/64,cap=min(n,grid+511);
    vector<uint32_t> out(cap+4,UINT32_MAX);
    vector<Fiber> lanes;
    for(int i=0;i<512;++i) lanes.push_back(q4r68_lists(bounds,out.data()+1));
    for (phase=0;phase<=2;++phase) for(int e=0;e<512;++e) {
        threadIdx.x=e;
        auto h=lanes[e].h;
        assert(!h.done());
        h.resume();
        assert(h.done()==(phase==2));
        if(phase==2) h.destroy();
    }
    assert(out.front()==UINT32_MAX && out.back()==UINT32_MAX);
    assert(out[1]==longs.size() && out[2]==shorts.size() && out[1]+out[2]<=unsigned(cap));
    int offset=3;
    for(const auto* queue:{&longs,&shorts}) {
        const int count=int(queue->size());
        vector<int> visited(count);
        for (int y=0;y<grid;++y) for(int j=y;j<count;j+=grid) {
            assert(out[offset+j]==queue->at(j) && visited[j]++==0);
            assert((j+grid<count)==(j/grid+1 <= (count-y-1)/grid));
        }
        for(int v:visited) assert(v==1);
        offset+=count;
    }
    for(int j=offset;j<cap+4;++j) assert(out[j]==UINT32_MAX);
}
int main() {
    constexpr int I=128,J=128;
    for(int n:{512,1024,2048}) {
        vector<int> seen(132*(n/128));
        for(int y=0;y<n/512;++y) for(int x=0;x<528;++x) {
            struct {int x,y;} blockIdx{x,y};
            const int @EXPR@;
            assert(row>=0 && row<16896 && col>=0 && col<n && row%128==0 && col%128==0);
            assert(seen.at((col/128)*132+row/128)++==0);
        }
        for(int v:seen) assert(v==1);
    }
    mt19937 gen(1151);
    for(int rows=17;rows<=2048;++rows) {
        vector<int> ns(512);
        const int active=1+(gen()%512);
        for(int j=0;j<rows*10;++j) ++ns[gen()%active];
        shuffle(ns.begin(),ns.end(),gen);
        test(ns);
    }
    for(int t:{0,1,16,17,31,32,33,48,49,63,64,65,96,97,128,129,2048}) {
        vector<int> ns(512);
        int n=20480;
        for(int j=0;j<511 && n;++j) { ns[j]=min(n,t); n-=ns[j]; }
        ns.back()=n;
        test(ns);
    }
    cout<<"PASS68 3 P1 tile bijections, 2049 P2 packed scans and persistent queues"<<endl;
}
"""
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'kernel.cpp'
    src.write_text(driver.replace('@DEVICE@',body).replace('@EXPR@',expression),encoding='utf-8')
    exe=Path(d)/'sim'
    subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-Wno-unknown-pragmas',
                    '-fsanitize=undefined','-fno-sanitize-recover=all',str(src),'-o',str(exe)],check=True)
    subprocess.run([exe],check=True)
