"""Build the dedicated ds41 selector only. Keep hip/ from Test30 unchanged."""
from pathlib import Path
base=Path(__file__).parent
old=base.parent/"test27_deepseek"
def emit(f,s): (base/f).write_bytes(s.encode())
def source(f): return (old/f).read_text(encoding="utf-8")
def change(s,a,b):
    if s.count(a)!=1: raise ValueError(a)
    return s.replace(a,b)
route=change(source("route.hpp"),'append(L"--ubatch-size",L"2048");',(base/"wide.inc").read_text().strip())
route=change(route,"scratch=ubatch>1024 ? 4096u","scratch=ubatch>=8192 ? 20480u : ubatch>=4096 ? 10240u : ubatch>1024 ? 4096u")
route=change(route,"p.cache_mib=budget(p.free_mib,ctx,draft,vision,p.fit_mib,p.ubatch);",
             'p.cache_mib=budget(p.free_mib,ctx,draft,vision,p.fit_mib,env(L"Q4R_DS31").value_or(L"1")==L"1" ? p.ubatch : std::min(p.ubatch,2048u));')
emit("route.hpp",route)
emit("launcher.cpp",change(source("launcher.cpp"),"Q4R_PREFILL27 schema=1","Q4R_PREFILL27 schema=1 build=31"))
emit("CMakeLists.txt",source("CMakeLists.txt"))
test=source("test_route.cpp")
test=change(test,"    auto wide=plan(opts,noenv,big);",r"""    auto wide=plan(opts,noenv,big);
    auto flat=plan({L"-c",L"65536"},noenv,big);
    assert(flat.auto_prefill && flat.batch==16384 && flat.ubatch==8192 && flat.cache_mib==73*1024);
    assert(value(flat.args,{L"--batch-size"})==L"16384" && value(flat.args,{L"-ub",L"--ubatch-size"})==L"8192");
    auto medium=plan({L"-c",L"65536"},noenv,[](){return 101u*1024;});
    assert(medium.batch==16384 && medium.ubatch==4096);
    auto stop=[](const wchar_t * k)->std::optional<std::wstring>{
        if(std::wstring_view(k)==L"Q4R_DS31")return L"0";
        return {};
    };
    assert(plan({L"-c",L"65536"},stop,big).ubatch==2048);
    assert(plan({L"-c",L"65536",L"-b",L"2048"},noenv,big).ubatch==2048);
    assert(plan({L"-c",L"65536",L"--batch-size=4096"},noenv,big).ubatch==4096);
    assert(plan({L"-c",L"65536",L"-ub",L"512"},noenv,big).ubatch==512);
    assert(plan({L"-c",L"65536",L"-md",L"sidecar"},noenv,big).ubatch==512);
    assert(plan({L"-c",L"65536",L"--parallel=2"},noenv,big).ubatch==2048);
    assert(plan({L"-c",L"4096"},noenv,big).ubatch==4096);""")
emit("test_route.cpp",test)
