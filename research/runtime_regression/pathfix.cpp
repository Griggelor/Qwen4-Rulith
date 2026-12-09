// Test02-PathFix: select the app-local catalog before any engine/HIP DLL load.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <filesystem>
#include <memory>
#include <string>
#include <vector>
namespace fs = std::filesystem;
static constexpr const char * key = "ROCBLAS_TENSILE_LIBPATH";
static constexpr const wchar_t * wkey = L"ROCBLAS_TENSILE_LIBPATH";
static int fail(const char * why) {
    std::fprintf(stderr, "Q4R_ROCBLAS_PATH error=%s\n", why);
    return 78;
}
static bool file_present(const fs::path & p) {
    DWORD a = GetFileAttributesW(p.c_str());
    return a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY);
}
static bool narrow_exact(const std::wstring & w, std::string & result) {
    UINT cp = GetACP();
    BOOL replaced = FALSE;
    DWORD flags = cp == CP_UTF8 ? WC_ERR_INVALID_CHARS : WC_NO_BEST_FIT_CHARS;
    BOOL * bad = cp == CP_UTF8 ? nullptr : &replaced;
    int n = WideCharToMultiByte(cp, flags, w.c_str(), -1, nullptr, 0, nullptr, bad);
    if (n <= 0 || replaced) return false;
    std::vector<char> b(static_cast<size_t>(n));
    if (WideCharToMultiByte(cp, flags, w.c_str(), -1, b.data(), n, nullptr, bad) != n || replaced) return false;
    result.assign(b.data());
    return true;
}
static bool read_catalog(std::string & value, bool & present) {
    char * raw = nullptr;
    size_t size = 0;
    const auto rc = _dupenv_s(&raw, &size, key);
    std::unique_ptr<char, decltype(&std::free)> holder(raw, &std::free);
    if (rc != 0) return false;
    present = raw != nullptr;
    value = present ? raw : "";
    return true;
}
int main(int argc, char ** argv) {
    try {
        std::vector<wchar_t> name(32768);
        DWORD n = GetModuleFileNameW(nullptr, name.data(), static_cast<DWORD>(name.size()));
        if (!n || n >= name.size()) return fail("executable_path");
        const auto hip = fs::path(std::wstring(name.data(), n)).parent_path();
        const auto lib = hip / L"rocblas" / L"library";
        const auto impl = hip / L"llama-server-impl.dll";
        if (!file_present(hip / L"rocblas.dll") ||
            !file_present(lib / L"gfx1151" / L"TensileLibrary_lazy_gfx1151.dat") ||
            !file_present(hip.parent_path() / L".kpack" / L"blas_lib_gfx1151.kpack") ||
            !file_present(impl)) return fail("incomplete_local_bundle");
        std::string narrow;
        if (!narrow_exact(lib.wstring(), narrow)) return fail("catalog_path_encoding");
        // Longest suffix in the exact Test02 archive is 95 bytes incl separator.
        if (narrow.size() + 95 >= MAX_PATH) return fail("catalog_path_too_long");
        std::string old;
        bool present = false;
        if (!read_catalog(old, present)) return fail("catalog_environment");
        const bool changed = present && narrow != old;
        // Set shared dynamic UCRT and OS environment before loading server impl.
        if (_putenv_s(key, narrow.c_str()) != 0 ||
            !SetEnvironmentVariableW(wkey, lib.c_str())) return fail("catalog_environment");
        std::string actual;
        if (!read_catalog(actual, present) || !present || actual != narrow) return fail("catalog_environment");
        std::vector<wchar_t> check(32768);
        DWORD m = GetEnvironmentVariableW(wkey, check.data(), static_cast<DWORD>(check.size()));
        if (!m || m >= check.size() || lib.wstring() != check.data()) return fail("catalog_environment");
        std::fprintf(stderr, "Q4R_ROCBLAS_PATH schema=1 local=1 replaced=%d\n", int(changed));
        std::fflush(stderr);
        HMODULE module = LoadLibraryExW(impl.c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
        if (!module) {
            std::fprintf(stderr, "Q4R_ROCBLAS_PATH engine_load_error=%lu\n", GetLastError());
            return 79;
        }
        FARPROC address = GetProcAddress(module, "?llama_server@@YAHHPEAPEAD@Z");
        if (!address) return fail("server_entrypoint");
        using server_fn = int (*)(int, char **);
        static_assert(sizeof(server_fn) == sizeof(address));
        server_fn server = nullptr;
        std::memcpy(&server, &address, sizeof(server));
        // Original main delegates directly; preserve process/argv/exit semantics.
        // Leave DLLs loaded until process termination.
        return server(argc, argv);
    } catch (const std::exception &) {
        return fail("launcher_exception");
    }
}
