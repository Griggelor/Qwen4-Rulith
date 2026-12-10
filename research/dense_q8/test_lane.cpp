#include "lane.hpp"
#include <iostream>
using namespace q4r_dense;
int main(){
    uint32_t s=0x9a83b72d;size_t checks=0;
    for(int blocks:{1,7,8,9,16,63,64,65,255,256})
    for(int pad:{0,3})for(int width=1;width<=4;++width){
        int stride=blocks+pad;
        validate(blocks,17,width,stride,stride);
        std::vector<Weight>w(17*stride);
        std::vector<Activation>y(width*stride);
        for(auto& x:w)fill(x,s);
        for(auto& x:y){fill(x,s);x.s=uint16_t(next(s));}
        for(int epoch=0;epoch<4;++epoch){
            for(int row=0;row<17;++row){
                auto a=reuse(w.data()+row*stride,y.data(),blocks,width,stride);
                for(int c=0;c<width;++c){
                    auto b=reference(w.data()+row*stride,y.data()+c*stride,blocks);
                    if(bits(a[c])!=bits(b))throw std::runtime_error("lane parity");
                    ++checks;
                }
            }
            // Mutate both operands including last valid block, not only padding.
            fill(w[(epoch*3)*stride+blocks-1],s);
            fill(y[(epoch%width)*stride+blocks-1],s);
        }
    }
    if(bits(half(0x8000))!=0x80000000u||half(1)!=std::ldexp(1.0f,-24)||half(0x3c00)!=1)
        throw std::runtime_error("half conversion");
    for(int v:{0,5}){bool rejected=false;try{validate(8,1,v,8,8);}catch(const std::invalid_argument&){rejected=true;}if(!rejected) return 1;}
    std::cout<<"Q4R_DENSE_Q8_HOST PASS comparisons="<<checks<<"\n";
}
