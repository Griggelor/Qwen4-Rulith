"""Exact host admission for direct cached QSA scoring; no GPU claim."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src="\n".join(e["after"] for e in json.loads((root/"instrumentation/qsa_direct_dispatch.json").read_bytes())["edits"])
fn=re.search(r"static bool q4r_qsa_direct_prefill_shape\(.*?\n\}",src,re.S).group(0)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <initializer_list>
'''+fn+r'''
int main(){
    int n=0;
    for(int b:{511,512,8192,50000,65536,65537})
    for(int q:{63,64,128,512,2048,2049})
    for(int gu:{0,1,2})for(int ru:{0,1,2})
    for(int mask=0;mask<32;++mask){
        bool f16=mask&1,stream=mask&2,full=mask&4,original=mask&8,enabled=mask&16;
        const bool expected=b>=512&&b<=65536&&q>=64&&q<=2048&&gu==1&&ru==1&&mask==31;
        assert(q4r_qsa_direct_prefill_shape(b,q,gu,ru,f16,stream,full,original,enabled)==expected);
        ++n;
    }
    assert(n==10368);
    puts("QSA direct prefill: 10368 exact shape/use-count/eligibility cases PASS (host)");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
