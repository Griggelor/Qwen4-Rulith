"""Compile the actual pinned patched unbuffered routine and exercise Windows disk I/O.

No GPU, ggml library or model required. Source hash gates are checked before
extracting the native function; the C++ fixture uses real Win32 APIs.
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
for name,report in (("ple_keep_tail.json","ple-keep-tail-patch.json"),("ple_io_pool.json","ple-io-pool-patch.json")):
    raw=(root/"instrumentation"/name).read_bytes()
    expected=policy["patches"][report]
    assert hashlib.sha256(raw).hexdigest()==expected["spec_sha256"]
    src=transform(src,json.loads(raw))
    assert hashlib.sha256(src).hexdigest()==expected["after_sha256"]
s=src.decode("utf-8")
def exact_range(first,last):
    if s.count(first)!=1 or s.count(last)!=1:
        raise ValueError("ambiguous fixture source anchor")
    return s[s.index(first):s.index(last)]
io=exact_range("    struct io_context {","    void read_at(")
routine=exact_range("    static bool q4r_ple_io_pool() {","\n#else\n    using file_handle = int;")
harness=r'''
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <malloc.h>
#include <algorithm>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>
#include <utility>
#include <vector>
template<class... A> std::string format(const char * f,A... a) {
    char b[512];
    std::snprintf(b,sizeof(b),f,a...);
    return b;
}
struct reader {
    HANDLE fd;
    const size_t base=0,row_size=32;
    const int64_t head_dim=8;
    void (*to_float)(const void*,float*,int64_t)=nullptr;
    static constexpr int STRIX_IO_DEPTH=16;
    static constexpr size_t UNBUF_PAGE=4096;
'''+io+routine+r'''
};
constexpr size_t floats=262144;
struct disk {
    HANDLE fd=INVALID_HANDLE_VALUE;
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
        fd=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,
                       FILE_FLAG_NO_BUFFERING|FILE_FLAG_OVERLAPPED,nullptr);
        assert(fd!=INVALID_HANDLE_VALUE);
    }
    ~disk() { if(fd!=INVALID_HANDLE_VALUE) CloseHandle(fd); DeleteFileW(path); }
};
void check(const disk & d,int n,int seed,bool single) {
    reader r{d.fd};
    std::vector<std::pair<int32_t,int32_t>> pairs;
    std::vector<float> out(static_cast<size_t>(n)*8,-1.f);
    std::vector<uint8_t> raw(static_cast<size_t>(n)*32,0);
    for(int i=0;i<n;++i) {
        // duplicate IDs and page-separated rows, with destinations out of file order.
        int row=(seed+(i/2)*257)%31000;
        pairs.emplace_back(row,n-1-i);
    }
    std::sort(pairs.begin(),pairs.end());
    r.run_range_unbuffered(pairs,0,n,out.data(),raw.data(),single);
    for(size_t i=0;i<pairs.size();++i) {
        auto [row,dest]=pairs[i];
        const float * expected=d.data.data()+static_cast<size_t>(row)*8;
        assert(std::memcmp(out.data()+static_cast<size_t>(dest)*8,expected,32)==0);
        if(i==0||pairs[i-1].first!=row)
            assert(std::memcmp(raw.data()+i*32,expected,32)==0);
    }
}
int main() {
    disk a(0),b(1000000);
    for(int i=0;i<30;++i) {
        int n=(i%2)?32:16;
        check(a,n,7+i,true);
        check(b,n,11+i,true);
        check(a,64,19+i,false);
    }
    // A real EOF error with several reads potentially outstanding. The next
    // valid read on the same thread/pool must still be exact.
    for(int rep=0;rep<4;++rep) {
        reader r{a.fd};
        std::vector<std::pair<int32_t,int32_t>> pairs;
        for(int i=0;i<15;++i)pairs.emplace_back(i*257,i);
        pairs.emplace_back(static_cast<int32_t>(floats/8+256),15);
        std::vector<float> out(16*8);
        bool failed=false;
        try { r.run_range_unbuffered(pairs,0,16,out.data(),nullptr,true); }
        catch(const std::runtime_error &) { failed=true; }
        assert(failed);
        check(a,32,31+rep,true);
        check(b,32,51+rep,true);
    }
    std::thread t1([&]{for(int i=0;i<20;++i)check(a,16,101+i,true);});
    std::thread t2([&]{for(int i=0;i<20;++i)check(b,32,201+i,true);});
    t1.join();t2.join();
    std::puts("Actual PLE Win32 aligned direct I/O: byte parity, duplicate rows, mixed files, EOF recovery, concurrent threads PASS");
}
'''
with tempfile.TemporaryDirectory() as d:
    cwd=Path(d)
    source=cwd/"fixture.cpp"
    source.write_text(harness,encoding="utf-8")
    exe=cwd/"fixture.exe"
    subprocess.run(["cl","/nologo","/std:c++17","/EHsc","/O2","/MD","/W4","/WX",
                    "/D_CRT_SECURE_NO_WARNINGS","/utf-8",str(source),"/Fe"+str(exe)],cwd=cwd,check=True)
    for enable in ("0","1"):
        run=subprocess.run([str(exe)],cwd=cwd,env={**os.environ,"Q4R_PLE_IO_POOL":enable},
                           capture_output=True,text=True,timeout=60)
        print(run.stdout,run.stderr)
        run.check_returncode()
        n=run.stderr.count("Q4R_PLE_IO_POOL active=1 reused=1")
        if (enable=="1" and not 1<=n<=16) or (enable=="0" and n):
            raise RuntimeError("actual resource reuse evidence missing or unbounded")
