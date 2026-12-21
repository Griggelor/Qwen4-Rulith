import pathlib, subprocess, tempfile
import sys
root=pathlib.Path(sys.argv[1]).resolve()
s=(root/'tools/server/server.cpp').read_text()
arg=(root/'common/arg.cpp').read_text()
assert 'params.speculative.q4r_spec55_paths.push_back(val)' in arg
start=s.index('static bool q4r_spec55_flash_digest(')
end=s.index('static bool q4r_perf_configure(',start)
code=s[start:end]
# Substitute the expensive digest primitive; these tests exercise selection and
# routing, not SHA-256. Production comparisons remain pinned to known hashes.
a=code.index('static bool q4r_spec55_flash_digest(')
b=code.index('static bool q4r_spec55_mtp(',a)
code=code[:a]+'''static bool q4r_spec55_flash_digest(const std::filesystem::path & p) { return p.filename()=="approved-dflash.gguf"; }\n'''+code[b:]
pre=r'''
#include <algorithm>
#include <cctype>
#include <cstdlib>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
#define SRV_ERR(...) ((void)0)
#define SRV_WRN(...) ((void)0)
#define SRV_INF(...) ((void)0)
int _putenv_s(const char *k,const char *v) { return *v ? setenv(k,v,1) : unsetenv(k); }
int SetEnvironmentVariableA(const char *,const char *) { return 1; }
enum common_speculative_type { COMMON_SPECULATIVE_TYPE_NONE, COMMON_SPECULATIVE_TYPE_DRAFT_MTP, COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH, COMMON_SPECULATIVE_TYPE_NGRAM_MOD, OTHER };
struct Model { std::string path,url,hf_repo,hf_file,docker_repo; bool empty()const{return path.empty()&&hf_repo.empty()&&docker_repo.empty();} };
struct common_params { Model model,mmproj; int n_gpu_layers=1,n_parallel=1,n_batch=512,n_ubatch=512,sleep_idle_seconds=0; bool embedding=false; std::vector<int> kv_overrides,lora_adapters,control_vectors; struct { float temp=0; } sampling; struct { std::vector<std::string> q4r_spec55_paths; std::string q4r_dual56_path; std::vector<common_speculative_type> types={COMMON_SPECULATIVE_TYPE_NONE}; struct { struct Model mparams; int n_max=3,n_min=0; bool probabilistic=false; } draft; bool has_synth()const{return false;} } speculative; };
enum class q4r_perf_family {none,flash_next};
struct H { bool mtp, flash; int nextn; };
H q4r_perf_header_read(const std::string & p) { auto n=std::filesystem::path(p).filename().string(); return {n.find("mtp")!=std::string::npos, n.find("target")!=std::string::npos || n.find("mtp")!=std::string::npos,n.find("mtp")!=std::string::npos ? 1:0}; }
q4r_perf_family q4r_perf_classify(H h) {return h.flash ? q4r_perf_family::flash_next : q4r_perf_family::none;}
bool q4r_perf_local(const Model & m) {return !m.path.empty()&&m.url.empty()&&m.hf_repo.empty()&&m.docker_repo.empty();}
int q4r_perf_env_state(const char *v){return !v?-1:std::string(v)=="1"?1:std::string(v)=="0"?0:-2;}
'''
post=r'''
void check(bool v,const char * name){ if(!v){std::cerr<<"FAIL "<<name<<"\n"; std::exit(1);} }
int main(int argc,char **argv){
 namespace fs=std::filesystem; fs::path d=argv[1]; fs::create_directories(d); auto touch=[&](std::string n){std::ofstream(d/n)<<"x";return (d/n).string();};
 auto target=touch("target.gguf"), m=touch("mtp.gguf"), f=touch("approved-dflash.gguf");
 auto fresh=[&](){common_params p; p.model.path=target; unsetenv("Q4R_DMTP_EXPERIMENT"); unsetenv("Q4R_DMTP_DFLASH_MODEL"); return p;};
 {auto p=fresh();check(q4r_spec55_startup(p),"auto pass");check(p.speculative.types==std::vector<common_speculative_type>{COMMON_SPECULATIVE_TYPE_DRAFT_MTP} && p.speculative.draft.mparams.path==m&&p.speculative.q4r_dual56_path==f,"auto pair");}
 {auto p=fresh();p.speculative.types={COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_NONE};check(q4r_spec55_startup(p)&&p.speculative.draft.mparams.path.empty(),"explicit none");}
 {auto p=fresh();p.speculative.types={COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_NGRAM_MOD};check(q4r_spec55_startup(p)&&p.speculative.types==std::vector<common_speculative_type>{COMMON_SPECULATIVE_TYPE_DRAFT_MTP},"studio ngram");}
 {auto p=fresh();p.speculative.types={COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH};p.speculative.draft.mparams.path=f;p.speculative.q4r_spec55_paths={m,f};check(q4r_spec55_startup(p)&&p.speculative.draft.mparams.path==m&&p.speculative.draft.mparams.hf_file.empty()&&p.speculative.q4r_dual56_path==f&&!std::getenv("Q4R_DMTP_EXPERIMENT"),"greedy pair");}
 {auto p=fresh();p.sampling.temp=.6f;p.speculative.types={COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH};p.speculative.draft.mparams.path=f;p.speculative.q4r_spec55_paths={f,m};check(q4r_spec55_startup(p)&&p.speculative.draft.mparams.path==m&&p.speculative.q4r_dual56_path==f&&!std::getenv("Q4R_DMTP_EXPERIMENT"),"sampling pair");}
 {auto p=fresh();p.speculative.types={COMMON_SPECULATIVE_TYPE_NONE,COMMON_SPECULATIVE_TYPE_DRAFT_MTP};p.speculative.draft.mparams.path=m;p.speculative.q4r_spec55_paths={m,f};check(!q4r_spec55_startup(p),"conflicting aliases");}
 {auto p=fresh();p.sampling.temp=.6f;p.mmproj.path="vision";check(q4r_spec55_startup(p)&&p.speculative.q4r_dual56_path==f,"projector and sampling");}
 {auto p=fresh();p.speculative.types={COMMON_SPECULATIVE_TYPE_DRAFT_MTP}; p.speculative.draft.mparams.path=m;check(q4r_spec55_startup(p)&&p.speculative.q4r_dual56_path.empty(),"explicit MTP");}
 {auto p=fresh();setenv("Q4R_DUAL56","0",1);check(q4r_spec55_startup(p)&&p.speculative.q4r_dual56_path.empty(),"opt out");unsetenv("Q4R_DUAL56");}
 {auto p=fresh();fs::remove(m);check(q4r_spec55_startup(p)&&p.speculative.types==std::vector<common_speculative_type>{COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH},"single dflash");}
 {auto p=fresh();auto a=touch("mtp2.gguf"),b=touch("mtp3.gguf");check(q4r_spec55_startup(p)&&p.speculative.draft.mparams.path.empty(),"ambiguous mtp");}
 {auto p=fresh();p.model.path=touch("other.gguf");check(q4r_spec55_startup(p)&&p.speculative.draft.mparams.path.empty(),"other family");}
 std::cout<<"discover selection tests PASS\n";
}'''
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t); (p/'test.cpp').write_text(pre+code+post)
 subprocess.run(['g++','-std=c++17','-I',str(root/'common'),str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test'),str(p/'models with spaces')],check=True)
# Verify the production streaming implementation with a test-only known digest.
# Neither production approved hash is replaced in the shipped source.
digest=s[start:s.index('static bool q4r_spec55_mtp(',start)]
digest=digest.replace('541f4d6ee230747a34d4a2c6890e6e08cc8b19c461226dc1829701a544e46e8a', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
digest_pre='''#include <filesystem>\n#include <fstream>\n#include <string>\n#include <vector>\nextern "C" {\n#include "vendor/hash/sha256/sha256.h"\n}\n'''
digest_post='''int main(int argc,char **argv){std::ofstream(argv[1],std::ios::binary)<<"abc";if(!q4r_spec55_flash_digest(argv[1]))return 1;std::ofstream(argv[1],std::ios::binary)<<"bad";if(q4r_spec55_flash_digest(argv[1]))return 2;return 0;}'''
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t); (p/'hash.cpp').write_text(digest_pre+digest+digest_post)
 subprocess.run(['gcc','-I',str(root/'vendor/hash'),'-c',str(root/'vendor/hash/sha256/sha256.c'),'-o',str(p/'sha256.o')],check=True)
 subprocess.run(['g++','-std=c++17','-I',str(root),str(p/'hash.cpp'),str(p/'sha256.o'),'-o',str(p/'hash')],check=True)
 subprocess.run([str(p/'hash'),str(p/'head.gguf')],check=True)
print('discover digest tests PASS')
