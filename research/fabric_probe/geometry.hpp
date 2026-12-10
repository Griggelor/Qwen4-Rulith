#pragma once
#include <cstdint>
#include <stdexcept>
namespace q4r_fabric {
constexpr uint32_t threads=256;
inline void validate(uint32_t words,uint32_t groups,uint32_t stride){
    if(words<256||words>(1u<<25)||(words&(words-1))||groups==0||groups>640||!(stride&1)||stride>257)
        throw std::invalid_argument("fabric geometry");
}
inline uint32_t value(uint32_t i){return (i*1664525u+1013904223u)^(i>>7);}
struct Result {uint32_t sum=0,xorv=0,count=0;};
inline bool same(Result a,Result b){return a.sum==b.sum&&a.xorv==b.xorv&&a.count==b.count;}
inline Result combine(Result a,Result b){return {a.sum+b.sum,a.xorv^b.xorv,a.count+b.count};}
inline Result total(uint32_t words){
    Result r;for(uint32_t i=0;i<words;++i){auto v=value(i);r=combine(r,{v,v,1});}return r;
}
inline Result block(uint32_t words,uint32_t groups,uint32_t stride,uint32_t group){
    Result r;
    for(uint32_t start=group*threads;start<words;start+=groups*threads){
        for(uint32_t j=start;j<words&&j<start+threads;++j){
            auto v=value((j*stride)&(words-1));r=combine(r,{v,v,1});
        }
    }
    return r;
}
}
