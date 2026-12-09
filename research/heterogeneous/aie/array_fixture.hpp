// Synthetic 8x256 matrix product, 32 independent 8-column output tiles.
// 16 streams, each multicasts one shared A record to a pair of AIE cores.
#pragma once
#include "dma_fixture.hpp"
#include <cstring>
#include <vector>
namespace q4r_array {
constexpr size_t columns=8, rows=4, cores=columns*rows, streams=cores/2;
constexpr size_t pair_bytes=1280, input_bytes=streams*q4r_dma::blocks*pair_bytes;
constexpr size_t output_words=cores*q4r_dma::output_words;
struct fixture {
    std::vector<uint8_t> input=std::vector<uint8_t>(input_bytes);
    std::vector<uint32_t> expected=std::vector<uint32_t>(output_words);
};
inline size_t core_id(size_t col,size_t row){return col*rows+row;}
inline size_t stream_id(size_t col,size_t row){return col*2+row/2;}
inline size_t record_offset(size_t stream,size_t block){return (stream*q4r_dma::blocks+block)*pair_bytes;}
inline fixture make(int profile,uint32_t seed){
    if(!seed)throw std::invalid_argument("zero array seed");
    fixture result;
    for(size_t stream=0;stream<streams;++stream){
        auto a=q4r_dma::make(profile,seed+uint32_t(stream*2+1)*7919u,seed);
        auto b=q4r_dma::make(profile,seed+uint32_t(stream*2+2)*7919u,seed);
        for(size_t k=0;k<q4r_dma::blocks;++k){
            const auto * p=a.input.data()+k*q4r_dma::record_bytes;
            const auto * q=b.input.data()+k*q4r_dma::record_bytes;
            auto * out=result.input.data()+record_offset(stream,k);
            if(std::memcmp(p,q,512)||std::memcmp(p+800,q+800,36))
                throw std::runtime_error("shared activation mismatch");
            std::memcpy(out,p,512);
            std::memcpy(out+512,p+800,36); // D4 scales + rounding mode
            std::memcpy(out+576,p+512,256);
            std::memcpy(out+832,p+768,16);
            std::memcpy(out+896,q+512,256);
            std::memcpy(out+1152,q+768,16);
        }
        std::memcpy(result.expected.data()+2*stream*q4r_dma::output_words,a.expected.data(),q4r_dma::output_words*4);
        std::memcpy(result.expected.data()+(2*stream+1)*q4r_dma::output_words,b.expected.data(),q4r_dma::output_words*4);
    }
    return result;
}
}
