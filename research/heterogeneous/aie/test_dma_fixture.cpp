#include "dma_fixture.hpp"
#include <cassert>
#include <iostream>
int main(){
    for(int profile=0;profile<3;++profile)for(uint32_t trial=1;trial<=3;++trial){
        auto f=q4r_dma::make(profile,trial*719u+13u);
        auto same=q4r_dma::make(profile,trial*719u+13u);
        assert(f.input==same.input&&f.expected==same.expected);
        q4r_aie::state s;q4r_aie::reset(s);
        auto get=[](const uint8_t * p,int n){uint32_t v=0;for(int i=0;i<n;++i)v|=uint32_t(p[i])<<(8*i);return v;};
        for(size_t k=0;k<q4r_dma::blocks;++k){
            const auto * p=f.input.data()+k*q4r_dma::record_bytes;
            int16_t a[256];int8_t b[256];uint16_t w[8];uint32_t scale[8];int32_t d[64];
            for(int i=0;i<256;++i){a[i]=int16_t(get(p+2*i,2));assert(a[i]>=-128&&a[i]<=127);b[i]=int8_t(p[512+i]);}
            for(int i=0;i<8;++i){w[i]=uint16_t(get(p+768+2*i,2));scale[i]=get(p+800+4*i,4);}
            assert(get(p+832,4)==uint32_t(profile));
            for(int i=784;i<800;++i)assert(!p[i]);
            for(int i=836;i<896;++i)assert(!p[i]);
            q4r_aie::scalar_dots(a,b,d);
            assert(q4r_aie::apply(s,d,w,scale,profile));
        }
        for(int i=0;i<64;++i)assert(s.accum[i]==f.expected[i]);
        assert(q4r_dma::matches(f.expected.data(),f));
        for(size_t i=0;i<q4r_dma::output_words;++i){
            auto bad=f.expected;bad[i]^=1;assert(!q4r_dma::matches(bad.data(),f));
        }
    }
    std::cout<<"9 complete DMA fixtures + 720 corrupted output checks PASS\n";
}
