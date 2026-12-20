#include "prefix40.h"
#include <cassert>
#include <vector>
#include <cstdio>
struct tokens {
    std::vector<int32_t> v;
    bool has_mtmd = false;
    const auto & get_tokens() const { assert(!has_mtmd); return v; }
    size_t get_common_prefix(const tokens & b) const {
        if (has_mtmd || b.has_mtmd) return 17; // must use the original media handler
        size_t i=0;
        while(i<std::min(v.size(),b.v.size()) && v[i]==b.v[i]) ++i;
        return i;
    }
};
int main(){
    size_t checks=0;
    for(size_t n:{0,1,2,255,256,257,511,512,513,8192,16384,200000,262144}){
        tokens a;
        for(size_t i=0;i<n;++i) a.v.push_back(int32_t((i*71)%103));
        auto b=a;
        auto test=[&]{
            const auto ref=a.get_common_prefix(b);
            assert(q4r40::prefix(a,b,true)==ref && q4r40::prefix(a,b,false)==ref);
            assert(q4r40::prefix(b,a,true)==ref);
            ++checks;
        };
        test();
        b.v.push_back(8); test();
        for(size_t i=0;i<n;i+=(n>16384 ? 257 : 1)){ b.v[i]^=256; test(); b.v[i]^=256; }
        if(n) { b.v[n-1]=-1; test(); b.v.resize(n-1); test(); }
        b.has_mtmd=true;test();a.has_mtmd=true;test();
    }
    std::printf("Prefix40 exact match, edits, mixed media and tail tests PASS cases=%zu\n",checks);
}
