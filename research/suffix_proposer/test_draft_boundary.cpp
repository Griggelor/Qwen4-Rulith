#include "draft_boundary.hpp"
#include <iostream>
using namespace q4r;
static void require(bool b){if(!b)throw std::runtime_error("authoritative boundary");}
int main(){
    DraftBoundary b(2,262144,2,64,8);
    std::vector<int32_t> h[2];
    size_t checks=0;
    for(int s=0;s<2;++s){for(int i=0;i<100;++i)h[s].push_back((i+s)%11);b.begin(s,h[s]);}
    for(int i=0;i<600;++i)for(int s=0;s<2;++s){
        auto& p=h[s];int32_t last=(i+s)%11;
        if(i%13==0)p[3]^=1; // equal-length middle edit
        if(i%17==0)p.erase(p.begin(),p.begin()+3);
        if(i%19==0)p.resize(20);
        if(i%23==0)b.begin(s,p);
        int cap=i%8+1;
        std::vector<int32_t> expected,d;
        SuffixIndex oracle;auto committed=p;committed.push_back(last);oracle.rebuild(committed);
        expected=oracle.propose(2,64,cap).tokens;
        require(b.draft(s,&p,p.size(),last,cap,false,d)&&d==expected);++checks;
        // Never feed d back by assumption: authoritative history may accept
        // some, all, none, or add tokens without a draft invocation.
        p.push_back(last);
        int accept=std::min(int(d.size()),i%5);
        p.insert(p.end(),d.begin(),d.begin()+accept);p.push_back(99+s);
        if(i%29==0){d.clear();require(!b.draft(s,&p,p.size()+1,last,cap,false,d));}
        if(i%31==0){d.clear();require(!b.draft(s,&p,p.size(),last,cap,true,d));}
        if(i%37==0){d.clear();require(!b.draft(s,&p,p.size(),last,0,false,d));}
    }
    std::vector<int32_t> p{1,2,-1,4},d;
    require(!b.draft(0,&p,p.size(),5,8,false,d));p[2]=3;
    require(b.draft(0,&p,p.size(),5,8,false,d));
    d.clear();require(!b.draft(0,nullptr,0,1,8,false,d));
    std::cout<<"Q4R_SUFFIX_DRAFT_BOUNDARY PASS cases="<<checks<<"\n";
}
