#include "compact.hpp"
#include "../expert_plan/expert_plan.hpp"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <random>
#include <vector>
int main(){
    std::mt19937 rng(1151);int cases=0;
    for(int t=2;t<=8;++t)for(int style=0;style<4;++style)for(int rep=0;rep<128;++rep){
        int n=t*8,c=t==2?2:t<=4?4:8;
        std::vector<int>ids(n),flags(n),active(n,-1);
        for(int i=0;i<n;++i)ids[i]=style==0?int(rng()%256):style==1?i%8:style==2?int(rng()%3):0;
        uint32_t masks[256][3]{};
        for(int i=0;i<n;++i)masks[ids[i]][i/32]|=uint32_t(1)<<(i%32);
        for(int i=0;i<n;++i){
            auto expected=q4r_plan::scan(ids.data(),8,t,i,c,8);
            q4r_plan::Job actual;std::memset(&actual,0xa5,sizeof(actual));
            int count=n<=32?q4r_plan::write_mask<1>(masks[ids[i]],ids[i],i,c,&actual):
                q4r_plan::write_mask<2>(masks[ids[i]],ids[i],i,c,&actual);
            assert(count==expected.count&&std::memcmp(&actual,&expected,sizeof(actual))==0);
            flags[i]=count>0;
        }
        int groups=q4r_compact::prefix(flags.data(),n);
        for(int i=0;i<n;++i)if(flags[i])active[q4r_compact::prefix(flags.data(),i)]=i;
        for(int i=1;i<groups;++i)assert(active[i-1]<active[i]);
        for(int i=groups;i<n;++i)assert(active[i]==-1);
        for(int rows:{128,512})for(int blocks:{1,160,320}){
            std::vector<int>seen(n*rows,0);
            for(int block=0;block<blocks;++block)for(int task=block;task<groups*rows;task+=blocks){
                int s=q4r_compact::task_slot(task,rows,active.data());
                int r=q4r_compact::task_row(task,rows);
                assert(s>=0&&s<n&&flags[s]&&r>=0&&r<rows);
                assert(seen[s*rows+r]++==0);
            }
            for(int i=0;i<n;++i)for(int r=0;r<rows;++r)assert(seen[i*rows+r]==flags[i]);
        }
        // Sentinel must never index the routed array; all shared rows exactly once.
        for(int rows:{128,512})for(int blocks:{1,160,320}){
            std::vector<int>seen((n+1)*rows,0);
            for(int block=0;block<blocks;++block)for(int task=block;task<(groups+1)*rows;task+=blocks){
                int s=q4r_compact::task_slot_shared(task,rows,active.data(),groups,n);
                int r=q4r_compact::task_row(task,rows);
                assert(s>=0&&s<=n&&(s==n||flags[s])&&r>=0&&r<rows);
                assert(seen[s*rows+r]++==0);
            }
            for(int i=0;i<=n;++i)for(int r=0;r<rows;++r)assert(seen[i*rows+r]==(i==n?1:flags[i]));
        }
        ++cases;
    }
    assert(cases==3584);std::printf("Q4R_EXPERT_COMPACT_HOST cases=%d grid_checks=%d shared_grid_checks=%d PASS\n",cases,cases*6,cases*6);
}
