#include "depth47.h"
#include "copy43.h"
#include "copy42.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
int main(int argc, char ** argv) {
    assert(argc==2);
    assert(q4r_depth47::enabled()==(std::strcmp(argv[1],"1")==0));
    using q4r_depth47::limit;
    assert(limit(false,7,7,true,3)==3);
    assert(limit(false,7,3,false,3)==3);
    assert(limit(true,7,3,true,3)==7);
    assert(limit(true,5,7,true,3)==5);
    assert(limit(true,0,7,true,3)==0);
    assert(q4r_depth47::chosen(true,false,3,1)==1);
    assert(q4r_depth47::chosen(true,true,7,3)==7);
    assert(q4r_depth47::chosen(false,false,3,1)==3);
    auto cap=[](int rem,int batch,int ubatch,int target,int draft,int family,int outputs) {
        return q4r_copy43::capacity(7,3,3,3,3,rem,batch,ubatch,target,draft,family,outputs);
    };
    assert(cap(7,8,8,7,7,7,8)==7);
    assert(cap(7,8,8,7,7,5,8)==5);
    assert(cap(7,8,8,3,7,7,8)==3);
    assert(cap(7,8,8,7,2,7,8)==2);
    assert(cap(7,8,8,7,7,7,4)==3);
    assert(cap(7,4,8,7,7,7,8)==3);
    assert(cap(7,8,4,7,7,7,8)==3);
    assert(cap(0,8,8,7,7,7,8)==0);
    assert(q4r_copy43::capacity(7,0,3,3,3,7,8,8,7,7,7,8)==0);
    q4r42::state state;
    state.limit=7;
    assert(state.budget(7,24,false)==6);
    state.pending_at=20; state.pending_n=100;
    state.commit(6,6);
    assert(state.next_at==27 && state.next_n==107);
    int end=0, matched=0;
    assert(state.select([](int){return 1;},[](int){return 24;},107,end,matched));
    assert(end==27 && state.budget(7,matched,true)==7);
    state.pending_at=27; state.pending_n=107;
    state.commit(7,0);
    assert(state.next_at==-1 && state.budget(7,24,false)==3);
}
