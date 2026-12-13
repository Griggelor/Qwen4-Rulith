#include "q4r_vision_adapt.hpp"
#include <cassert>
#include <iostream>
int main(){
    int n=0;
    for(unsigned b=0;b<512;++b)for(int cap:{0,1,2,4,7})
    for(int master:{-2,-1,0,1})for(int feature:{-2,-1,0,1})for(int request:{-2,-1,0,1}){
        bool expected=b==511&&cap>=2&&(master==-1||master==1)&&(feature==-1||feature==1)&&request==1;
        assert(q4r_vision_adapt_admit(b&1,b&2,b&4,b&8,b&16,b&32,b&64,b&128,b&256,cap,master,feature,request)==expected);++n;
    }
    assert(q4r_vision_adapt_request(0.0f,false));
    assert(!q4r_vision_adapt_request(0.0f,true));
    assert(!q4r_vision_adapt_request(.6f,false));
    assert(!q4r_vision_adapt_request(.6f,true));
    std::cout<<"Q4R_VISION_ADAPT_HOST PASS admission_cases="<<n<<" request_cases=4 physical_gpu=NOT_RUN\n";
}
