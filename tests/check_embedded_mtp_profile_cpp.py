"""Compile the exact native embedded-MTP eligibility predicate, not a copied implementation."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def patch(name):
    return "\n".join(e["after"] for e in json.loads((root/"instrumentation"/name).read_bytes())["edits"])
perf=patch("perf_auto_profile.json")
policy=perf.split("// Q4R_PERF_POLICY_BEGIN",1)[1].split("static constexpr const char * q4r_perf_flags",1)[0]
local=re.search(r"static bool q4r_perf_local\(.*?\n}",perf,re.S).group(0)
embedded=re.search(r"// Q4R_EMBEDDED_MTP_BEGIN\n(.*?)// Q4R_EMBEDDED_MTP_END",patch("embedded_mtp_profile.json"),re.S).group(1)
normalize=re.search(r"static bool q4r_normalize_local_spec\(.*?\n}",patch("spec_cli_normalize.json"),re.S).group(0)
harness=r'''
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
'''+policy+r'''
enum common_speculative_type { COMMON_SPECULATIVE_TYPE_NONE, COMMON_SPECULATIVE_TYPE_DRAFT_MTP,
    COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH, NGRAM };
struct common_params_model {
    std::string path,url,hf_repo,hf_file,docker_repo;
};
struct common_params {
    common_params_model model{"target.gguf","","","",""};
    struct {
        std::vector<common_speculative_type> types;
        struct { common_params_model mparams; bool probabilistic=false; } draft;
        bool synth=false;
        bool has_synth() const { return synth; }
    } speculative;
    int n_gpu_layers=999,n_parallel=1;
    std::string mmproj;
    bool embedding=false;
    std::vector<int> kv_overrides,lora_adapters,control_vectors;
};
static q4r_perf_header header{true,7,41,1,2048,16,2,256,8};
static bool reader_failure=false;
static int reads=0;
static q4r_perf_header q4r_perf_header_read(const std::string & path) {
    assert(path=="target.gguf"); ++reads;
    if(reader_failure) throw std::runtime_error("fixture");
    return header;
}
'''+local+"\n"+embedded+"\n"+normalize+r'''
int main(){
    using T=common_speculative_type;
    const auto mtp=T::COMMON_SPECULATIVE_TYPE_DRAFT_MTP, none=T::COMMON_SPECULATIVE_TYPE_NONE;
    common_params p;
    p.speculative.types={none,mtp};
    assert(q4r_embedded_mtp_requested(p)&&q4r_embedded_mtp_header_ok(p));
    assert(q4r_normalize_local_spec(p.speculative.types));
    assert(q4r_embedded_mtp_requested(p)&&q4r_embedded_mtp_header_ok(p));
    assert(!q4r_normalize_local_spec(p.speculative.types));
    const auto good=p;
    int rejects=0;
    for(int i=0;i<20;++i){
        p=good;
        switch(i){
            case 0:p.speculative.types={none};break;
            case 1:p.speculative.types={mtp,mtp};break;
            case 2:p.speculative.types={none,mtp,NGRAM};break;
            case 3:p.speculative.types={T::COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH};break;
            case 4:p.speculative.draft.mparams.path="head";break;
            case 5:p.speculative.draft.mparams.url="url";break;
            case 6:p.speculative.draft.mparams.hf_repo="repo";break;
            case 7:p.speculative.draft.mparams.hf_file="file";break;
            case 8:p.speculative.draft.mparams.docker_repo="repo";break;
            case 9:p.model.path="";break;
            case 10:p.model.url="url";break;
            case 11:p.n_gpu_layers=0;break;
            case 12:p.n_parallel=2;break;
            case 13:p.mmproj="image";break;
            case 14:p.embedding=true;break;
            case 15:p.kv_overrides={1};break;
            case 16:p.lora_adapters={1};break;
            case 17:p.control_vectors={1};break;
            case 18:p.speculative.synth=true;break;
            case 19:p.speculative.draft.probabilistic=true;break;
        }
        const int before=reads;
        assert(!q4r_embedded_mtp_requested(p)&&!q4r_embedded_mtp_header_ok(p));
        assert(reads==before); ++rejects;
    }
    p=good;
    const auto orig=header;
    header.layers=40;header.nextn=0;assert(!q4r_embedded_mtp_header_ok(p));
    header=orig;header.file_type=15;assert(!q4r_embedded_mtp_header_ok(p));
    header=orig;header.layers=42;header.nextn=2;assert(!q4r_embedded_mtp_header_ok(p));
    header=orig;header.layers=49;header.nextn=9;assert(!q4r_embedded_mtp_header_ok(p));
    header=orig;header.experts=512;assert(!q4r_embedded_mtp_header_ok(p));
    header=orig;reader_failure=true;assert(!q4r_embedded_mtp_header_ok(p));
    reader_failure=false;assert(q4r_embedded_mtp_header_ok(p));
    printf("Q4R embedded MTP native predicate: %d negative configuration cases, 6 header failures PASS\\n",rejects);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
