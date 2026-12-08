#include "dual_state.hpp"
#include <cassert>
#include <cstdio>
using namespace q4r_dmtp;
template<class F> void rejects(F f){bool r=false;try{f();}catch(const std::exception&){r=true;}assert(r);}
struct Saved:Checkpoint { Prefix p; explicit Saved(Prefix v):p(v){} };
struct Fake:DraftState {
    Prefix p{1,100};
    const void * id=this;
    bool fail_checkpoint=false,fail_restore=false,fail_reconcile=false,wrong_prefix=false;
    int snapshots=0,restores=0,commits=0;
    const void * identity()const noexcept override{return id;}
    Prefix prefix()const noexcept override{return p;}
    std::unique_ptr<Checkpoint> checkpoint(Prefix b)override{
        ++snapshots;
        if(fail_checkpoint || p!=b)return {};
        return std::make_unique<Saved>(b);
    }
    bool restore(const Checkpoint & s)noexcept override{
        ++restores;if(fail_restore)return false;p=static_cast<const Saved&>(s).p;return true;
    }
    bool reconcile(const Checkpoint & s,const VerifiedUpdate & u)noexcept override{
        ++commits;if(fail_reconcile)return false;
        if(static_cast<const Saved&>(s).p!=u.before)return false;
        p=wrong_prefix?Prefix{u.after.revision-1,u.after.next_pos}:u.after;return true;
    }
};
int main(){
    Fake m,d;
    rejects([&]{DualState alias(m,m);});
    d.id=m.id; rejects([&]{DualState alias(m,d);});d.id=&d;
    DualState pair(m,d);
    rejects([&]{pair.begin({Owner::mtp,1});});
    pair.bind({1,100});
    // Test all legal widths and zero, partial and full acceptance for each owner.
    int cases=0;
    uint64_t rev=1;int64_t pos=100;
    for(Owner owner:{Owner::ar,Owner::mtp,Owner::dflash2}){
        int lo=owner==Owner::ar?0:1,hi=owner==Owner::ar?0:7;
        for(int w=lo;w<=hi;++w)for(int a=0;a<=w;++a){
            auto t=pair.begin({owner,w});
            rejects([&]{pair.begin({Owner::ar,0});});
            // Only proposer has speculative tail, both must reconcile.
            if(owner==Owner::mtp)m.p.next_pos+=w;
            if(owner==Owner::dflash2)d.p.next_pos+=w;
            Prefix before{rev,pos},after{rev+1,pos+a+1};
            VerifiedUpdate u(before,after,w,a,a+1);
            assert(pair.commit(t,u));
            assert(pair.ready() && m.p==after && d.p==after);
            rejects([&]{pair.commit(t,u);});
            rev=after.revision;pos=after.next_pos;++cases;
        }
    }
    assert(cases==71 && m.commits==cases && d.commits==cases);
    // Cancellation after a proposal restores BOTH contexts.
    auto t=pair.begin({Owner::mtp,4});
    m.p.next_pos+=4;
    assert(pair.abort(t,{rev,pos}) && pair.ready());
    // If target already advanced, abort cannot resume from old draft state.
    t=pair.begin({Owner::dflash2,2});
    assert(!pair.abort(t,{rev+1,pos+1}) && !pair.ready());
    m.p=d.p={++rev,++pos};pair.bind(m.p);
    // One context fails after the other has reconciled; both must be rewound
    // and the pair blocked pending rebuild to authoritative advanced target.
    t=pair.begin({Owner::mtp,3});d.fail_reconcile=true;
    VerifiedUpdate u({rev,pos},{rev+1,pos+2},3,1,2);
    assert(!pair.commit(t,u) && !pair.ready() && m.p==u.before && d.p==u.before);
    d.fail_reconcile=false;m.p=d.p=u.after;rev=u.after.revision;pos=u.after.next_pos;pair.bind(m.p);
    // Equal length but different lineage must be rejected.
    d.p.revision--;assert(!pair.ready());rejects([&]{pair.bind(m.p);});d.p=m.p;
    assert(pair.ready());
    // Reconcile success without correct prefix is also failure.
    t=pair.begin({Owner::dflash2,3});d.wrong_prefix=true;
    VerifiedUpdate u2({rev,pos},{rev+1,pos+1},3,0,1);
    assert(!pair.commit(t,u2) && !pair.ready());
    d.wrong_prefix=false;m.p=d.p=u2.after;rev=u2.after.revision;pos=u2.after.next_pos;pair.bind(m.p);
    // Restore failure must never mark a pair ready.
    t=pair.begin({Owner::mtp,1});m.fail_restore=true;m.p.next_pos++;
    assert(!pair.abort(t,{rev,pos}) && !pair.ready());
    m.fail_restore=false;m.p=d.p={++rev,pos};pair.bind(m.p);
    // Failed checkpoint blocks another proposal until explicit rebind.
    d.fail_checkpoint=true;rejects([&]{pair.begin({Owner::ar,0});});assert(!pair.ready());
    d.fail_checkpoint=false;pair.bind(m.p);
    // Invalid target update cannot be credited as a successful commit.
    t=pair.begin({Owner::mtp,2});
    rejects([&]{pair.commit(t,VerifiedUpdate({rev,pos},{rev+1,pos+4},2,3,4));});
    assert(!pair.ready());pair.bind(m.p);
    // Context shift is explicit authoritative rebind, even at smaller position.
    m.p=d.p={++rev,12};pair.bind(m.p);assert(pair.ready());
    rejects([&]{pair.begin({Owner::ar,1});});
    rejects([&]{pair.begin({Owner::mtp,8});});
    std::printf("%d dual-state width/acceptance cases plus stale identity, rollback, failure and cache rebind scenarios passed\n",cases);
}
