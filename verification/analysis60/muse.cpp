#include "muse60.h"
#include "toolview60.h"
#include <cassert>
#include <vector>
#include <iostream>
struct cell { int n=0,reached[7]{},accepted[7]{}; double ms=0; };
int main() {
    cell c[8]{};
    assert(q4r_muse60::choose(c,15,0,1)==7);
    for(int d=1;d<=7;++d) { c[d].n=8; c[d].ms=10+d; for(int p=0;p<d;++p) c[d].reached[p]=c[d].accepted[p]=8; }
    assert(q4r_muse60::choose(c,7,0,1)>0);
    assert(q4r_muse60::choose(c,7,100,1)==0);
    assert(q4r_muse60::choose(c,7,100,32)==7);
    c[7].accepted[0]=0;
    assert(q4r_muse60::rate(c[7],7)<q4r_muse60::rate(c[6],6));
    q4r_muse60::shadow s;
    std::vector<int> t(30,1);
    s.observe([&](int i){return t[i];},2,25);
    assert(s.at_least[8]==1 && s.at_least[15]==1);
    t[12]=-1;
    s.observe([&](int i){return t[i];},2,25);
    assert(s.at_least[8]==2 && s.at_least[11]==1);
    using namespace q4r_toolview60;
    std::vector<piece> p={{1," 1| "},{2,"alpha\n"},{3," 2| "},{4,"beta\n"}};
    assert(!build(p,false).valid);
    auto v=build(p,true);
    assert(v.valid && v.tokens.size()==2 && v.tokens[0].token==2 && v.tokens[1].token==4);
    assert(contiguous(v,0,1) && !contiguous(v,0,2));
    p[2].text=" 3| "; assert(!build(p,true).valid);
    p={{1,"1| alpha\n"},{2,"2| beta\n"}}; assert(!build(p,true).valid);
    p={{1,"1| "},{-1,"alpha\n"},{2,"2| "},{3,"beta"}}; assert(!build(p,true).valid);
    std::cout << "PASS\n";
}
