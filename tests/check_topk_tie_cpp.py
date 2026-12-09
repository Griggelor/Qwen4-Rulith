"""Exact admission helpers and independent ordered tie gather simulation."""
import json,subprocess,tempfile
from pathlib import Path
src=json.loads((Path(__file__).resolve().parents[1]/"instrumentation/topk_tie_scan.json").read_bytes())["edits"][1]["after"]
src=src[src.index("static __host__"):src.index("template <int BLOCK")]
code=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#define __host__
#define __device__
#define GGML_CUDA_CC_IS_RDNA3_5(cc) ((cc)==1151)
'''+src+r'''
int main(){
    int shapes=0;
    for(int cc:{1151,1100})for(int wave:{32,64})for(int bs:{256,512,1024})
    for(int cols:{8191,8192,16384,50001,65536,65537})for(int rows:{0,1,2,4,8,9})
    for(int k:{511,512,513,2048})for(bool on:{false,true}){
        bool expected=on&&cc==1151&&wave==32&&bs==1024&&cols>=8192&&cols<=65536&&rows>=1&&rows<=8&&k==512;
        assert(q4r_topk_tie_shape(cc,wave,bs,cols,rows,k,on)==expected);++shapes;
    }
    for(int i:{8,15,16,24,64})for(int d:{0,127,128,512})for(int eq:{0,127,128,512,1023,1024,65536})
        assert(q4r_topk_tie_scan(i,d,eq)==(i>=16&&d>=128&&eq>d&&eq>=1024));
    std::mt19937 rng(1601);int cases=0,active=0;
    for(int n:{8192,15361,16384,24577,32768,50001,65535,65536})
    for(int distribution=0;distribution<6;++distribution)for(int repeat=0;repeat<12;++repeat){
        const int items=(n+1023)/1024;std::vector<uint32_t> key(n);
        for(int i=0;i<n;++i){
            if(distribution==0)key[i]=1;
            else if(distribution==1)key[i]=i%16?2:1;
            else if(distribution==2)key[i]=i>n/2?4:1;
            else if(distribution==3)key[i]=rng()%8+1;
            else if(distribution==4)key[i]=rng()%65535+1;
            else key[i]=i%31==0?UINT32_MAX:1;
        }
        auto sorted=key;std::nth_element(sorted.begin(),sorted.begin()+511,sorted.end(),std::greater<uint32_t>());
        uint32_t thr=sorted[511];int greater=0;
        std::vector<int> equal;
        for(int i=0;i<n;++i){greater+=key[i]>thr;if(key[i]==thr)equal.push_back(i);}
        int desired=512-greater;assert(desired>0&&desired<=int(equal.size()));
        std::vector<int> want(equal.begin(),equal.begin()+desired),got(desired,-1);
        // Model the exact GPU layout and two exclusive scans, not its
        // float ordering or GPU scheduling. Simulated per-lane ballots.
        std::vector<std::vector<int>> counts(32,std::vector<int>(items));
        for(int i:equal)++counts[(i%1024)/32][i/1024];
        std::vector<int> hist(items);int carry=0;
        for(int j=0;j<items;++j){
            int total=0;
            for(int w=0;w<32;++w){int c=counts[w][j];counts[w][j]=total;total+=c;}
            hist[j]=carry;carry+=total;
        }
        for(int j=0;j<items;++j)for(int w=0;w<32;++w){
            int rank=hist[j]+counts[w][j];
            for(int l=0;l<32;++l){
                int col=j*1024+w*32+l;
                if(col<n&&key[col]==thr){if(rank<desired){assert(got[rank]==-1);got[rank]=col;}++rank;}
            }
        }
        assert(got==want);
        active+=q4r_topk_tie_scan(items,desired,int(equal.size()));++cases;
    }
    assert(active>0&&active<cases);
    printf("top-k tie scan: %d admission cases, %d ordered tie fixtures (%d eligible) PASS\n",shapes,cases,active);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
