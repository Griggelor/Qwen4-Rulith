"""Test the entire exact patched lazy-reader header against real Windows files.

Only ggml type declarations and logging are stubbed; the F32 reader, cache,
gather, worker scheduling and Win32 I/O implementation are actual source.
No GPU/model or quantized numerical correctness claim.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"instrumentation"))
from apply_trace import transform
p=argparse.ArgumentParser()
p.add_argument("--source",type=Path,required=True)
a=p.parse_args()
policy=json.loads((root/"docs/engine-only-test-policy.json").read_bytes())
src=a.source.read_bytes()
for name,report in (("ple_keep_tail.json","ple-keep-tail-patch.json"),
                    ("ple_io_pool.json","ple-io-pool-patch.json"),
                    ("ple_small_direct.json","ple-small-direct-patch.json")):
    raw=(root/"instrumentation"/name).read_bytes()
    expected=policy["patches"][report]
    assert hashlib.sha256(raw).hexdigest()==expected["spec_sha256"]
    src=transform(src,json.loads(raw))
    assert hashlib.sha256(src).hexdigest()==expected["after_sha256"]

GGML=r'''
#pragma once
#include <cassert>
#include <cstdint>
#define GGML_ASSERT(x) assert(x)
enum ggml_type { GGML_TYPE_F32 };
using ggml_to_float_t=void (*)(const void *,float *,int64_t);
struct ggml_type_traits { ggml_to_float_t to_float; };
inline const ggml_type_traits * ggml_get_type_traits(ggml_type) {
    static const ggml_type_traits t{nullptr}; return &t;
}
'''
IMPL=r'''
#pragma once
#include <cstdio>
#include <string>
#include <malloc.h>
#define LLAMA_LOG_WARN(...) std::fprintf(stderr,__VA_ARGS__)
template<class... A> std::string format(const char * f,A... a) {
    char b[512];
    std::snprintf(b,sizeof(b),f,a...);
    return b;
}
'''
HARNESS=r'''
#include "llama-lazy-reader.h"
#include <cassert>
#include <thread>
#include <vector>
#include <cstring>
constexpr size_t floats=262144;
struct disk {
    wchar_t path[MAX_PATH]{};
    std::vector<float> data;
    explicit disk(int offset):data(floats) {
        wchar_t dir[MAX_PATH]{};
        assert(GetTempPathW(MAX_PATH,dir)>0);
        assert(GetTempFileNameW(dir,L"q4r",0,path)!=0);
        for(size_t i=0;i<data.size();++i) data[i]=float(int(i)+offset);
        HANDLE w=CreateFileW(path,GENERIC_WRITE,0,nullptr,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,nullptr);
        assert(w!=INVALID_HANDLE_VALUE);
        DWORD got=0;
        const DWORD size=static_cast<DWORD>(data.size()*sizeof(float));
        assert(WriteFile(w,data.data(),size,&got,nullptr)&&got==size);
        assert(CloseHandle(w));
    }
    HANDLE open(bool direct) const {
        HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                            FILE_FLAG_OVERLAPPED|(direct?FILE_FLAG_NO_BUFFERING:0),nullptr);
        assert(f!=INVALID_HANDLE_VALUE);return f;
    }
    ~disk(){DeleteFileW(path);}
};
void check(const llama_lazy_reader & r,const disk & d,int n,int seed) {
    std::vector<int32_t> ids;
    std::vector<float> out(static_cast<size_t>(n)*8,-1.f);
    for(int i=0;i<n;++i)ids.push_back((seed+((n-1-i)/2)*257)%31000);
    r.gather(ids.data(),n,out.data());
    for(size_t i=0;i<ids.size();++i){
        const float * expected=d.data.data()+static_cast<size_t>(ids[i])*8+r.base/sizeof(float);
        assert(std::memcmp(out.data()+i*8,expected,32)==0);
    }
}
void failure_then_retry(const llama_lazy_reader & r,const disk & d) {
    std::vector<int32_t> ids;
    for(int i=0;i<15;++i)ids.push_back(i*257);
    // For offset 4 this is a real short buffered read followed by EOF.
    ids.push_back(static_cast<int32_t>(floats/8-(r.base?1:0)));
    std::vector<float> out(16*8);
    bool failed=false;
    try{r.gather(ids.data(),16,out.data());}catch(const std::runtime_error &){failed=true;}
    assert(failed);
    check(r,d,32,331);
    check(r,d,32,331); // also exercise cached hit path
}
int main(){
    disk a(0),b(1000000);
    for(bool direct:{false,true}){
        // Declared rows deliberately extend past physical EOF to inject
        // failed reads. Normal rows always remain strictly inside the file.
        const size_t base=direct?0:4;
        llama_lazy_reader x(a.open(direct),base,32,static_cast<int64_t>(floats/8+256),4,GGML_TYPE_F32,8,direct);
        llama_lazy_reader y(b.open(direct),base,32,static_cast<int64_t>(floats/8+256),4,GGML_TYPE_F32,8,direct);
        for(int n:{1,16,32,63,64,96,256}){
            for(int i=0;i<3;++i){
                check(x,a,n,7+i);
                check(x,a,n,7+i);
                check(y,b,n,7+i);
            }
        }
        for(int i=0;i<3;++i)failure_then_retry(x,a);
        std::thread t1([&]{for(int i=0;i<15;++i)check(x,a,16,100+i);});
        std::thread t2([&]{for(int i=0;i<15;++i)check(x,a,32,200+i);});
        std::thread t3([&]{for(int i=0;i<15;++i)check(y,b,63,300+i);});
        t1.join();t2.join();t3.join();
    }
    std::puts("Exact full PLE header: buffered/direct byte parity, duplicate and cache rows, EOF/short-read recovery, mixed files, concurrent threads PASS");
}
'''
with tempfile.TemporaryDirectory() as d:
    cwd=Path(d)
    (cwd/"llama-lazy-reader.h").write_bytes(src)
    (cwd/"ggml.h").write_text(GGML,encoding="utf-8")
    (cwd/"llama-impl.h").write_text(IMPL,encoding="utf-8")
    source=cwd/"fixture.cpp";source.write_text(HARNESS,encoding="utf-8")
    exe=cwd/"fixture.exe"
    subprocess.run(["cl","/nologo","/std:c++17","/EHsc","/O2","/MD","/W3","/WX",
                    "/D_CRT_SECURE_NO_WARNINGS","/utf-8",str(source),"/Fe"+str(exe)],cwd=cwd,check=True)
    for cache in ("0","1"):
        for direct,scratch in (("0","0"),("1","0"),("0","1"),("1","1")):
            env={**os.environ,"STRIX_PLE_CACHE_MB":cache,"Q4R_PLE_DIRECT_SINGLE":direct,
                 "Q4R_PLE_GATHER_SCRATCH":scratch,"Q4R_PLE_IO_POOL":"1",
                 "Q4R_PLE_KEEP_TAIL":"0"}
            result=subprocess.run([str(exe)],cwd=cwd,env=env,capture_output=True,text=True,timeout=60)
            print("cache/direct/scratch",cache,direct,scratch,result.stdout,result.stderr)
            result.check_returncode()
            for flag,kind in ((direct,"direct"),(scratch,"scratch")):
                n=result.stderr.count("Q4R_PLE_SMALL active=1 kind="+kind)
                if (flag=="1" and not 1<=n<=16) or (flag=="0" and n):
                    raise RuntimeError("actual bounded small-path activation missing or unexpected")
