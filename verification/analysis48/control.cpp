#include "control46.h"
#include "pause43.h"
#include <cassert>
int main(int argc, char ** argv) {
    assert(argc==4);
    auto mode=q4r46::select(true,false);
    assert(mode.mode==std::atoi(argv[1]) && mode.limit==std::atoi(argv[2]));
    assert(q4r46::select(true,true).mode==std::atoi(argv[3]));
    assert(!q4r46::select(false,false).mode && !q4r46::select(false,true).limit);
    q4r_pause43 p{};
    for(int i=0;i<8;i++) { assert(p.allow(false)); p.observe(3,i<2); }
    assert(p.remaining==16 && p.pauses==1);
    for(int i=0;i<16;i++) {
        assert(p.allow(true) && p.remaining==16-i);
        assert(!p.allow(false));
    }
    assert(p.probe_due && p.allow(true) && p.probe_due);
    assert(p.allow(false) && !p.probe_due && p.probes==1 && p.copies==17);
    for(int i=0;i<8;i++) p.observe(3,i<3);
    assert(!p.remaining && p.pauses==1);
    for(int i=0;i<6;i++) {
        int args[]={3,3,3,3,7,8};
        args[i]=0;
        assert(!q4r42::capacity(7,args[0],args[1],args[2],args[3],args[4],args[5],8,7,7,7));
        assert(!q4r_copy43::capacity(7,args[0],args[1],args[2],args[3],args[4],args[5],8,7,7,7,8));
    }
}
