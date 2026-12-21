#include "prefill54.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <random>
#include <limits>
#include <algorithm>
int main() {
    using prefill54::plan;
    int count=0, eligible=0;
    for (int rows: {1,6,7,15,16,17,32,63,64,127,128,255,256,257,512,1024,2048,4096,8192,8193})
    for (int cells: {512,2048,4096,16384,65536,131072,262144,524288,1048576})
    for (int k: {128,255,256,512,1024,2048,4096})
    for (int heads: {0,1,16,24,32,257}) {
        ++count;
        const auto band=plan(rows,cells,k,heads);
        if (!band) continue;
        ++eligible;
        assert(rows>=7 && rows<=8192 && cells>=2*k && cells>=rows && heads>0 && heads<=256 && k%256==0);
        assert(band<=rows && band<=256 && (rows+band-1)/band<=32);
        assert(band*(8LL*cells+16*k+8*256*heads)<=(64LL<<20));
        int64_t done=0;
        for(int64_t start=0;start<rows;start+=band) {
            assert(start==done);
            done+=std::min<int64_t>(rows-start,band);
        }
        assert(done==rows);
    }
    assert(plan(INT64_MAX,17,1,1)==0 && plan(7,INT64_MAX,256,1)==0);
    assert(plan(2048,16384,2048,24)==256 && plan(2048,262144,2048,24)==0);
    printf("PASS plan54 cases=%d admissible=%d\n",count,eligible);

    // Independent scalar oracle and simulated 128-thread mapping including tails and holes.
    int trials=0, skipped=0;
    std::mt19937 rng(54);
    for (int n: {1,2,7,15,16,17,31,32,33,127,256})
    for (int m: {1,15,63,64,65,127,128,129,513})
    for (int mode=0;mode<7;++mode) {
        ++trials;
        std::vector<uint16_t> mask(n*m,0xfc00);
        for (int r=0;r<n;r++) for (int c=0;c<m;c++) {
            if ((mode==1 && r>=c) || (mode==2 && (rng()%31==0)) || mode==3) mask[r*m+c]=0;
        }
        if (mode>=4) mask.back()=mode==4 ? 0x7e00 : mode==5 ? 0x7c00 : 0xfbff;
        std::vector<int> coverage(n*m);
        for (int y=0;y<n;y+=16) for (int x=0;x<m;x+=64) {
            bool live=false, oracle=false;
            for (int r=y;r<std::min(n,y+16);r++) for (int c=x;c<std::min(m,x+64);c++)
                oracle |= mask[r*m+c]!=0xfc00;
            for (int tid=0;tid<128;tid++) {
                int col=x+tid%64;
                for(int row=y+tid/64;row<y+16 && row<n && col<m;row+=2) {
                    live |= mask[row*m+col]!=0xfc00;
                    ++coverage[row*m+col];
                }
            }
            assert(live==oracle);
            skipped+=!live;
        }
        for (int x:coverage) assert(x==1);
    }
    assert(skipped);
    printf("PASS mask54 trials=%d fully_masked_tiles=%d\n",trials,skipped);
}
