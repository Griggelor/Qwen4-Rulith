// Model-free differential for the exact exported Windows backend. No network or weight access.
#define NOMINMAX
#include <windows.h>
#include "ggml.h"
#include "ggml-alloc.h"
#include "ggml-backend.h"
#include "ggml-cpu.h"
#include "ggml-cuda.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

static void check(bool ok, const char *why) { if (!ok) throw std::runtime_error(why); }
struct api {
    HMODULE base=LoadLibraryW(L"ggml-base.dll");
    HMODULE cpu=LoadLibraryW(L"ggml-cpu.dll");
    HMODULE gpu=LoadLibraryW(L"ggml-hip.dll");
    template<class T> T lookup(HMODULE dll, const char *name) {
        FARPROC p=dll ? GetProcAddress(dll,name) : nullptr;
        check(p!=nullptr,name);
        return reinterpret_cast<T>(p);
    }
#define BIND(lib,fn) decltype(&::ggml_##fn) fn=lookup<decltype(&::ggml_##fn)>(lib,"ggml_" #fn)
    BIND(base,init); BIND(base,free); BIND(base,new_graph); BIND(base,new_tensor_4d);
    BIND(base,fp32_to_fp16); BIND(base,build_forward_expand); BIND(base,set_name);
    BIND(base,lightning_indexer); BIND(base,top_k);
    BIND(base,backend_alloc_ctx_tensors); BIND(base,backend_buffer_free);
    BIND(base,backend_supports_op); BIND(base,backend_graph_compute);
    BIND(base,backend_tensor_set); BIND(base,backend_tensor_get); BIND(base,backend_free);
    BIND(cpu,backend_cpu_init);
    BIND(gpu,backend_cuda_init); BIND(gpu,backend_cuda_get_device_count);
    BIND(gpu,backend_cuda_get_device_description); BIND(gpu,backend_cuda_get_device_memory);
#undef BIND
};

static void trial(api &a, ggml_backend_t backend, int cells, int rows, int streams, bool f16) {
    auto *ctx=a.init({size_t(8)<<20,nullptr,true});
    check(ctx!=nullptr,"arena");
    auto *g=a.new_graph(ctx);
    const int masks=streams==2 && rows%2 ? 1:streams;
    auto *q=a.new_tensor_4d(ctx,GGML_TYPE_F32,128,4,rows,streams);
    auto *k=a.new_tensor_4d(ctx,f16?GGML_TYPE_F16:GGML_TYPE_F32,128,1,cells,streams);
    auto *w=a.new_tensor_4d(ctx,GGML_TYPE_F32,4,rows,1,streams);
    auto *m=a.new_tensor_4d(ctx,GGML_TYPE_F16,cells,rows,1,masks);
    auto *scores=a.lightning_indexer(ctx,q,k,w,m);
    auto *ids=a.top_k(ctx,scores,2048);
    a.build_forward_expand(g,ids);
    check(a.backend_supports_op(backend,scores) && a.backend_supports_op(backend,ids),"unsupported op");
    auto *buffer=a.backend_alloc_ctx_tensors(ctx,backend);
    check(buffer!=nullptr,"buffer");
    std::mt19937 gen(6300+rows);
    auto put=[&](ggml_tensor *t,int count,bool half,bool mask) {
        std::vector<float> fp(half?0:count);
        std::vector<ggml_fp16_t> hp(half?count:0);
        for (int i=0;i<count;++i) {
            float v=float(int(gen()%8193)-4096)/8191.f;
            const int pos=i%cells, row=i/cells;
            if (mask) v=(row==2 || pos%13==0 || (row==1 && pos>=47) || pos+row>=cells) ? -INFINITY:0.f;
            if (half) hp[i]=a.fp32_to_fp16(v); else fp[i]=v;
        }
        if (half) a.backend_tensor_set(t,hp.data(),0,hp.size()*sizeof(hp[0]));
        else a.backend_tensor_set(t,fp.data(),0,fp.size()*sizeof(fp[0]));
    };
    put(q,128*4*rows*streams,false,false);
    put(w,4*rows*streams,false,false);
    put(k,128*cells*streams,f16,false);
    put(m,cells*rows*masks,true,true);
    std::vector<float> ref(size_t(cells)*rows*streams), data(ref.size());
    std::vector<int32_t> order(size_t(2048)*rows*streams),actual(order.size());
    for (int pass=0;pass<4;++pass) {
        a.set_name(scores,pass==3?"q4r63_nano_index":"reference63");
        check(a.backend_graph_compute(backend,g)==GGML_STATUS_SUCCESS,"compute");
        a.backend_tensor_get(scores,data.data(),0,data.size()*sizeof(float));
        a.backend_tensor_get(ids,actual.data(),0,actual.size()*sizeof(int32_t));
        if (!pass) {
            check(std::all_of(actual.begin(),actual.end(),[&](int i){return i>=0 && i<cells;}),"range");
            check(std::isfinite(data[1]) && data[0]==-INFINITY,"mask");
            ref=data; order=actual;
        } else {
            check(!std::memcmp(data.data(),ref.data(),ref.size()*sizeof(float)),pass==3?"packed scores":"unstable reference scores");
            check(actual==order,pass==3?"packed ordered IDs":"unstable reference IDs");
        }
    }
    a.backend_buffer_free(buffer);
    a.free(ctx);
    std::printf("MATCH cells=%d rows=%d streams=%d f16=%d scores=%zu ordered_ids=%zu\n",cells,rows,streams,int(f16),data.size(),order.size());
    std::fflush(stdout);
}

