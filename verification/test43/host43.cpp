#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#endif
#include "host43.h"
#include <cassert>

int main() {
    using namespace q4r_host43;
    assert(cache_mib(8192,false,true)==2048);
    assert(cache_mib(8192,true,true)==8192);
    assert(cache_mib(8192,false,false)==8192);
    for (int i : {-1,0,1,512,2048}) assert(cache_mib(i,false,true)==i);
    assert(budget(0,true,nullptr)==24);
    assert(budget(118*mib,true,nullptr)==6);
    assert(budget(55*mib,true,nullptr)==13);
    assert(budget(118*mib,true,"0")==0);
    assert(budget(118*mib,true,"20")==20);
    assert(budget(400*mib,false,nullptr)==24);
    assert(budget(400*mib,true,nullptr)==4);
    assert(budget(1,true,nullptr)==24);
    auto s=capture();
#ifdef _WIN32
    assert(s.valid==7 && s.working>0 && s.committed>0 && s.available>0);
#else
    assert(s.valid==0);
#endif
    emit("test", 0, 0);
}