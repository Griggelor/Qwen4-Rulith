#include "array_fixture.hpp"
#include <cassert>
#include <iostream>
int main(){
    using namespace q4r_array;
    size_t checks=0;
    for(int profile=0;profile<3;++profile){
        auto f=make(profile,721);
        assert(f.input.size()==1310720&&f.expected.size()==2560);
        std::vector<bool> owned(cores,false);
        for(size_t c=0;c<columns;++c)for(size_t r=0;r<rows;++r){
            auto id=core_id(c,r),stream=stream_id(c,r);
            assert(id<cores&&!owned[id]);owned[id]=true;
            q4r_aie::state s;q4r_aie::reset(s);
            auto get=[](const uint8_t * p,int n){uint32_t v=0;for(int i=0;i<n;++i)v|=uint32_t(p[i])<<(8*i);return v;};
            for(size_t k=0;k<q4r_dma::blocks;++k){
                const auto * p=f.input.data()+record_offset(stream,k);
                const auto * first=f.input.data()+record_offset(0,k);
                assert(!std::memcmp(p,first,548));
                int16_t a[256];int8_t b[256];uint16_t w[8];uint32_t scales[8];int32_t d[64];
                for(int i=0;i<256;++i){a[i]=int16_t(get(p+2*i,2));b[i]=int8_t(p[(r%2?896:576)+i]);}
                for(int i=0;i<8;++i){w[i]=uint16_t(get(p+(r%2?1152:832)+2*i,2));scales[i]=get(p+512+4*i,4);}
                assert(get(p+544,4)==uint32_t(profile));
                q4r_aie::scalar_dots(a,b,d);
                assert(q4r_aie::apply(s,d,w,scales,profile));++checks;
            }
            auto * out=f.expected.data()+id*q4r_dma::output_words;
            for(int i=0;i<64;++i)assert(out[i]==s.accum[i]);
            assert(out[64]==0&&out[65]==64);
            for(int i=66;i<80;++i)assert(!out[i]);
        }
        for(bool v:owned)assert(v);
    }
    assert(checks==6144);
    std::cout<<"32-core ABI: 96 output tiles, 6144 block records PASS\n";
}
