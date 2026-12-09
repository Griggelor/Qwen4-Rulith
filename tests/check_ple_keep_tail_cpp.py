"""Compile and exercise actual patched pregather consumer, no storage/GPU needed."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
# Use exact fixture snapshots of the pinned function, then apply the same edits.
source=(root/"tests/fixtures/ple_take_pregathered.txt").read_text()
for spec_name in ("ple_keep_tail.json","ple_io_pool.json"):
    spec=json.loads((root/"instrumentation"/spec_name).read_bytes())
    for e in spec["edits"]:
        if e["before"] in source:
            assert source.count(e["before"])==1
            source=source.replace(e["before"],e["after"])
harness=r'''
#include <algorithm>
#include <atomic>
#include <cassert>
#include <condition_variable>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <vector>
#include <cstdio>
struct reader {
    const int64_t head_dim=2;
    mutable int64_t misses=0;
    void gather(const int32_t * rows,int64_t n,float * dst) const {
        misses+=n;
        for(int64_t i=0;i<n;++i){dst[i*2]=float(rows[i]);dst[i*2+1]=-float(rows[i]);}
    }
'''+source+r'''
    void announce(int32_t first,int n){
        pregathered p;
        for(int i=0;i<n;++i)p.rows.push_back(first+i);
        p.data.resize(n*2*sizeof(float));
        gather(p.rows.data(),n,reinterpret_cast<float*>(p.data.data()));
        misses=0;pre.push_back(std::move(p));
    }
    void verify(int32_t first,int n,bool expected){
        std::vector<int32_t> rows;
        for(int i=0;i<n;++i)rows.push_back(first+i);
        std::vector<uint8_t> out;
        assert(take_pregathered(rows.data(),n,out)==expected);
        if(expected){
            assert(out.size()==size_t(n)*2*sizeof(float));
            for(int i=0;i<n;++i){
                float a[2];memcpy(a,out.data()+i*sizeof(a),sizeof(a));
                assert(a[0]==float(rows[i])&&a[1]==-float(rows[i]));
            }
        }
    }
};
int main(int argc,char **){
    bool enabled=argc==2;
    for(int cut:{1,4,63,1024,2047}){
        reader r;r.announce(100,2048);
        r.verify(100,cut,true);assert(r.misses==0);
        r.verify(100+cut,2048-cut,enabled);assert(r.misses==0);
        assert(r.pre.empty());
    }
    {reader r;r.announce(100,4096);r.verify(100,1024,true);
     r.verify(1124,1024,enabled);r.verify(2148,2048,enabled);assert(r.pre.empty());}
    {reader r;r.announce(100,2048);r.verify(99,2049,true);assert(r.misses==1);assert(r.pre.empty());}
    {reader r;r.announce(100,2048);r.verify(99,1025,true);assert(r.misses==1);
     r.verify(1124,1024,enabled);assert(r.pre.empty());}
    {reader r;r.announce(100,2048);r.verify(3000,16,false);r.verify(100,2048,true);}
    puts("PLE exact prefix/suffix and partial overlap fixtures PASS");
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness)
    subprocess.run(["g++","-std=c++17","-pthread","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    import os
    disabled=subprocess.run([str(exe)],env={**os.environ,"Q4R_PLE_KEEP_TAIL":"0"},check=True,capture_output=True,text=True)
    enabled=subprocess.run([str(exe),"enabled"],env={**os.environ,"Q4R_PLE_KEEP_TAIL":"1"},check=True,capture_output=True,text=True)
    assert "Q4R_PLE_TAIL" not in disabled.stderr
    assert "Q4R_PLE_TAIL reused=1" in enabled.stderr
    assert enabled.stderr.count("Q4R_PLE_TAIL") <= 16
    print(enabled.stdout.strip())
