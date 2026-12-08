"""Compile the exact pure/local/single-slot guard with test doubles."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/"instrumentation/mtp_history.json").read_bytes())
src="\n".join(e["after"] for e in spec["edits"])
fn=re.search(r"static bool q4r_pair_config_valid\([^}]+\}",src).group(0)
harness="""#include <cassert>
#include <string>
#include <vector>
#include <cstdio>
enum common_speculative_type {COMMON_SPECULATIVE_TYPE_DRAFT_MTP,COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH};
struct Model {std::string path="file.gguf",url,hf_repo,hf_file,docker_repo;bool empty()const{return path.empty();}};
struct Draft {int n_max=4,n_min=0;bool probabilistic=false;Model mparams;};
struct Spec {Draft draft;std::vector<common_speculative_type> types={COMMON_SPECULATIVE_TYPE_DRAFT_MTP};
    bool synth=false;bool has_synth()const{return synth;}};
struct Sampling {float temp=0;};
struct common_params {int n_parallel=1;bool embedding=false;Model mmproj{""};Spec speculative;Sampling sampling;Model model;};
"""+fn+"""
int main(){
    const auto m=COMMON_SPECULATIVE_TYPE_DRAFT_MTP,d=COMMON_SPECULATIVE_TYPE_DRAFT_DFLASH;
    common_params p;
    assert(q4r_pair_config_valid(p,m));assert(!q4r_pair_config_valid(p,d));
    p.speculative.types={d};assert(q4r_pair_config_valid(p,d));
    p.speculative.types={m,d};assert(!q4r_pair_config_valid(p,m));
    p.speculative.types={m};
    for(int width=1;width<=7;++width){p.speculative.draft.n_max=width;assert(q4r_pair_config_valid(p,m));}
    p.speculative.draft.n_max=8;assert(!q4r_pair_config_valid(p,m));p.speculative.draft.n_max=4;
    p.speculative.draft.n_min=5;assert(!q4r_pair_config_valid(p,m));p.speculative.draft.n_min=0;
    p.n_parallel=2;assert(!q4r_pair_config_valid(p,m));p.n_parallel=1;
    p.embedding=true;assert(!q4r_pair_config_valid(p,m));p.embedding=false;
    p.mmproj.path="vision";assert(!q4r_pair_config_valid(p,m));p.mmproj.path="";
    p.sampling.temp=.7f;assert(!q4r_pair_config_valid(p,m));p.sampling.temp=0;
    p.speculative.draft.probabilistic=true;assert(!q4r_pair_config_valid(p,m));p.speculative.draft.probabilistic=false;
    p.speculative.synth=true;assert(!q4r_pair_config_valid(p,m));p.speculative.synth=false;
    p.speculative.draft.mparams.hf_repo="remote";assert(!q4r_pair_config_valid(p,m));p.speculative.draft.mparams.hf_repo="";
    p.speculative.draft.mparams.path="";assert(!q4r_pair_config_valid(p,m));
    puts("Dual-owner native configuration guard passed (test double, no model load)");
}
"""
harness=harness.replace('Model mmproj{""};','Model mmproj{"","","","",""};')
with tempfile.TemporaryDirectory() as t:
    s,exe=Path(t)/"test.cpp",Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
