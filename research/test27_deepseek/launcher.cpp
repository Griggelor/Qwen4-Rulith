#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif
#include <windows.h>
#include "../test26_profiles/profiles.hpp"
#include "route.hpp"
#include <cstring>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <stdexcept>
#include <optional>

namespace fs=std::filesystem;
using namespace q4r_profiles;
struct Handle {
    HANDLE value=nullptr;
    explicit Handle(HANDLE h=nullptr):value(h){}
    Handle(const Handle&)=delete;Handle& operator=(const Handle&)=delete;
    ~Handle(){if(value&&value!=INVALID_HANDLE_VALUE)CloseHandle(value);}
    bool valid()const{return value&&value!=INVALID_HANDLE_VALUE;}
};
[[noreturn]] static void fail(const char* stage){
    const DWORD error=GetLastError();
    std::fprintf(stderr,"Q4R_PROFILE_LAUNCHER schema=1 error=%s win32=%lu\n",stage,(unsigned long)error);
    throw std::runtime_error(stage);
}
static fs::path directory(){
    std::vector<wchar_t> b(32768);
    DWORD n=GetModuleFileNameW(nullptr,b.data(),static_cast<DWORD>(b.size()));
    if(!n||n>=b.size())fail("module_path");
    return fs::path(std::wstring(b.data(),n)).parent_path();
}
static std::optional<std::wstring> env(const wchar_t* name){
    SetLastError(ERROR_SUCCESS);
    DWORD n=GetEnvironmentVariableW(name,nullptr,0);
    if(!n){
        const DWORD e=GetLastError();
        if(e==ERROR_ENVVAR_NOT_FOUND)return std::nullopt;
        if(e==ERROR_SUCCESS)return std::wstring();
        fail("read_environment");
    }
    std::wstring b(n,L'\0');
    DWORD got=GetEnvironmentVariableW(name,b.data(),n);
    if(!got||got>=n)fail("environment_changed");
    b.resize(got);return b;
}
static HANDLE stream_handle(DWORD id,bool input){
    HANDLE result=nullptr;
    HANDLE original=GetStdHandle(id);
    if(original&&original!=INVALID_HANDLE_VALUE){
        if(!DuplicateHandle(GetCurrentProcess(),original,GetCurrentProcess(),&result,0,TRUE,DUPLICATE_SAME_ACCESS))fail("std_handle_duplicate");
        return result;
    }
    SECURITY_ATTRIBUTES sa{sizeof(sa),nullptr,TRUE};
    result=CreateFileW(L"NUL",input?GENERIC_READ:GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,&sa,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(result==INVALID_HANDLE_VALUE)fail("std_handle_null");
    return result;
}
struct Attributes {
    std::vector<unsigned char> storage;
    LPPROC_THREAD_ATTRIBUTE_LIST list=nullptr;
    Attributes(){
        SIZE_T bytes=0;
        InitializeProcThreadAttributeList(nullptr,2,0,&bytes);
        if(!bytes)fail("attributes_size");
        storage.resize(bytes);
        auto p=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(storage.data());
        if(!InitializeProcThreadAttributeList(p,2,0,&bytes))fail("attributes_init");
        list=p;
    }
    ~Attributes(){if(list)DeleteProcThreadAttributeList(list);}
};
static BOOL WINAPI console_handler(DWORD type){
    // The child shares the console and receives the same Ctrl+C/Break.
    // Keep the wrapper alive until the child's ordinary shutdown finishes.
    return type==CTRL_C_EVENT||type==CTRL_BREAK_EVENT;
}
static DWORD spawn(const fs::path& child, std::wstring command);
static DWORD original(){
    const fs::path dir=directory(),child=dir/L"q4r-pathfix.exe";
    std::ifstream in(dir/L"q4r-profile.txt",std::ios::binary);
    char raw[64]{};
    if(!in)fail("profile_missing");
    in.read(raw,sizeof(raw));
    if(in.gcount()<=0||in.gcount()>=sizeof(raw)||in.bad())fail("profile_size");
    std::string name(raw,static_cast<size_t>(in.gcount()));
    if(!name.empty()&&name.back()=='\n')name.pop_back();
    if(!name.empty()&&name.back()=='\r')name.pop_back();
    const Profile* p=find(name);
    if(!p)fail("profile_not_allowed");
    if(!fs::is_regular_file(child))fail("pathfix_missing");
    for(size_t i=0;i<flags.size();++i){
        auto v=env(flags[i].data());
        if(!compatible(chosen(*p,i),v.has_value(),v?*v:std::wstring_view{}))fail("inherited_experiment_conflict");
    }
    const auto mode=env(L"STRIX_IDX_SCORE_DEC");
    if(mode && *mode!=L"1")fail("inherited_score_conflict");
    const auto graphs=env(L"GGML_CUDA_DISABLE_GRAPHS");
    // The locked HIP backend disables graph capture on existence, even "0".
    if(!compatible(p->graphs_off,graphs.has_value(),graphs?*graphs:std::wstring_view{}))fail("inherited_graph_conflict");
    // Process-only settings; no registry, files, parent or global changes.
    for(size_t i=0;i<flags.size();++i){
        if(chosen(*p,i)&&!SetEnvironmentVariableW(flags[i].data(),L"1"))fail("set_experiment");
    }
    if(p->graphs_off&&!SetEnvironmentVariableW(L"GGML_CUDA_DISABLE_GRAPHS",L"1"))fail("set_graphs");
    std::wstring command=L"\""+child.wstring()+L"\"";
    command.append(args_tail(GetCommandLineW()));
    std::fprintf(stderr,"Q4R_TEST26_PROFILE schema=1 selected=%s graphs_off=%d\n",name.c_str(),int(p->graphs_off));
    return spawn(child,std::move(command));
}
static DWORD spawn(const fs::path& child, std::wstring command){
    Handle job(CreateJobObjectW(nullptr,nullptr));
    if(!job.valid())fail("job_create");
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};
    limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if(!SetInformationJobObject(job.value,JobObjectExtendedLimitInformation,&limits,sizeof(limits)))fail("job_limits");
    Handle stdin_h(stream_handle(STD_INPUT_HANDLE,true)),stdout_h(stream_handle(STD_OUTPUT_HANDLE,false)),
           stderr_h(stream_handle(STD_ERROR_HANDLE,false));
    HANDLE inherit[]={stdin_h.value,stdout_h.value,stderr_h.value};
    HANDLE jobs[]={job.value};
    Attributes attrs;
    if(!UpdateProcThreadAttribute(attrs.list,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,inherit,sizeof(inherit),nullptr,nullptr))fail("handle_list");
    // Atomic assignment at creation avoids a suspended orphan if Studio
    // terminates this wrapper before an ordinary AssignProcessToJobObject.
    if(!UpdateProcThreadAttribute(attrs.list,0,PROC_THREAD_ATTRIBUTE_JOB_LIST,jobs,sizeof(jobs),nullptr,nullptr))fail("job_list");
    STARTUPINFOEXW si{};si.StartupInfo.cb=sizeof(si);si.StartupInfo.dwFlags=STARTF_USESTDHANDLES;
    si.StartupInfo.hStdInput=stdin_h.value;si.StartupInfo.hStdOutput=stdout_h.value;si.StartupInfo.hStdError=stderr_h.value;
    si.lpAttributeList=attrs.list;
    PROCESS_INFORMATION pi{};
    if(!SetConsoleCtrlHandler(console_handler,TRUE))fail("console_handler");
    std::fflush(stderr);
    if(!CreateProcessW(child.c_str(),command.data(),nullptr,nullptr,TRUE,
            EXTENDED_STARTUPINFO_PRESENT|CREATE_SUSPENDED,nullptr,nullptr,&si.StartupInfo,&pi))fail("child_create");
    Handle process(pi.hProcess),thread(pi.hThread);
    if(ResumeThread(thread.value)==DWORD(-1))fail("child_resume");
    if(WaitForSingleObject(process.value,INFINITE)!=WAIT_OBJECT_0)fail("child_wait");
    DWORD code=0;
    if(!GetExitCodeProcess(process.value,&code))fail("child_exit_code");
    return code;
}

