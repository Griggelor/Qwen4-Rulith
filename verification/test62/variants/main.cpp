// Retain the verified profile launcher's normal validation, path fix,
// process lifetime, Unicode command line and handle inheritance.
#define main q4r_profile_entry26
#include "../../../research/test26_profiles/launcher.cpp"
#undef main

static void select_variant62() {
#if Q4R_VARIANT == 1
    constexpr auto variable62 = L"Q4R_NANO_PREFILL62";
    constexpr auto label62 = "PP";
#elif Q4R_VARIANT == 2
    constexpr auto variable62 = L"Q4R_NANO_TABLE62";
    constexpr auto label62 = "MTP";
#else
#error Unknown variant
#endif
    const auto master62 = env(L"Q4R_TEST62");
    const bool permit62 = !master62 || *master62 == L"1";
    const bool set62 = permit62 && !env(variable62).has_value();
    if (set62 && !SetEnvironmentVariableW(variable62,L"1")) fail("select_variant62");
    const auto value62 = env(variable62);
    const bool request62 = permit62 && value62 && *value62 == L"1";
    if (set62 && !request62) fail("readback_variant62");
    std::fprintf(stderr,"Q4R_VARIANT62 profile=%s set=%d requested=%d\n",label62,int(set62),int(request62));
    std::fflush(stderr);
}
int main() {
    try { select_variant62(); return q4r_profile_entry26(); }
    catch (...) { return 125; }
}
