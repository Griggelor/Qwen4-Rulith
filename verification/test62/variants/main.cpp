// Same in-process C++ entry point and arguments as upstream tools/server/main.cpp.
// Each experimental package requests ONE option, only for this process.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
__declspec(dllimport) int llama_server(int, char **);
#if Q4R_VARIANT == 1
constexpr auto flag = "Q4R_NANO_PREFILL62";
constexpr auto profile = "PP";
#elif Q4R_VARIANT == 2
constexpr auto flag = "Q4R_NANO_TABLE62";
constexpr auto profile = "MTP";
#else
#error Unknown variant
#endif
static bool absent(const char * name) {
    char value[2];
    SetLastError(ERROR_SUCCESS);
    return GetEnvironmentVariableA(name, value, sizeof value) == 0 &&
           GetLastError() == ERROR_ENVVAR_NOT_FOUND && !std::getenv(name);
}
int main(int argc, char ** argv) {
    const char * master = std::getenv("Q4R_TEST62");
    const bool permitted = master ? !std::strcmp(master, "1") : absent("Q4R_TEST62");
    const bool requested = permitted && absent(flag);
    if (requested && _putenv_s(flag,"1") != 0) return 125;
    const char * value = std::getenv(flag);
    const bool on = permitted && value && !std::strcmp(value, "1");
    if (requested && !on) return 125;
    std::fprintf(stderr, "Q4R_VARIANT62 profile=%s set=%d requested=%d\n", profile, int(requested), int(on));
    return llama_server(argc, argv);
}