static int worker(bool cpu) {
    check(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_APPLICATION_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32)!=0,"dll paths");
    check(_putenv_s("GGML_CUDA_DISABLE_GRAPHS","1")==0,"graphs");
    check(_putenv_s("Q4R_NANO_INDEX63","1")==0,"index");
    api a;
    ggml_backend_t backend=nullptr;
    if (cpu) backend=a.backend_cpu_init();
    else {
        const int n=a.backend_cuda_get_device_count();
        int device=-1;
        for (int i=0;i<n;++i) {
            char desc[256]={};
            a.backend_cuda_get_device_description(i,desc,sizeof desc);
            if (std::strstr(desc,"8060S") || std::strstr(desc,"gfx1151")) {
                check(device<0,"ambiguous device");
                device=i;
            }
        }
        check(device>=0,"no 8060S");
        size_t available=0,total=0;
        a.backend_cuda_get_device_memory(device,&available,&total);
        check(available>=(size_t(4)<<30),"less than 4 GiB device reserve");
        backend=a.backend_cuda_init(device);
    }
    check(backend!=nullptr,"backend");
    if (cpu) {
        for (bool half:{false,true}) trial(a,backend,4096,4,1,half);
    } else {
        for (bool half:{false,true}) {
            for (int rows:{1,2,3,4,5,16}) trial(a,backend,4160,rows,2,half);
            for (int cells:{65535,65536,65537,131071,131072,131073,131328,134073,134144,262144})
                for (int rows:{1,2,3,4}) trial(a,backend,cells,rows,1,half);
        }
    }
    a.backend_free(backend);
    return 0;
}

// A fallback computing the same array is insufficient. Require the dispatch
// message from the shipped backend itself, captured only inside this process.
static int run(bool cpu) {
    wchar_t file[32768];
    const DWORD n=GetModuleFileNameW(nullptr,file,32768);
    check(n && n<32768,"path");
    SECURITY_ATTRIBUTES sa{sizeof(sa),nullptr,TRUE};
    HANDLE read=nullptr,write=nullptr;
    check(CreatePipe(&read,&write,&sa,0)!=0,"pipe");
    check(SetHandleInformation(read,HANDLE_FLAG_INHERIT,0)!=0,"pipe mode");
    STARTUPINFOW si{}; si.cb=sizeof(si); si.dwFlags=STARTF_USESTDHANDLES;
    si.hStdOutput=si.hStdError=write;
    si.hStdInput=CreateFileW(L"NUL",GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,&sa,OPEN_EXISTING,0,nullptr);
    check(si.hStdInput!=INVALID_HANDLE_VALUE,"null input");
    PROCESS_INFORMATION pi{};
    std::wstring cmd=std::wstring(L"\"")+file+(cpu?L"\" --inner-cpu":L"\" --inner-hip");
    check(CreateProcessW(file,cmd.data(),nullptr,nullptr,TRUE,0,nullptr,nullptr,&si,&pi)!=0,"child");
    CloseHandle(si.hStdInput); CloseHandle(write); CloseHandle(pi.hThread);
    std::string report;
    char chunk[4096]; DWORD got=0;
    while (ReadFile(read,chunk,sizeof chunk,&got,nullptr) && got) {
        if (report.size()<1024*1024) report.append(chunk,got);
    }
    CloseHandle(read);
    DWORD code=1;
    check(WaitForSingleObject(pi.hProcess,INFINITE)==WAIT_OBJECT_0 && GetExitCodeProcess(pi.hProcess,&code),"child status");
    CloseHandle(pi.hProcess);
    size_t i=0; int matches=0;
    while (i<report.size()) {
        auto end=report.find('\n',i);
        const auto line=report.substr(i,end-i);
        if (!line.compare(0,6,"MATCH ")) ++matches;
        if (!line.compare(0,6,"MATCH ") || !line.compare(0,8,"STOP63: ")) std::puts(line.c_str());
        if (end==std::string::npos) break;
        i=end+1;
    }
    check(code==0 && matches==(cpu?2:92),"incomplete comparison");
    check((report.find("Q4R_INDEX63 dispatch=1")!=std::string::npos)==!cpu,"dispatch not confirmed");
    std::puts(cpu?"PASS CPU control. HIP NOT_RUN":"PASS index scores and ordered IDs. Attention and speed NOT_RUN");
    return 0;
}

int main(int argc,char **argv) {
    const std::string arg=argc>1?argv[1]:"";
    const bool interactive=arg.empty();
    int status=1;
    try {
        if (arg=="--inner-cpu" || arg=="--inner-hip") return worker(arg=="--inner-cpu");
        check(interactive || arg=="--cpu","argument");
        status=run(!interactive);
    } catch (const std::exception &e) { std::fprintf(stderr,"STOP63: %s\n",e.what()); }
    if (interactive) { std::puts("Enter to close"); std::getchar(); }
    return status;
}
