#include "rank_guard.hpp"
#include <cassert>
#include <iostream>
#include <array>
static int band(int64_t b,int64_t q,bool rdna=true,int warp=32,bool cont=true,int bad=-1) {
    std::array<size_t,8> r={2048,size_t(b)*4,16,12,8204,2048,8192,8192};
    if(bad>=0)r[bad]+=4;
    return q4r_rank_band(rdna,warp,b,q,cont,r[0],r[1],r[2],r[3],r[4],r[5],r[6],r[7]);
}
int main(){
    size_t cells=0,negative=0;
    for(int b=512;b<=65536;++b)for(int q=1;q<=8;++q){
        const int expected=(b>8192)+(b>32768)+(b>50000);
        assert(band(b,q)==expected);++cells;
    }
    for(int b : {512,8192,8193,32768,32769,50000,50001,65536})for(int q=1;q<=8;++q){
        assert(band(b,q,false)<0);assert(band(b,q,true,64)<0);
        assert(band(b,q,true,32,false)<0);negative+=3;
        for(int i=0;i<8;++i){assert(band(b,q,true,32,true,i)<0);++negative;}
    }
    for(int b:{-1,0,511,65537,16777216})for(int q:{1,8}){assert(band(b,q)<0);++negative;}
    for(int q:{-1,0,9,2147483647}){assert(band(50000,q)<0);++negative;}
    assert(cells==520200 && negative==718);
    std::cout<<"Q4R_QSA_RANK_GUARD PASS valid="<<cells<<" negative="<<negative<<" physical_gpu=NOT_RUN\n";
}
