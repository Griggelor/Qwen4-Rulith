#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <string_view>
#include <initializer_list>
#include <utility>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>

namespace ds27 {
using Argv = std::vector<std::wstring>;
namespace fs = std::filesystem;

// Only inspect GGUF v2/v3 metadata. Bound both the bytes traversed and
// the number of variable-size records, even for sparse or corrupt files.
enum class Arch { unknown, other, deepseek41 };
struct Header {
    std::istream & in;
    uint64_t remaining = 32 * 1024 * 1024;
    uint64_t strings = 262144;

    bool read(void * dst, uint64_t size) {
        if (size > remaining) return false;
        remaining -= size;
        return bool(in.read(static_cast<char *>(dst), static_cast<std::streamsize>(size)));
    }
    template<class T> bool get(T & value) { return read(&value, sizeof(value)); }
    bool skip(uint64_t n) {
        if (n > remaining) return false;
        remaining -= n;
        return bool(in.seekg(static_cast<std::streamoff>(n), std::ios::cur));
    }
    bool string(std::string & result, uint64_t max) {
        uint64_t n;
        if (!get(n) || n > max) return false;
        result.resize(static_cast<size_t>(n));
        return read(result.data(), n);
    }
    bool values(uint32_t type, uint64_t n) {
        constexpr std::array<unsigned,13> width{{1,1,2,2,4,4,4,1,0,0,8,8,8}};
        if (type == 8) {
            if (n > strings) return false;
            strings -= n;
            for (uint64_t i=0; i<n; ++i) {
                uint64_t size;
                if (!get(size) || !skip(size)) return false;
            }
            return true;
        }
        return type < width.size() && width[type] && n <= remaining/width[type] && skip(n*width[type]);
    }
    Arch architecture() {
        uint32_t magic, version;
        // A metadata-only first shard can describe tensors stored in later parts.
        // Leave validation of the full tensor set to the loader.
        uint64_t tensors, count;
        if (!get(magic) || magic != 0x46554747 || !get(version) || (version != 2 && version != 3)
            || !get(tensors) || !get(count) || count > 65536) return Arch::unknown;
        for (uint64_t i=0; i<count; ++i) {
            std::string key;
            uint32_t type;
            if (!string(key, 65535) || !get(type)) return Arch::unknown;
            if (key == "general.architecture") {
                std::string arch;
                if (type != 8 || !string(arch,128) || arch.empty()) return Arch::unknown;
                return arch == "deepseek41" ? Arch::deepseek41 : Arch::other;
            }
            uint64_t n=1;
            if (type == 9 && (!get(type) || !get(n))) return Arch::unknown;
            if (!values(type,n)) return Arch::unknown;
        }
        return Arch::unknown;
    }
};

inline Arch inspect(const fs::path & file) {
    std::error_code ec;
    if (file.empty() || !fs::is_regular_file(file, ec)) return Arch::unknown;
    std::ifstream in(file, std::ios::binary);
    return in ? Header{in}.architecture() : Arch::unknown;
}

using Names = std::initializer_list<std::wstring_view>;
inline bool key_is(std::wstring_view arg, Names names) {
    auto key = arg.substr(0, arg.find(L'='));
    return std::find(names.begin(), names.end(), key) != names.end();
}
inline bool has(const Argv & args, Names names) {
    return std::any_of(args.begin(),args.end(),[&](const auto & a){return key_is(a,names);});
}
inline std::optional<std::wstring> value(const Argv & args, Names names) {
    for (size_t i=args.size(); i>0; --i) {
        const auto & arg = args[i-1];
        if (!key_is(arg,names)) continue;
        auto at = arg.find(L'=');
        if (at != arg.npos) return arg.substr(at+1);
        return i<args.size() ? args[i] : L"";
    }
    return {};
}
inline unsigned number(const std::wstring & s, unsigned fallback) {
    if (s.empty()) return fallback;
    unsigned n=0;
    for (auto c:s) {
        if (c<L'0' || c>L'9' || n>10000000) return fallback;
        n=n*10+unsigned(c-L'0');
    }
    return n;
}
// MiB, one Strix Halo GPU. Never add shared RAM to the reported free VRAM.
// Conservative starting reserve for dense tensors, activations and KV.
// Keep a quarter-GiB granularity and leave the rest for Windows/driver.
inline unsigned budget(unsigned free_mib, unsigned context, bool draft, bool vision,
                       unsigned margin=0, unsigned ubatch=512) {
    unsigned bands = (std::min(context ? context : 1048576u,1048576u)+32767u)/32768u;
    // A CPU MoE placement is already a tensor override. The upstream fitter
    // cannot shrink it. Reserve its requested first-device margin here.
    if (margin>=free_mib) return 0;
    const unsigned scratch=ubatch>1024 ? 4096u : ubatch>512 ? 2048u : 0u;
    const uint64_t reserve = std::max<uint64_t>(16384u,12288ull+scratch+margin) +
                             bands*1024u + (draft ? 10240u : 0u) + (vision ? 2048u : 0u);
    if (free_mib < reserve+4096u) return 0;
    return std::min(84u*1024u,unsigned((free_mib-reserve)/256u*256u));
}

struct Policy {
    Argv args;
    unsigned cache_mib=0;
    unsigned free_mib=0;
    unsigned fit_mib=0, batch=0, ubatch=0;
    bool auto_prefill=false;
    bool mapped=false, lazy=false, cpu_moe=false, auto_cache=false;
};

template<class Env, class Query>
Policy plan(Argv args, Env env, Query query, bool known_model=true) {
    Policy p;
    auto option = [&](Names names,const wchar_t * var, const wchar_t * fallback=L"") {
        auto v=value(args,names);
        return v ? *v : env(var).value_or(fallback);
    };
    auto append = [&](const wchar_t * k, const std::wstring & v) {
        args.emplace_back(k);
        args.push_back(v);
    };
    auto load=option({L"-lm",L"--load-mode"},L"LLAMA_ARG_LOAD_MODE",L"auto");
    auto lazy=option({L"-lzm",L"--lazy-mode"},L"LLAMA_ARG_LAZY_MODE",L"auto");
    auto cache=option({L"--moe-cache-mib"},L"LLAMA_ARG_MOE_CACHE_MIB",L"auto");
    auto ngl=option({L"-ngl",L"--gpu-layers",L"--n-gpu-layers"},L"LLAMA_ARG_N_GPU_LAYERS");
    const auto dev=option({L"--device",L"-dev"},L"LLAMA_ARG_DEVICE");
    const bool placement=has(args,{L"-ncmoe",L"--n-cpu-moe",L"-ot",L"--override-tensor",
                                    L"--tensor-split",L"-ts"}) || env(L"LLAMA_ARG_N_CPU_MOE")
                         || env(L"LLAMA_ARG_OVERRIDE_TENSOR") || env(L"LLAMA_ARG_TENSOR_SPLIT")
                         || dev.find(L',') != dev.npos || dev == L"none" || ngl==L"0"
                         || env(L"LLAMA_ARG_CPU_MOE").value_or(L"1")!=L"1";
    auto mode = [&](Names names,const wchar_t * key, const wchar_t * selected) {
        for (size_t i=args.size(); i>0; --i) {
            auto & arg = args[i-1];
            if (!key_is(arg,names)) continue;
            const size_t pos=arg.find(L'=');
            if (pos!=arg.npos) arg.replace(pos+1,arg.npos,selected);
            else if (i<args.size()) args[i]=selected;
            return;
        }
        append(key,selected);
    };
    if (load==L"auto") {mode({L"-lm",L"--load-mode"},L"--load-mode",L"mmap"); load=L"mmap";}
    p.mapped=load==L"mmap";
    if (lazy==L"auto" && p.mapped) {mode({L"-lzm",L"--lazy-mode"},L"--lazy-mode",L"on"); lazy=L"on";}
    p.lazy=lazy==L"on";
    if (!has(args,{L"--parallel",L"-np"}) && !env(L"LLAMA_ARG_N_PARALLEL")) append(L"--parallel",L"1");
    if (!placement && p.mapped && !has(args,{L"--cpu-moe",L"-cmoe"}) && !env(L"LLAMA_ARG_CPU_MOE")) {
        args.emplace_back(L"--cpu-moe");
    }
    p.cpu_moe=has(args,{L"--cpu-moe",L"-cmoe"}) || env(L"LLAMA_ARG_CPU_MOE").value_or(L"0")==L"1";
    // Respect explicit Studio options, including the caller's physical cap.
    const auto ub=value(args,{L"-ub",L"--ubatch-size"});
    const auto env_ub=env(L"LLAMA_ARG_UBATCH");
    p.batch=number(option({L"-b",L"--batch-size"},L"LLAMA_ARG_BATCH",L"2048"),0);
    p.ubatch=number(ub.value_or(env_ub.value_or(L"512")),0);
    if (cache==L"auto") {
        // Studio may pass the Unsloth extension "auto", upstream accepts an integer only.
        if (p.cpu_moe && p.mapped && p.lazy && !placement) {
            unsigned ctx=number(option({L"--ctx-size",L"-c"},L"LLAMA_ARG_CTX_SIZE"),0);
            bool draft=has(args,{L"--spec-draft-model",L"-md",L"--model-draft",L"--spec-draft-hf"})
                    || env(L"LLAMA_ARG_SPEC_DRAFT_MODEL") || env(L"LLAMA_ARG_SPEC_DRAFT_HF_REPO");
            bool vision=has(args,{L"--mmproj",L"-mm",L"--mmproj-url"}) || env(L"LLAMA_ARG_MMPROJ");
            p.free_mib=query();
            const auto target=option({L"-fitt",L"--fit-target"},L"LLAMA_ARG_FIT_TARGET",L"1024");
            const auto fit=option({L"-fit",L"--fit"},L"LLAMA_ARG_FIT",L"on");
            if (fit!=L"off" && fit!=L"0") {
                p.fit_mib=number(target.substr(0,target.find_first_of(L",/")),1024u);
            }
            // One large physical batch can reuse the same routed expert across
            // more prompt rows. Do not expand unknown windows or draft graphs.
            if (known_model && !ub && !env_ub && !draft && p.free_mib>=96u*1024 &&
                ctx>=2048 && ctx<=131072 && p.batch>=2048 &&
                budget(p.free_mib,ctx,false,vision,p.fit_mib,2048)>=56u*1024) {
                p.ubatch=2048;
                p.auto_prefill=true;
                append(L"--ubatch-size",L"2048");
            }
            p.cache_mib=budget(p.free_mib,ctx,draft,vision,p.fit_mib,p.ubatch);
            p.auto_cache=true;
        }
        bool replaced=false;
        for (size_t i=0; i<args.size(); ++i) {
            if (args[i]==L"--moe-cache-mib=auto") {
                args[i]=L"--moe-cache-mib="+std::to_wstring(p.cache_mib);
                replaced=true;
            } else if (args[i]==L"--moe-cache-mib" && i+1<args.size() && args[i+1]==L"auto") {
                args[++i]=std::to_wstring(p.cache_mib);
                replaced=true;
            }
        }
        if (!replaced && p.cache_mib) append(L"--moe-cache-mib",std::to_wstring(p.cache_mib));
    } else {
        p.cache_mib=number(cache,0);
    }
    // The pinned server expects separate tokens, even for long options.
    for (auto & a:args) {
        auto sep=a.find(L'=');
        if (sep!=a.npos && key_is(a,{L"--model",L"--moe-cache-mib",L"--load-mode",L"--lazy-mode",
                 L"-b",L"--batch-size",L"-ub",L"--ubatch-size",L"--fit-target",L"-fitt",
                 L"--parallel",L"--ctx-size",L"--model-draft",L"--spec-draft-model",L"--spec-type",
                 L"--n-cpu-moe",L"--device",L"--gpu-layers",L"--n-gpu-layers"})) {
            p.args.push_back(a.substr(0,sep));
            p.args.push_back(a.substr(sep+1));
        } else p.args.push_back(std::move(a));
    }
    return p;
}

// Inverse of the Windows CRT argv quoting rules for the DS child only.
inline std::wstring quote(const std::wstring & arg) {
    std::wstring out=L"\"";
    size_t slashes=0;
    for (wchar_t c : arg) {
        if (c==L'\\') {++slashes;continue;}
        out.append(c==L'"' ? 2*slashes+1 : slashes,L'\\');
        slashes=0;
        out+=c;
    }
    out.append(2*slashes,L'\\');
    return out+L'"';
}
} // namespace ds27
