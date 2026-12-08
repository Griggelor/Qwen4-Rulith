"""Exact server request admission and canonical controller source gate (no GPU)."""
import json,re,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
spec=json.loads((root/"instrumentation/single_adapt.json").read_bytes())
src="\n".join(e["after"] for e in spec["edits"])
header=(root/"research/dmtp/controller.hpp").read_text()
body=header[header.index("namespace q4r_dmtp {"):].strip()
assert src.count(body)==1, "server controller differs from tested canonical policy"
def exact(pattern):
    hits=re.findall(pattern,src,re.S)
    assert len(hits)==1,len(hits)
    return hits[0]
request=exact(r"static bool q4r_dual_request_ok\(.*?\n\}")
allowed=exact(r"static bool q4r_dual_task_allowed\(.*?\n\}")
reuse=exact(r"static size_t q4r_dual_reuse_position\(.*?\n\}")
harness=r'''
#include <cassert>
#include <vector>
#include <cstdio>
#include <algorithm>
#include <cstdint>
using llama_pos=int32_t;
using llama_tokens=std::vector<int>;
enum {
    SERVER_TASK_TYPE_COMPLETION,SERVER_TASK_TYPE_INFILL,SERVER_TASK_TYPE_CANCEL,
    SERVER_TASK_TYPE_NEXT_RESPONSE,SERVER_TASK_TYPE_METRICS,SERVER_TASK_TYPE_SLOT_GET,
    SERVER_TASK_TYPE_GET_LORA,SERVER_TASK_TYPE_SLOT_RESTORE,SERVER_TASK_TYPE_EMBEDDING
};
struct Tokens {bool has_mtmd=false,empty_=false;bool empty()const{return empty_;}};
struct server_task {
    int type=SERVER_TASK_TYPE_COMPLETION,id_slot=-1;
    bool parent=false,child=false;
    Tokens tokens;
    struct {int n_cmpl=1;std::vector<int> lora;
        struct {float temp=0;bool backend_sampling=false;int n_probs=0;} sampling;
    } params;
    bool is_parent()const{return parent;}
    bool is_child()const{return child;}
};
'''+request+"\n"+allowed+"\n"+reuse+r'''
int main(){
    server_task t;assert(q4r_dual_request_ok(t));
    t.type=SERVER_TASK_TYPE_INFILL;assert(q4r_dual_request_ok(t));
    for(int f=0;f<11;++f){
        server_task s;
        if(f==0)s.type=SERVER_TASK_TYPE_EMBEDDING;
        if(f==1)s.parent=true;
        if(f==2)s.child=true;
        if(f==3)s.params.n_cmpl=2;
        if(f==4)s.id_slot=1;
        if(f==5)s.tokens.has_mtmd=true;
        if(f==6)s.tokens.empty_=true;
        if(f==7)s.params.lora.push_back(1);
        if(f==8)s.params.sampling.temp=.7f;
        if(f==9)s.params.sampling.backend_sampling=true;
        if(f==10)s.params.sampling.n_probs=1;
        assert(!q4r_dual_request_ok(s));
    }
    for(int i=0;i<=SERVER_TASK_TYPE_EMBEDDING;++i)assert(q4r_dual_task_allowed(i)==(i<=SERVER_TASK_TYPE_GET_LORA));
    const llama_tokens old(200000,1);
    auto next=old;next.push_back(2);
    assert(q4r_dual_reuse_position(old,next,199999,true)==200000);
    assert(q4r_dual_reuse_position(old,next,199999,false)==0);
    assert(q4r_dual_reuse_position(old,old,199999,true)==199999);
    assert(q4r_dual_reuse_position(old,old,-1,true)==0);
    next[199999]=3;assert(q4r_dual_reuse_position(old,next,199999,true)==199999);
    next[199998]=3;assert(q4r_dual_reuse_position(old,next,199999,true)==0);
    next=old;next.resize(199999);assert(q4r_dual_reuse_position(old,next,199999,true)==0);
    next.resize(190000);assert(q4r_dual_reuse_position(old,next,189999,true)==189999);
    assert(q4r_dual_reuse_position({},next,1,true)==0);
    puts("Native dual server: request admission, exact 200K prefix selection, canonical controller identity PASS (doubles)");
}
'''
with tempfile.TemporaryDirectory() as t:
    s,exe=Path(t)/"test.cpp",Path(t)/"test"
    s.write_text(harness)
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror",str(s),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
