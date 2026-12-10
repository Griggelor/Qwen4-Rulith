#pragma once
#include "q8_lane_decode.hpp"
#include <algorithm>
#include <cstring>
#include <fstream>
#include <stdexcept>
#include <vector>

struct fixture {
    uint32_t rows,k,tile_blocks,offset_count;
    uint64_t packed_size;
    std::vector<uint64_t> offsets;
    std::vector<uint8_t> raw,packed;
};
template<class T> void read(std::ifstream& f,T * p,size_t n) {
    if(!f.read(reinterpret_cast<char*>(p),n*sizeof(T))) throw std::runtime_error("truncated fixture");
}
fixture load(const char * name) {
    std::ifstream f(name,std::ios::binary);
    char magic[8];read(f,magic,8);
    if(std::memcmp(magic,"Q4RQ8V1",8)) throw std::runtime_error("bad magic");
    fixture x{};
    read(f,&x.rows,1);read(f,&x.k,1);read(f,&x.tile_blocks,1);read(f,&x.offset_count,1);read(f,&x.packed_size,1);
    uint64_t blocks=uint64_t(x.rows)*(x.k/32);
    if(!x.rows||x.rows>65536||(x.k!=256&&x.k!=512&&x.k!=1024&&x.k!=2048&&x.k!=8192)||!x.tile_blocks||x.tile_blocks>1024||
       blocks>4194304||x.offset_count!=(blocks+x.tile_blocks-1)/x.tile_blocks+1||
       x.packed_size>blocks*64+16*x.offset_count) throw std::runtime_error("fixture bounds");
    x.offsets.resize(x.offset_count);x.raw.resize(blocks*34);x.packed.resize(x.packed_size);
    read(f,x.offsets.data(),x.offsets.size());read(f,x.raw.data(),x.raw.size());read(f,x.packed.data(),x.packed.size());
    if(f.peek()!=EOF||x.offsets.front()!=0||x.offsets.back()!=x.packed.size()) throw std::runtime_error("bad stream");
    // Validate all offsets and escape counts before calling the unchecked
    // hot decoder, even for an accidentally corrupted synthetic fixture.
    for(uint64_t t=0;t+1<x.offsets.size();++t){
        uint64_t start=x.offsets[t],end=x.offsets[t+1];
        int n=int(std::min<uint64_t>(x.tile_blocks,blocks-t*x.tile_blocks));
        if(start>=end||end>x.packed.size()||start%16||end%16) throw std::runtime_error("bad tile bounds");
        auto * p=x.packed.data()+start;uint64_t size=end-start,used;
        int mode=p[0];
        if(mode==0) used=1+34*n;
        else if(mode==1||mode==2){
            int width=mode==1?4:3,esc=mode==1?15:7;
            uint64_t code=1+esc+2*n+(mode==2?16*n:0),off=code+4*width*n,tail=off+2*(n+1);
            if(tail>size) throw std::runtime_error("bad tile header");
            unsigned rank=0;
            for(int b=0;b<n;++b){
                if(q4r_q8::read_le(p+off+2*b,2)!=rank) throw std::runtime_error("bad escape prefix");
                for(int g=0;g<4;++g) rank+=q4r_q8::popcount(q4r_q8::escape_mask(
                    q4r_q8::read_le(p+code+width*(4*b+g),width),mode==2));
            }
            if(q4r_q8::read_le(p+off+2*n,2)!=rank) throw std::runtime_error("bad escape end");
            used=tail+(mode==2?(rank+1)/2:rank);
        } else throw std::runtime_error("bad mode");
        if(used>size||((used+15)&~uint64_t(15))!=size) throw std::runtime_error("bad tile length");
        for(uint64_t i=used;i<size;++i) if(p[i]) throw std::runtime_error("bad padding");
        for(int b=0;b<n;++b)for(int g=0;g<4;++g){
            auto a=q4r_q8::decode_group(p,n,b,g);
            auto z=q4r_q8::raw_group(x.raw.data(),t*x.tile_blocks+b,g);
            if(a.lo!=z.lo||a.hi!=z.hi||a.scale!=z.scale) throw std::runtime_error("host decode parity");
        }
    }
    return x;
}
