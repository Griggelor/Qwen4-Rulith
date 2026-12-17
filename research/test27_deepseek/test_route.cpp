#include "route.hpp"
#include <cassert>
#include <sstream>
#include <iostream>
using namespace ds27;

template<class T> void add(std::string & s,T n) {
    s.append(reinterpret_cast<const char*>(&n),sizeof(n));
}
static void str(std::string & s,const std::string & v) {
    add(s,uint64_t(v.size()));s+=v;
}
static std::string header(std::string arch,uint32_t version=3) {
    std::string s="GGUF";add(s,version);add(s,uint64_t(1));add(s,uint64_t(4));
    str(s,"general.name");add(s,8u);str(s,"deepseek41");
    str(s,"ids");add(s,9u);add(s,4u);add(s,uint64_t(2));add(s,0u);add(s,2u);
    str(s,"words");add(s,9u);add(s,8u);add(s,uint64_t(2));str(s,"");str(s,"a");
    str(s,"general.architecture");add(s,8u);str(s,arch);
    return s;
}
static bool ds(const std::string& s) {
    std::istringstream input(s);
    return Header{input}.architecture()==Arch::deepseek41;
}
int main() {
    auto h=header("deepseek41");
    assert(ds(h) && ds(header("deepseek41",2)));
    auto meta=h;meta.replace(8,8,8,'\0');
    assert(ds(meta));
    std::istringstream other(header("qwen4exp"));
    assert(Header{other}.architecture()==Arch::other);
    for (size_t i=0;i<h.size();++i) assert(!ds(h.substr(0,i)));
    assert(!ds(header("deepseek4")) && !ds(header("deepseek41",4)));
    for(auto arch:{"qwen4exp","qwen3","dflash","deepseek41x",""})assert(!ds(header(arch)));
    for (auto off:{16,24}) {auto bad=h;bad.replace(off,8,8,'\xff');assert(!ds(bad));}
    auto noenv=[](const wchar_t *){return std::optional<std::wstring>{};};
    auto noquery=[]()->unsigned{throw std::runtime_error("unexpected probe");};
    auto query=[](){return 96u*1024u;};
    auto p=plan({L"-c",L"32768",L"-m",L"a b",L"--model-draft",L"x",L"--spec-type",L"draft-dspark"},noenv,query);
    assert(p.auto_cache && p.cache_mib==69*1024 && p.cpu_moe && p.lazy && p.mapped);
    assert(value(p.args,{L"--spec-type"})==L"draft-dspark" && value(p.args,{L"-m"})==L"a b");
    assert(value(p.args,{L"--parallel"})==L"1");
    assert(budget(0,0,false,false)==0 && budget(250000,0,false,false)==84*1024);
    assert(budget(96*1024,32768,false,false)==79*1024 && budget(96*1024,65536,true,true)==66*1024);
    auto fixed=plan({L"--parallel=4",L"--moe-cache-mib",L"12345",L"--spec-type",L"none"},noenv,noquery);
    assert(!fixed.auto_cache && fixed.cache_mib==12345 && value(fixed.args,{L"--parallel"})==L"4");
    assert(!plan({L"--moe-cache-mib=0"},noenv,noquery).cache_mib);
    for(auto flags:{Argv{L"-ngl",L"0"},Argv{L"--device=none"},Argv{L"--device=ROCm0,ROCm1"},
                    Argv{L"--n-cpu-moe",L"6"},Argv{L"-ot",L"foo=CPU"},Argv{L"--load-mode",L"none"}}) {
        auto q=plan(flags,noenv,noquery);assert(!q.cpu_moe && !q.auto_cache);
    }
    auto translated=plan({L"--moe-cache-mib=auto",L"--lazy-mode=auto",L"-lm",L"auto",L"--ctx-size=8192"},noenv,query);
    assert(value(translated.args,{L"--moe-cache-mib"})==L"80896");
    assert(value(translated.args,{L"-lm"})==L"mmap" && value(translated.args,{L"--lazy-mode"})==L"on");
    assert(!plan({L"--lazy-mode=off"},noenv,noquery).lazy);
    auto env=[](const wchar_t* k)->std::optional<std::wstring>{
        if(std::wstring_view(k)==L"LLAMA_ARG_MOE_CACHE_MIB")return L"2048";
        if(std::wstring_view(k)==L"LLAMA_ARG_N_PARALLEL")return L"2";
        return {};
    };
    auto e=plan({},env,noquery);
    assert(e.cache_mib==2048 && !has(e.args,{L"--parallel",L"--moe-cache-mib"}));
    assert(quote(L"")==L"\"\"" && quote(L"abc\\")==L"\"abc\\\\\"" && quote(L"a\"b")==L"\"a\\\"b\"");
    std::cout<<"DS27 policy PASS (including "<<h.size()<<" truncations)\n";
}
