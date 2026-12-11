#pragma once
#include <cstdint>
#if defined(__HIPCC__)
#define Q4R_HD __host__ __device__
#else
#define Q4R_HD
#endif
namespace q4r_plan {
constexpr int max_experts=512, max_slots=80, words=3;
struct Job { int count,expert,slot[8]; };
static_assert(sizeof(Job)==40,"job ABI");
Q4R_HD inline unsigned pop(uint32_t x) {
#if defined(__HIP_DEVICE_COMPILE__)
    return __popc(x);
#else
    unsigned n=0;while(x){x&=x-1;++n;}return n;
#endif
}
Q4R_HD inline int first(uint32_t x) {
#if defined(__HIP_DEVICE_COMPILE__)
    return __ffs(x)-1;
#else
    int n=0;while(!(x&1)){x>>=1;++n;}return n;
#endif
}
Q4R_HD inline Job scan(const int32_t *ids,int stride,int tokens,int slot,int capacity,int picks) {
    Job job{};
    if(slot<0||slot>=tokens*picks)return job;
    const int expert=ids[(slot/picks)*stride+slot%picks];
    int earlier=0;
    for(int i=0;i<slot;++i)earlier+=ids[(i/picks)*stride+i%picks]==expert;
    if(earlier%capacity)return job;
    job.expert=expert;
    for(int i=slot;i<tokens*picks&&job.count<capacity;++i)
        if(ids[(i/picks)*stride+i%picks]==expert)job.slot[job.count++]=i;
    return job;
}
// All words must be initialized and populated before reading. A bit is
// assigned to the original flattened slot, never to a reordered pick.
template<int W=words>
Q4R_HD inline Job from_mask(const uint32_t *mask,int expert,int slot,int capacity) {
    static_assert(W>=1&&W<=words,"mask word count");
    Job out{};
    const int w=slot/32,b=slot%32;
    const uint32_t lower=(uint32_t(1)<<b)-1;
    unsigned earlier=0;
    for(int k=0;k<w;++k)earlier+=pop(mask[k]);
    earlier+=pop(mask[w]&lower);
    if(earlier%capacity)return out;
    out.expert=expert;
    for(int k=w;k<W&&out.count<capacity;++k){
        uint32_t bits=mask[k];
        if(k==w)bits&=~lower;
        while(bits&&out.count<capacity){
            out.slot[out.count++]=32*k+first(bits);
            bits&=bits-1;
        }
    }
    return out;
}
// Write directly into the caller's job storage; no returned or temporary
// aggregate, no local dynamically indexed slot array. All ten int fields
// defined even for an empty job. One writer per job; caller owns lifetime.
template<int W=words,class J>
Q4R_HD inline int write_mask(const uint32_t*mask,int expert,int slot,int capacity,J* out) {
    static_assert(W>=1&&W<=words,"mask word count");
    out->count=0;out->expert=0;
    for(int j=0;j<8;++j)out->slot[j]=0;
    const int w=slot/32,b=slot%32;
    const uint32_t lower=(uint32_t(1)<<b)-1;
    unsigned earlier=0;
    for(int k=0;k<w;++k)earlier+=pop(mask[k]);
    earlier+=pop(mask[w]&lower);
    if(earlier%capacity)return 0;
    int count=0;out->expert=expert;
    for(int k=w;k<W&&count<capacity;++k){
        uint32_t bits=mask[k];
        if(k==w)bits&=~lower;
        while(bits&&count<capacity){
            out->slot[count++]=32*k+first(bits);
            bits&=bits-1;
        }
    }
    out->count=count;return count;
}
// Same chunk-by-capacity scan, no local/returned job aggregate.
// Invalid slots retain the exact original zero-filled job behavior.
template<class J>
Q4R_HD inline int write_scan(const int32_t*ids,int stride,int tokens,int slot,int capacity,int picks,J*out){
    out->count=0;out->expert=0;
    for(int j=0;j<8;++j)out->slot[j]=0;
    if(slot<0||slot>=tokens*picks)return 0;
    const int expert=ids[(slot/picks)*stride+slot%picks];
    int earlier=0;
    for(int i=0;i<slot;++i)earlier+=ids[(i/picks)*stride+i%picks]==expert;
    if(earlier%capacity)return 0;
    out->expert=expert;int count=0;
    for(int i=slot;i<tokens*picks&&count<capacity;++i)
        if(ids[(i/picks)*stride+i%picks]==expert)out->slot[count++]=i;
    out->count=count;return count;
}
inline bool valid(int tokens,int picks,int experts,int capacity,int stride) {
    return tokens>=2&&tokens<=8&&((picks==8&&experts==256)||(picks==10&&experts==512))
        && (capacity==2||capacity==4||capacity==8)&&capacity>=tokens&&stride>=picks&&stride<=64;
}
}
#undef Q4R_HD
