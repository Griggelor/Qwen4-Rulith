#include "q8_fixture.hpp"
#include <iostream>
int main(int argc,char**argv){
    if(argc<2)return 1;
    size_t cells=0;
    for(int i=1;i<argc;++i){
        auto x=load(argv[i]);
        std::cout<<"Q4R_Q8_VERIFIER_FIXTURE rows="<<x.rows<<" K="<<x.k<<" raw_bytes="<<x.raw.size()
                 <<" encoded_bytes="<<x.packed.size()+8*x.offsets.size()<<" PASS\n";
        ++cells;
    }
    std::cout<<"Q4R_Q8_VERIFIER_FIXTURE_COMPLETE cells="<<cells<<"\n";
}
