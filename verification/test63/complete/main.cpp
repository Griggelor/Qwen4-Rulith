// Only the process defaults change. Keep validation, path fix, atomic job
// assignment, handle inheritance and argument forwarding from Test26.
#define main q4r_profile_entry26
#include "../../../research/test26_profiles/launcher.cpp"
#undef main
struct option63 { const wchar_t *key; const wchar_t *value; };
#include "options63.h"

static bool permitted63(const wchar_t *key) {
    const auto value=env(key);
    return !value || *value==L"1";
}
static void select_variant63() {
    const bool permit=permitted63(L"Q4R_TEST63") && permitted63(L"Q4R_TEST62");
    int changed=0, matched=0;
    for (const auto &item: options63) {
        if (!permit) break;
        const bool inherited=env(item.key).has_value();
        if (!inherited) {
            if (!SetEnvironmentVariableW(item.key,item.value)) fail("set_variant63");
            const auto v=env(item.key);
            if (!v || *v!=item.value) fail("readback_variant63");
            ++changed;
        }
        const auto v=env(item.key);
        const bool ok=v && *v==item.value;
        if (ok) ++matched;
        // Never echo raw environment values, command lines or private paths.
        std::fprintf(stderr,"Q4R_OPTION63 key=%ls inherited=%d matched=%d\n",
                     item.key,int(inherited),int(ok));
    }
    std::fprintf(stderr,"Q4R_VARIANT63 profile=%s set=%d requested=%d matched=%d\n",
                 label63,changed,int(matched==int(sizeof(options63)/sizeof(options63[0]))),matched);
    std::fprintf(stderr,"Q4R_COMPLETE63 permitted=%d timeline_override=%d diagnostic=1\n",
                 int(permit),int(env(L"STRIX_GPU_TIMELINE").has_value()));
    std::fflush(stderr);
}
int main() {
    try { select_variant63(); return q4r_profile_entry26(); }
    catch (...) { return 125; }
}
