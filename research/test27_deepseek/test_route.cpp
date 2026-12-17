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
    // Single-device planning only. Neither bandwidth nor timing is simulated.
    auto big=[](){return 108u*1024u;};
    Argv opts={L"--ctx-size=100000",L"--fit-target",L"1024",L"-fitt",L"16896",
               L"--mmproj",L"image.gguf",L"--parallel=4"};
    auto wide=plan(opts,noenv,big);
    assert(wide.auto_prefill && wide.batch==2048 && wide.ubatch==2048);
    assert(wide.fit_mib==16896 && wide.cache_mib==71168 && wide.auto_cache);
    assert(value(wide.args,{L"--ubatch-size"})==L"2048" && value(wide.args,{L"--parallel"})==L"4");
    assert(value(wide.args,{L"--ctx-size"})==L"100000");
    auto with=[&](Argv more){
        Argv a=opts;
        a.insert(a.end(),more.begin(),more.end());
        return plan(a,noenv,big);
    };
    for(auto args:{Argv{L"-ub",L"512"},Argv{L"--ubatch-size=512"},Argv{L"-b",L"1024"},
                   Argv{L"--ctx-size",L"131073"},Argv{L"--ctx-size=0"},Argv{L"-md",L"draft"},
                   Argv{L"--moe-cache-mib=1024"},Argv{L"--lazy-mode=off"},Argv{L"--fit-target=50000"}}) {
        assert(!with(args).auto_prefill);
    }
    assert(!plan(opts,noenv,big,false).auto_prefill);
    assert(!plan(opts,noenv,[](){return 0u;}).auto_prefill);
    assert(!plan(opts,noenv,[](){return 95u*1024;}).auto_prefill);
    assert(!plan({},noenv,big).auto_prefill);
    assert(with({L"--fit-target=17000,2000"}).fit_mib==17000);
    assert(with({L"--fit",L"off"}).fit_mib==0);
    assert(with({L"-ub=512"}).cache_mib==75264);
    assert(with({L"--moe-cache-mib=12345"}).cache_mib==12345);
    assert(with({L"--fit-target=300000"}).cache_mib==0);
    auto env_cap=[](const wchar_t * k)->std::optional<std::wstring>{
        if (std::wstring_view(k)==L"LLAMA_ARG_UBATCH")return L"256";
        if (std::wstring_view(k)==L"LLAMA_ARG_BATCH")return L"4096";
        return {};
    };
    auto capped=plan(opts,env_cap,big);
    assert(!capped.auto_prefill && capped.ubatch==256 && capped.batch==4096);
    assert(!has(capped.args,{L"-ub",L"--ubatch-size"}));
    assert(plan({L"-ub",L"1024"},env_cap,big).ubatch==1024);
    auto fixed=plan({L"--parallel=4",L"--moe-cache-mib",L"12345",L"--spec-type",L"none"},noenv,noquery);
    assert(!fixed.auto_cache && fixed.cache_mib==12345 && value(fixed.args,{L"--parallel"})==L"4");
    assert(!plan({L"--moe-cache-mib=0"},noenv,noquery).cache_mib);
    for(auto flags:{Argv{L"-ngl",L"0"},Argv{L"--device=none"},Argv{L"--device=ROCm0,ROCm1"},
                    Argv{L"--n-cpu-moe",L"6"},Argv{L"-ot",L"foo=CPU"},Argv{L"--load-mode",L"none"}}) {
        auto q=plan(flags,noenv,noquery);assert(!q.cpu_moe && !q.auto_cache);
    }
    auto translated=plan({L"--moe-cache-mib=auto",L"--lazy-mode=auto",L"-lm",L"auto",L"--ctx-size=8192"},noenv,query);
    assert(translated.auto_prefill && value(translated.args,{L"--moe-cache-mib"})==L"79872");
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
