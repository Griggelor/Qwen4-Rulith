#include "auto35.h"
#include "nano36.h"
#include <cassert>
#include <vector>

enum method { none, mtp, other };
int main() {
    using q4r_auto35::gate;
    auto admit=[](std::vector<method> m, bool family=true, bool gpu=true, int slots=1,
                  int minimum=0, int requested=4, int initialized=4, bool synth=false,
                  bool dual=false, bool enabled=true, bool initialized_mtp=true) {
        bool owner=q4r_auto35::owner(m,none,mtp,initialized_mtp);
        bool short_controller=gate(family,owner,gpu,slots,minimum,requested,initialized,synth,dual,enabled)==nullptr;
        return q4r_nano36::eligible(family,short_controller,requested,initialized);
    };
    assert(admit({mtp}));
    assert(admit({none,mtp}));
    assert(!admit({mtp,other}));
    assert(!admit({none,mtp,mtp}));
    assert(!admit({mtp},false));
    assert(!admit({mtp},true,false));
    assert(!admit({mtp},true,true,2));
    assert(!admit({mtp},true,true,1,2));
    assert(!admit({mtp},true,true,1,0,3,3));
    assert(!admit({mtp},true,true,1,0,4,3));
    assert(!admit({mtp},true,true,1,0,4,4,true));
    assert(!admit({mtp},true,true,1,0,4,4,false,true));
    assert(!admit({mtp},true,true,1,0,4,4,false,false,false));
    assert(!admit({mtp},true,true,1,0,4,4,false,false,true,false));
    // Wide controller and unbounded/replayed rounds cannot use three-position data.
    assert(!q4r_nano36::eligible(true,false,4,4));
    for (int width=-1; width<=5; ++width) {
        const bool ok=width>=1 && width<=3;
        assert(q4r_nano36::bounded(true,true,false,width)==ok);
        assert(!q4r_nano36::bounded(true,true,true,width));
        assert(!q4r_nano36::bounded(true,false,false,width));
        assert(!q4r_nano36::bounded(false,true,false,width));
    }
    assert(q4r_auto35::ceiling(4,4,4,4,4)==3);
    assert(q4r_auto35::ceiling(4,4,2,4,4)==2);
    assert(q4r_auto35::ceiling(4,4,4,4,1)==1);
    assert(q4r_auto35::ceiling(4,4,4,0,4)==0);
}
