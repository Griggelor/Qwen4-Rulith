#pragma once
#include <array>
#include <cstdint>
#include <algorithm>
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__ __forceinline__
#else
#define Q4R_HD inline
#endif
namespace q4r_rank {
constexpr int words=2048,group_words=8,groups=256,selected=512;
Q4R_HD unsigned pop(uint32_t x){
#if defined(__HIP_DEVICE_COMPILE__)
    return __popc(x);
#else
    unsigned n=0;while(x){x&=x-1;++n;}return n;
#endif
}
Q4R_HD int group_count(const uint32_t* bits,int group){
    int n=0;for(int w=0;w<group_words;++w)n+=pop(bits[group*group_words+w]);return n;
}
Q4R_HD int rank(const uint32_t* bits,const int* base,int id){
    int word=id/32,group=word/group_words,n=base[group];
    for(int w=group*group_words;w<word;++w)n+=pop(bits[w]);
    return n+pop(bits[word]&((uint32_t(1)<<(id%32))-1u));
}
#ifndef __HIP_DEVICE_COMPILE__
// Host oracle for rank math; not a GPU synchronization model.
inline bool ordered_ids(const std::array<int,selected>&ids,int nb,std::array<int,selected>&out){
    std::array<uint32_t,words> bits{};std::array<int,groups> base{};
    bool invalid=nb<selected||nb>65536;
    for(int id:ids){
        if(id<0||id>=nb||id>=65536){invalid=true;continue;}
        auto mask=uint32_t(1)<<(id%32);
        if(bits[id/32]&mask)invalid=true;
        bits[id/32]|=mask;
    }
    if(invalid){out=ids;std::sort(out.begin(),out.end());return false;}
    int prefix=0;
    for(int g=0;g<groups;++g){base[g]=prefix;prefix+=group_count(bits.data(),g);}
    for(int id:ids)out[rank(bits.data(),base.data(),id)]=id;
    return true;
}
#endif
}
#undef Q4R_HD
