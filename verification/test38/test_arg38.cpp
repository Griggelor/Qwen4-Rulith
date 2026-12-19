#include "draftmax38.h"
#include <cassert>
int main() {
    for (int a=0;a<8;++a) for (int b=0;b<8;++b) {
        q4r_draftmax38 m;
        m.observe(a);
        assert(!m.prefer_first("first",true,0,a));
        m.observe(b);
        assert(m.count==2 && m.first==a && m.last==b && m.conflict==(a!=b));
        assert(!m.prefer_first(nullptr,true,0,b));
        assert(!m.prefer_first("last",true,0,b));
        assert(!m.prefer_first("1",true,0,b));
        assert(!m.prefer_first("first",false,0,b));
        assert(!m.prefer_first("first",true,a+1,b));
        assert(!m.prefer_first("first",true,0,b+1));
        assert(m.prefer_first("first",true,0,b)==((a==3 && b==4)||(a==4 && b==3)));
        m.observe(a);
        assert(!m.prefer_first("first",true,0,a));
    }
}
