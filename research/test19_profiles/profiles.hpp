#pragma once
#include <array>
#include <cstdint>
#include <string_view>
namespace q4r_profiles {
constexpr std::array<std::wstring_view,23> flags={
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
    L"Q4R_Q8_EXPERT_REUSE_CHECK"
};
struct Profile {std::string_view name; bool graphs_off; uint32_t mask;};
constexpr std::array<Profile,21> profiles={{
    {"reference",false,0u},
    {"reference-graphs-off",true,0u},
    {"direct-scan",false,(1u<<2)},
    {"direct-scan-check",true,(1u<<2)|(1u<<22)},
    {"late-tail",false,(1u<<3)|(1u<<4)},
    {"gdn-alpha",false,(1u<<5)|(1u<<6)},
    {"qsa-rank",false,(1u<<7)},
    {"qsa-rank-check",true,(1u<<7)|(1u<<18)},
    {"qsa-rank-order",false,(1u<<8)},
    {"qsa-pool-views",false,(1u<<10)},
    {"vision-history",false,(1u<<12)},
    {"mtp-defer",false,(1u<<0)},
    {"mtp-mask-tile",false,(1u<<13)},
    {"mtp-mask-tile-check",true,(1u<<13)|(1u<<16)},
    {"mtp-gather",true,(1u<<15)},
    {"mtp-gather-check",true,(1u<<15)|(1u<<17)},
    {"mtp-margin",false,(1u<<1)},
    {"vision-adapt",false,(1u<<11)},
    {"qsa-wide-pair",false,(1u<<9)},
    {"qsa-wide-pair-check",true,(1u<<9)|(1u<<21)},
    {"cache-rearm",false,(1u<<14)}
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
