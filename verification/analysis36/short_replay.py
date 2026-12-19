"""Replay the tuned short policy, using the staged production server methods."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[2]
src=Path(sys.argv[1]).resolve()
server=(src/"tools/server/server-context.cpp").read_text(encoding="utf-8")
def section(start,end):
    a=server.index(start)
    return server[a:server.index(end,a)]

body=section("    struct spec_adapt_t {","    // Model-scoped Test03")
body+=section("    void q4r_single_reset(","    bool add_bos_token = true;")
driver=(root/"verification/test34/replay.cpp").read_text(encoding="utf-8").split("int main(){")[0]
driver+=r"""
int main() {
    for (int cap:{2,3}) for (int best=1;best<=cap;++best) {
        Simulation sim;
        sim.q4r_auto_active26=true;
        sim.wide34=false;
        auto & a=sim.spec_adapt;
        a.tune36=true;
        sim.slots.front().enabled30=true;
        for(int i=0;i<80;i++) {
            sim.step(cap,best);
            if(i==0) assert(a.d==2);
            if(i==5) assert(a.d==1);
            if(i==10 && cap==3) assert(a.d==3);
        }
        assert(a.held28==best);
        for(int d=1;d<=cap;d++) assert(a.n[1][d]>=4 && a.n[1][d]<=12);
        for(int i=0;i<275;i++) sim.step(cap,0);
        assert(a.held28==1);
        sim.slots.front().work.id++;
        sim.step(cap,1);
        assert(!a.held28 && a.d==2 && !a.n[1][1] && !a.n[1][3]);
    }
    Simulation bad;
    bad.q4r_auto_active26=true;
    bad.wide34=false;
    bad.spec_adapt.tune36=true;
    for(int i=0;i<24;i++) {
        bad.step(3,1,false);
        bad.step(3,1,true,1);
        bad.step(3,1,true,0,3000000);
    }
    for(int d=1;d<=3;d++) assert(!bad.spec_adapt.n[1][d]);
    puts("Short control replay PASS widths, resets, learning, phase change, outliers");
}
"""
with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    (d/"staged.inc").write_text(body,encoding="utf-8")
    (d/"sim.cpp").write_text(driver,encoding="utf-8")
    cmd=[sys.argv[2],"-std=c++17","-O2","-I",str(d),"-I",str(src/"common"),"-I",str(root/"research"),
         str(d/"sim.cpp"),"-o",str(d/"run.exe")]
    subprocess.run(cmd,check=True)
    subprocess.run([str(d/"run.exe")],check=True)
