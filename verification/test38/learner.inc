int main() {
    for(bool enabled:{false,true}) for(int cap:{2,3}) for(int best=1;best<=cap;++best) {
        Simulation sim;
        sim.wide34=false;
        sim.q4r_auto_active26=true;
        auto & a=sim.spec_adapt;
        auto & sl=sim.slots[0];
        sl.enabled30=true;
        a.tune36=true;
        a.nano38_enabled=enabled;
        for(int i=0;i<100;++i) {
            sim.step(cap,best);
            if(i==0) assert(a.d==(enabled?1:2));
        }
        assert(a.held28==best);
        for(int d=1;d<=cap;++d) assert(a.n[1][d]>=2 && a.n[1][d]<=12);
        sl.work.id++;
        a.nano38_pending=true;
        sim.q4r_single_reset(sl,cap);
        for(int d=1;d<=cap;++d) {
            assert(a.n[1][d]==int(enabled) && a.tok[1][d]==int(enabled));
            assert(a.rate30.n[d]==0);
        }
        for(int i=0;i<290;++i) sim.step(cap,0);
        assert(a.held28==1);
        sl.work.id++;
        a.nano38_pending=true;
        sl.work.params.sampling.seed=1;
        sim.step(cap,1);
        assert(a.d==2 && !a.held28 && !a.n[1][1]);
        sl.work.params.sampling.seed=LLAMA_DEFAULT_SEED;
        ++sl.work.id;
        for(int i=0;i<90;++i) sim.step(cap,1);
        sl.truncated=true;
        sim.q4r_single_reset(sl,cap);
        if(enabled) assert(!a.held28 && a.n[1][1]==0);
    }
    puts("Test38 staged learner PASS exact prior isolation, reset, override, winner and changing yield");
}
