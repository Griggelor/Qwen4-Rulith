// CPU mirror of the new split/filter/merge. Oracle never prunes or partitions.
#include <cstdint>
#include <cassert>
#include <algorithm>
#include <vector>
#include <numeric>
#include <random>
#include <cstdio>
using namespace std;
using u=uint32_t;
using ids=vector<int>;
constexpr int K=2048;
ids select67(const vector<u>& a,const ids& in,bool prune) {
    u lo=~0u;
    const int n=int(in.size());
    if(prune) for(int lane=0;lane<1024;++lane){
        u first=0,second=0;
        for(int p=lane;p<n;p+=4096) {
            u x=a[in[p]];
            second=max(second,min(first,x));
            first=max(first,x);
        }
        lo=min(lo,second);
    } else lo=0;
    u prefix=0, mask=0, desired=K;
    for(int s=24;s>=0;s-=8) {
        u h[256]={};
        for(auto id:in) if(a[id]>=lo && (a[id]&mask)==prefix) ++h[(a[id]>>s)&255];
        int b=255;
        while(b>=0 && h[b]<desired) desired-=h[b--];
        assert(b>=0);
        prefix|=u(b)<<s;
        mask|=255u<<s;
    }
    ids out(K,-1);
    u above=0,equal=0;
    for(int t=0;t<n;t+=1024) {
        u ranks[32],sum=0;
        for(int w=0;w<32;++w) {
            ranks[w]=sum;
            for(int j=t+w*32;j<min(t+w*32+32,n);++j)
                sum+=(a[in[j]]>prefix)+((a[in[j]]==prefix)<<16);
        }
        const u start=above+min(equal,desired),limit=desired-min(equal,desired);
        for(int w=0;w<32;++w) {
            u r=ranks[w];
            for(int j=t+w*32;j<min(t+w*32+32,n);++j) {
                u value=a[in[j]],pos=start+(r&65535u)+min(limit,r>>16);
                if(value>prefix || (value==prefix && (r>>16)<limit)) {
                    assert(pos<K && out[pos]<0);
                    out[pos]=in[j];
                }
                r+=(value>prefix)+((value==prefix)<<16);
            }
        }
        above+=sum&65535u;equal+=sum>>16;
    }
    assert(above+min(equal,desired)==K && is_sorted(out.begin(),out.end()));
    return out;
}
int main() {
    mt19937 rng(67);
    int tests=0;
    const u special[]={0xffffffff,0xfffffffe,0xff800000,0x80000000,0,0x7f800000,0x7fc00000};
    for(int n:{65536,65537,98305,131071,131072,131073,134073,196609,262143,262144}) {
        for(int kind=0;kind<9;++kind) {
            ids order(n);
            iota(order.begin(),order.end(),0);
            vector<u> a(n);
            for(int i=0;i<n;++i) {
                u bits=special[i%7];
                u x=kind==0?0:kind==1?~0u:kind==2?rng()%5:kind==3?rng():kind==4?u(i):kind==5?u(n-i):
                    kind==6?((bits&0x80000000u)?~bits:bits|0x80000000u):kind==7?(i%4096<1024?7:2):u(i>n-2300?375:2);
                a[i]=n<=131072?max(x,1u):x;
            }
            ids ref=order;
            partial_sort(ref.begin(),ref.begin()+K,ref.end(),[&](int i,int j){return a[i]==a[j]?i<j:a[i]>a[j];});
            ref.resize(K);sort(ref.begin(),ref.end());
            for(bool prune:{false,true}) {
                ids got;
                int parts=n>131072?2:1;
                for(int p=0;p<parts;++p){
                    ids v=select67(a,ids(order.begin()+n*p/parts,order.begin()+n*(p+1)/parts),prune);
                    got.insert(got.end(),v.begin(),v.end());
                }
                if(parts==2) got=select67(a,got,false);
                assert(got==ref); ++tests;
            }
        }
    }
    printf("PASS67 %d exact index selections incl. signed zero, NaN payloads, split ties, partial waves\n",tests);
}
