#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <memory>
__declspec(dllexport) int llama_server(int argc, char ** argv) {
    char * raw = nullptr;
    size_t size = 0;
    const auto rc = _dupenv_s(&raw, &size, "ROCBLAS_TENSILE_LIBPATH");
    std::unique_ptr<char, decltype(&std::free)> holder(raw, &std::free);
    if (rc != 0) return 94;
    const char * p = raw;
    char os[32768] = {};
    DWORD n = GetEnvironmentVariableA("ROCBLAS_TENSILE_LIBPATH", os, static_cast<DWORD>(sizeof(os)));
    if (argc != 3 || !p || std::strcmp(p, argv[1]) || n == 0 ||
        n >= sizeof(os) || std::strcmp(os, p) || std::strcmp(argv[2], "argument with spaces")) return 93;
    std::puts("Q4R_MOCK path_matches=1 argv_matches=1");
    return 37;
}
