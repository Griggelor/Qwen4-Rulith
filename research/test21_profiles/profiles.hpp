#pragma once
#include <array>
#include <cstdint>
#include <string_view>
namespace q4r_profiles {
constexpr std::array<std::wstring_view,27> flags={
    L"Q4R_EXPERIMENTAL_MTP2_DEFER_HROW",
    L"Q4R_EXPERIMENTAL_MTP2_MARGIN_CAP",
    L"Q4R_EXPERIMENTAL_Q8_DIRECT_SCAN",
    L"Q4R_EXPERIMENTAL_HC_LATE_TAIL",
    L"Q4R_EXPERIMENTAL_HC_LATE_TAIL_DEPS",
    L"Q4R_EXPERIMENTAL_GDN_ALPHA",
    L"Q4R_EXPERIMENTAL_GDN_ALPHA_DT_DEP",
    L"Q4R_EXPERIMENTAL_QSA_RANK",
    L"Q4R_EXPERIMENTAL_QSA_RANK_ORDER",
    L"Q4R_EXPERIMENTAL_QSA_PAIR_WIDE",
    L"Q4R_EXPERIMENTAL_QSA_POOL_VIEWS",
    L"Q4R_EXPERIMENTAL_MTP_VISION_ADAPT",
    L"Q4R_EXPERIMENTAL_MTP_VISION_HISTORY",
    L"Q4R_EXPERIMENTAL_MTP_MASK_TILE",
    L"Q4R_EXPERIMENTAL_QSA_CACHE_REARM",
    L"Q4R_EXPERIMENTAL_MTP_SHARE_GATHER",
    L"Q4R_EXPERIMENTAL_MTP_MASK_TILE_CHECK",
    L"Q4R_EXPERIMENTAL_MTP_SHARE_GATHER_CHECK",
    L"Q4R_EXPERIMENTAL_QSA_RANK_CHECK",
    L"Q4R_Q8_DIRECT_SCAN_PLAN_CHECK",
    L"Q4R_Q8_DIRECT_SCAN_CHECK",
    L"Q4R_QSA_WAVE32_DECODE_CHECK",
    // The two old direct-scan labels are log markers. Reject them if inherited.
    L"Q4R_Q8_EXPERT_REUSE_CHECK",
    L"Q4R_EXPERIMENTAL_FRESH_SCORE",
    L"Q4R_EXPERIMENTAL_RANK_CACHE",
    L"Q4R_RANK_CACHE_CHECK",
    L"Q4R_EXPERIMENTAL_MTP_PRESENCE"
};
struct Profile {std::string_view name; bool graphs_off; uint32_t mask;};
constexpr uint32_t fresh=1u<<23, cache=1u<<24, check=1u<<25, presence=1u<<26;
constexpr std::array<Profile,6> profiles={{
    {"reference",false,0u},
    {"fresh-score",false,fresh},
    {"rank-cache-check",true,fresh|cache|check},
    {"rank-cache",false,fresh|cache},
    {"mtp-presence",false,fresh|presence},
    {"combined",false,fresh|cache|presence}
}};
constexpr const Profile * find(std::string_view name){
    for(const auto& p:profiles)if(p.name==name)return &p;
    return nullptr;
}
constexpr bool chosen(const Profile& p,size_t i){return (p.mask&(1u<<i))!=0;}
constexpr bool compatible(bool selected,bool exists,std::wstring_view value){
    // Refuse conflicting inherited switches rather than overriding the operator.
    // Unselected switches must be absent; zero is not assumed to be safe for
    // every downstream implementation.
    return !exists||(selected&&value==L"1");
}
constexpr std::wstring_view args_tail(std::wstring_view raw){
    // Windows CRT argv[0] rules are special. Leave every character of the
    // remaining command line intact (no re-quoting of model paths/arguments).
    bool quoted=false;
    for(size_t i=0;i<raw.size();++i){
        if(raw[i]==L'"')quoted=!quoted;
        else if(!quoted&&(raw[i]==L' '||raw[i]==L'\t'))return raw.substr(i);
    }
    return {};
}
}
