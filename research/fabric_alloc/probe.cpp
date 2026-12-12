#include "route.hpp"
#include <cassert>
#include <cstdio>
#include <stdexcept>
using namespace q4r_fabric_alloc;
static void require(bool b,const char*s){if(!b)throw std::runtime_error(s);}
int main(int argc,char**argv){
    try{
        require(argc==2,"explicit off/on expected");
        const bool on=argv[1][0]=='1';
        require(enabled()==on,"environment flag");
        const size_t sizes[]={1,1ull<<20,16ull<<20,128ull<<20,1ull<<30};
        Seen s;
        for(unsigned r=0;r<unsigned(Route::count);++r){
            require(!s.first(Route(r),0),"zero bytes admitted");
            for(unsigned b=0;b<5;++b){
                require(band(sizes[b])==b,"lower band boundary");
                require(s.first(Route(r),sizes[b]),"first observation");
                require(!s.first(Route(r),sizes[b]),"duplicate observation");
                if(b)require(band(sizes[b]-1)==b-1,"upper band boundary");
                observe(Route(r),sizes[b]);observe(Route(r),sizes[b]);
            }
        }
        require(!s.first(Route::count,1),"invalid route admitted");
        std::printf("Q4R_FABRIC_ALLOC_HOST PASS mode=%s cells=%u physical_gpu=NOT_RUN\n",
                    on?"on":"off",unsigned(Route::count)*5);
        return 0;
    }catch(const std::exception&e){std::fprintf(stderr,"%s\n",e.what());return 1;}
}
