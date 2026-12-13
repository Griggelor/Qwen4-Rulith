#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "profiles.hpp"
#include <cstdio>
#include <cwchar>
using namespace q4r_profiles;
int wmain(int argc,wchar_t**argv){
    std::printf("FIXTURE_PID=%lu\n",(unsigned long)GetCurrentProcessId());
    for(size_t i=0;i<flags.size();++i){
        wchar_t b[8]{};
        DWORD n=GetEnvironmentVariableW(flags[i].data(),b,8);
        if(n==1&&b[0]==L'1')std::printf("FLAG=%zu\n",i);
        else if(n)std::printf("UNEXPECTED_FLAG=%zu\n",i);
    }
    // Read the engine key independently of the profile table.
    wchar_t rc[8]{};
    DWORD nr=GetEnvironmentVariableW(L"Q4R_Q8_EXPERT_REUSE_CHECK",rc,8);
    std::printf("REUSE_CHECK=%d\n",int(nr==1&&rc[0]==L'1'));
    wchar_t g[8]{};DWORD gn=GetEnvironmentVariableW(L"GGML_CUDA_DISABLE_GRAPHS",g,8);
    std::printf("GRAPHS=%d\n",int(gn==1&&g[0]==L'1'));
    for(int i=1;i<argc;++i){
        std::printf("ARG=");
        for(const wchar_t* p=argv[i];*p;++p)std::printf("%04x",(unsigned)*p);
        std::puts("");
    }
    std::fflush(stdout);
    if(argc>1&&std::wcscmp(argv[1],L"--sleep")==0)Sleep(60000);
    return 17;
}
