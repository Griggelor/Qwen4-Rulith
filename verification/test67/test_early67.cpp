#include "early67.h"
#include <cassert>
#include <future>
#include <cstdio>
#include <vector>
#include <numeric>
using namespace early67;
using matrix=std::vector<float>;
// Deterministic sparse products across the real output dimensions.
matrix project(const matrix& x,int rows,int offset){
    matrix y;
    for(size_t p=0;p<x.size();p+=3072) for(int j=0;j<rows;++j)
        y.push_back(x[p+(j+offset)%3072]*.25f+x[p+(6143-j+offset)%3072]);
    return y;
}
struct executor {
    matrix x,saved,r,l,s;
    std::future<void> worker;
    int phase=0,stop=-1,joins=0;
    bool committed=false;
    bool cancelled()const{return stop==phase;}
    bool ok()const{return stop!=4;}
    void snapshot(int t){assert(x.size()==size_t(t)*3072);saved=x;}
    void fork(){phase=1;}
    void enqueue_router_and_latent(){
        worker=std::async(std::launch::async,[this]{
            r=project(saved,512,1);
            l=project(saved,768,2);
        });
    }
    void mixer(){
        if(stop==5)throw 5;
        for(auto& a:x) a*=2;
        phase=2;
    }
    void shared(){s=project(x,4096,3);phase=3;}
    void join() noexcept {if(worker.valid())worker.wait();++joins;}
    void consume(){assert(joins==1);committed=true;}
};
int main(){
    region active[]={{4096,49152},{100000,120000}};
    for(int t=1;t<=4;++t){
        plan p{};
        p.t=t;p.live=active;p.count=2;p.workspace=16384;p.budget=100000;
        p.owned={262144,p.elements()*4+p.workspace};p.shortcut={4096,size_t(4*3072*t)};
        for(int stop=-1;stop<=5;++stop) {
            executor e;
            e.stop=stop;
            e.x.resize(t*3072);
            std::iota(e.x.begin(),e.x.end(),1.f);
            matrix original=e.x;
            try {assert(run(p,e)==(stop==-1));assert(stop!=5);} catch(int i){assert(i==stop);}
            assert(e.joins==(stop==0?0:1) && e.committed==(stop==-1));
            if(e.committed) {
                assert(e.r==project(original,512,1) && e.l==project(original,768,2));
                for(auto& a:original) a*=2;
                assert(e.s==project(original,4096,3));
            }
        }
        for(int k=0;k<14;++k){
            plan q=p;
            switch(k){
            case 0:q.t=5;break;case 1:q.t=0;break;case 2:q.crop=true;break;case 3:q.replay=true;break;
            case 4:q.capture=true;break;case 5:q.adapter=true;break;case 6:q.exclusive=false;break;
            case 7:q.other_side_work=true;break;case 8:q.owned.begin=4096;break;case 9:q.owned.begin=102400;break;
            case 10:--q.owned.bytes;break;case 11:q.budget=1;break;case 12:q.owned.begin=UINTPTR_MAX-255;break;
            case 13:q.width=4096;break;
            }
            executor e;assert(!run(q,e) && e.joins==0);
        }
    }
    puts("PASS67 offline early router and latent, join, shared dependency, 56 guard checks, no live HIP");
}
