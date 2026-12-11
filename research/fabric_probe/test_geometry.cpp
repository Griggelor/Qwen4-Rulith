#include "geometry.hpp"
#include <iostream>
#include <vector>
using namespace q4r_fabric;
int main(){
    size_t cells=0;
    for(uint32_t n:{256u,1024u,8192u,65536u})for(uint32_t groups:{1u,3u,160u,640u})
    for(uint32_t stride:{1u,17u,257u}){
        validate(n,groups,stride);
        std::vector<uint8_t> seen(n);
        for(uint32_t i=0;i<n;++i){auto j=(i*stride)&(n-1);if(seen[j]++)return 1;}
        Result r;for(uint32_t g=0;g<groups;++g)r=combine(r,block(n,groups,stride,g));
        if(!same(r,total(n)))return 1;
        for(uint32_t epoch:{1u,2u,7u}){
            Result changed;for(uint32_t g=0;g<groups;++g)changed=combine(changed,block(n,groups,stride,g,epoch));
            if(!same(changed,total(n,epoch))||same(changed,r))return 1;
        }
        ++cells;
    }
    for(uint32_t stride:{0u,2u,259u}){bool rejected=false;try{validate(256,1,stride);}catch(const std::invalid_argument&){rejected=true;}if(!rejected)return 1;}
    std::cout<<"Q4R_FABRIC_HOST PASS cells="<<cells<<"\n";
}
