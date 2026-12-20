#include "tools/server/dual52.h"
#include <cassert>
#include <cstdlib>
int main() {
    using namespace q4r_dual52;
    unsetenv("Q4R_DUAL52"); assert(!enabled());
    setenv("Q4R_DUAL52","1",1); assert(enabled());
    setenv("Q4R_PROFILE","0",1); assert(!enabled()); unsetenv("Q4R_PROFILE");
    setenv("Q4R_COMPAT45","1",1); assert(!enabled()); unsetenv("Q4R_COMPAT45");
    assert(capacity(true,7,7,7,8,8,8,8,8,8,8,8)==7);
    assert(capacity(false,7,7,7,8,8,8,8,8,8,8,8)==3);
    assert(capacity(true,3,7,7,8,8,8,8,8,8,8,8)==3);
    assert(capacity(true,7,0,7,8,8,8,8,8,8,8,8)==0);
    assert(capacity(true,7,7,0,8,8,8,8,8,8,8,8)==0);
    assert(capacity(true,7,7,7,2,8,8,8,8,8,8,8)==1);
    assert(capacity(true,7,7,7,8,8,8,8,4,8,8,8)==3);
    assert(capacity(true,7,7,7,8,8,8,8,8,8,5,8)==4);
    assert(capacity(true,7,7,7,8,8,8,8,8,8,8,4)==3);
}
