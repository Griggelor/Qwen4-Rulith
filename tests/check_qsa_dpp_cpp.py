"""Verify exact native reduction instruction sequence and host lane mapping."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=json.loads((root/"instrumentation/qsa_dpp.json").read_bytes())["edits"][0]["after"]
helper=src[:src.index("template<bool dpp>\nstatic __global__")]
dpp=[int(x) for x in re.findall(r"row_xmask:(\d+)",helper)]
ref=[int(x) for x in re.findall(r"__shfl_xor_sync\(0xffffffff, x, (\d+), 32\)",helper)]
assert dpp==[8,4,2,1] and ref==[16,8,4,2,1]
assert "0x76543210, 0xfedcba98, false, true" in helper
# Hardware instruction mapping is modeled, not measured here. Each DPP
# row_xmask applies to 16 lanes; permlanex16 exchanges the 16-lane rows.
code=r'''
#include <array>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <random>
int main(){
    std::mt19937 rng(1402);
    std::uniform_real_distribution<float> val(-10000,10000);
    for(int test=0;test<100000;++test){
        std::array<float,32> a,b;
        for(float &v:a)v=val(rng);
        b=a;
        for(int d:{16,8,4,2,1}){
            const auto pa=a,pb=b;
            for(int lane=0;lane<32;++lane){
                a[lane]=pa[lane]+pa[lane^d];
                int mapped=d==16?(lane+16)%32:(lane/16)*16+((lane%16)^d);
                b[lane]=pb[lane]+pb[mapped];
            }
        }
        assert(std::memcmp(a.data(),b.data(),sizeof(a))==0);
    }
    puts("QSA DPP: 100000 full-wave host reduction cases PASS; device parity NOT_RUN");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(code,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-ffp-contract=off","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