// Resolve the same local HIP runtime used by the child. No SDK, PATH
// lookup, system HIP DLL or second device's reported memory is used.
template<class T> static T symbol(HMODULE lib, const char* name) {
    auto entry=GetProcAddress(lib,name);
    T fn=nullptr;
    static_assert(sizeof(entry)==sizeof(fn));
    std::memcpy(&fn,&entry,sizeof(fn));
    return fn;
}
static unsigned free_mib(const fs::path& backend) {
    auto lib=LoadLibraryExW((backend/L"amdhip64_7.dll").c_str(),nullptr,
                            LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
    if(!lib)return 0;
    auto count=symbol<int(*)(int*)>(lib,"hipGetDeviceCount");
    auto info=symbol<int(*)(size_t*,size_t*)>(lib,"hipMemGetInfo");
    int devices=0;
    size_t available=0,total=0;
    if(!count || !info || count(&devices)!=0 || devices!=1 ||
       info(&available,&total)!=0 || !available || available>total)return 0;
    return unsigned(available/(1024*1024));
}
static DWORD route(ds27::Argv args) {
    using namespace ds27;
    auto model=value(args,{L"--model",L"-m"});
    if(!model) model=env(L"LLAMA_ARG_MODEL");
    const auto dir=directory();
    const bool direct=_wcsicmp(dir.filename().c_str(),L"ds41")==0;
    const auto arch=model ? inspect(fs::path(*model)) : Arch::unknown;
    const bool reject=direct && arch==Arch::other;
    const bool ds=direct || arch==Arch::deepseek41;
    const char* header=arch==Arch::deepseek41 ? "ds41" : arch==Arch::other ? "other" :
                       model ? "unresolved" : "no_model";
    std::fprintf(stderr,"Q4R_ROUTER27 schema=1 revision=27.2 route=%s selector=%s header=%s\n",
                 reject ? "reject" : ds ? "ds41" : "rulith",direct ? "ds41" : "hip",header);
    if(reject){SetLastError(ERROR_INVALID_DATA);fail("ds41_wrong_arch_use_hip");}
    if(!ds)return original();
    const auto backend=dir.parent_path()/L"ds41";
    const auto child=backend/L"q4r-ds41.exe";
    const auto catalog=backend/L"rocblas"/L"library";
    if(!fs::is_regular_file(child) || !fs::is_regular_file(catalog/L"gfx1151"/L"TensileLibrary_lazy_gfx1151.dat")
       || !fs::is_regular_file(backend.parent_path()/L".kpack"/L"blas_lib_gfx1151.kpack"))fail("deepseek_payload");
    if(!SetEnvironmentVariableW(L"ROCBLAS_TENSILE_LIBPATH",catalog.c_str()))fail("deepseek_catalog");
    const bool probe=has(args,{L"--version",L"--help",L"-h",L"--list-devices"});
    // Query in a short-lived job child. The Studio launcher retains no HIP context.
    auto p=plan(std::move(args),env,[&](){
        if(probe)return 0u;
        auto self=directory()/L"llama-server.exe";
        DWORD mib=spawn(self,quote(self)+L" --q4r-ds27-query-free");
        return mib>=4096 && mib<=256*1024 ? unsigned(mib) : 0u;
    },arch==Arch::deepseek41);
    if(env(L"LLAMA_ARG_MOE_CACHE_MIB")==std::optional<std::wstring>(L"auto")
       && !SetEnvironmentVariableW(L"LLAMA_ARG_MOE_CACHE_MIB",nullptr))fail("deepseek_env");
    std::wstring command=quote(child.wstring());
    for(const auto& arg:p.args){command+=L' ';command+=quote(arg);}
    if(command.size()>=32767)fail("deepseek_command_length");
    std::fprintf(stderr,"Q4R_DS27 schema=1 arch=deepseek41 local_catalog=1 mmap=%d lazy=%d cpu_moe=%d "
                 "cache_auto=%d free_gpu_mib=%u cache_mib=%u\n",
                 int(p.mapped),int(p.lazy),int(p.cpu_moe),int(p.auto_cache),p.free_mib,p.cache_mib);
    std::fprintf(stderr,"Q4R_PREFILL27 schema=1 auto=%d batch=%u ubatch=%u fit_mib=%u\n",
                 int(p.auto_prefill),p.batch,p.ubatch,p.fit_mib);
    return spawn(child,std::move(command));
}
int wmain(int argc, wchar_t** argv){
    try{
        if(argc==2 && std::wstring_view(argv[1])==L"--q4r-ds27-query-free")
            ExitProcess(free_mib(directory().parent_path()/L"ds41"));
        ExitProcess(route(ds27::Argv(argv+1,argv+argc)));
    }
    catch(...){return 125;}
}
