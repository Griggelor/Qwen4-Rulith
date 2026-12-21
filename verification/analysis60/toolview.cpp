#include "toolview60.h"
#include <cassert>
int main() {
    using namespace q4r_toolview60;
    std::vector<piece> p={{80,"1| "}};
    for(int i=0;i<25;++i) p.push_back({i,"a"});
    p.push_back({25,"\n"}); p.push_back({81,"2| "});
    for(int i=26;i<41;++i) p.push_back({i,"b"});
    source src{build(p,true),3};
    std::vector<int> seen(3,777);
    int out[4]={-1,-1,-1,-1};
    for(int i=0;i<23;++i) seen.push_back(i);
    assert(src.find(seen,23,7,out)==2 && out[0]==24 && out[1]==25 && out[2]==-1);
    src.prompt=4; assert(!src.find(seen,23,7,out));
    src.prompt=3;seen.back()=-1;assert(!src.find(seen,23,7,out));
    seen.back()=22;seen.push_back(23);seen.push_back(24);
    assert(src.find(seen,25,7,out)==3 && out[0]==26 && out[2]==28 && out[3]==-1);
    assert(src.find(seen,25,1,out)==1 && !src.find(seen,25,0,out));
    assert(!src.find(seen,77,3,out));
}
