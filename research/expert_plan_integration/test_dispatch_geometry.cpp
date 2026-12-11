#include "dispatch_geometry.hpp"
#include <cassert>
#include <iostream>
#include <fstream>
#include <set>
#include <tuple>
int main(int argc,char **argv) {
    assert(argc<=2);
    std::ofstream fixture;
    if(argc==2){fixture.open(argv[1]);assert(fixture.is_open());}
    using Geometry = std::tuple<int,int,int,int,int,int,int,int>;
    std::set<int> keys;
    std::set<Geometry> cases;
    auto valid = [&](bool flash,int k,int m,int t,int c,int ch,bool f,bool s) {
        const int picks=flash?10:8;
        const int key=q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks,ch,t,c,f,s);
        assert(key>=0 && key<Q4R_DIRECT_SCAN_KEYS);
        if(cases.emplace(flash,k,m,t,c,ch,f,s).second) {
            assert(keys.insert(key).second);
            if(fixture.is_open())
                fixture<<"Q4R_Q8_DIRECT_SCAN schema=3 launched=1 family="<<flash
                       <<" K="<<k<<" M="<<m<<" tokens="<<t<<" capacity="<<c
                       <<" mode="<<(s?2:f?1:0)<<" channels="<<ch
                       <<" experts="<<(flash?512:256)<<" picks="<<picks
                       <<" ids_stride="<<picks<<" key="<<key<<"\n";
        }
        assert(q4r_direct_scan_geometry(flash,k,m,0,picks,ch,t,c,f,s)<0);
        assert(q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks+1,ch,t,c,f,s)<0);
        assert(q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks,2,t,c,f,s)<0);
        assert(q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks,ch,1,c,f,s)<0);
        assert(q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks,ch,9,c,f,s)<0);
        assert(q4r_direct_scan_geometry(flash,k,m,flash?512:256,picks,ch,t,3,f,s)<0);
    };
    for(int t=2;t<=8;++t) {
        const int narrow=t==2?2:t<=4?4:8;
        for(int inner=256;inner<=2048;inner+=32)
            for(int orientation=0;orientation<2;++orientation)
                for(int cap : {narrow,8}) {
                    const int k=orientation?inner:2048, m=orientation?2048:inner;
                    valid(false,k,m,t,cap,1,false,false);
                    valid(false,k,m,t,cap,8,false,false);
                    valid(false,k,m,t,cap,1,true,false);
                    valid(false,k,m,t,cap,1,true,true);
                    assert(q4r_direct_scan_geometry(false,k,m,256,8,8,t,cap,true,false)<0);
                    assert(q4r_direct_scan_geometry(false,k,m,256,8,1,t,cap,false,true)<0);
                }
        for(int ch : {1,10}) {
            valid(true,2560,640,t,narrow,ch,false,false);
            valid(true,640,2560,t,narrow,ch,false,false);
            assert(q4r_direct_scan_geometry(true,2560,640,512,10,ch,t,narrow,true,false)<0);
        }
    }
    assert(keys.size()==113*10*4+2*7*2);
    assert(q4r_direct_scan_geometry(false,2048,513,256,8,1,2,2,false,false)<0);
    assert(q4r_direct_scan_geometry(false,2048,224,256,8,1,2,2,false,false)<0);
    assert(q4r_direct_scan_geometry(false,2048,2080,256,8,1,2,2,false,false)<0);
    assert(q4r_direct_scan_geometry(false,2048,512,256,8,1,5,4,false,false)<0);
    assert(q4r_direct_scan_geometry(true,2560,640,512,10,1,2,8,false,false)<0);
    assert(q4r_direct_scan_geometry(true,2560,672,512,10,1,2,2,false,false)<0);
    if(fixture.is_open()){fixture.close();assert(fixture.good());}
    std::cout<<"Q4R_DIRECT_SCAN_GEOMETRY PASS unique="<<keys.size()<<" physical_gpu=NOT_RUN\n";
}
