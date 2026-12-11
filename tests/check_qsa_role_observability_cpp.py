"""Compile the actual bounded graph/outer matcher observation helpers on the host.

Not a graph execution or GPU test. The actual engine build and device replay
remain independent gates.
"""
import json,re,subprocess,tempfile,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def extract(name,tag):
    source="\n".join(e["after"] for e in json.loads((root/"instrumentation"/name).read_bytes())["edits"])
    return source.split("// "+tag+"_BEGIN",1)[1].split("// "+tag+"_END",1)[0]
harness=r'''
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
struct ggml_tensor {
    char name[64]{};
    int64_t ne[4]{};
    ggml_tensor * src[2]{};
};
#define LLAMA_LOG_INFO(...) fprintf(stderr,__VA_ARGS__)
'''+extract("qsa_role_observability.json","Q4R_QSA_SELECTION_OBSERVE")+extract("qsa_match_observability.json","Q4R_QSA_MATCH_OBSERVE")+r'''
int main(){
    for (int i=0;i<5;++i){
        q4r_qsa_select_observe(false,0,3,200000,1,4,2051,0);
        q4r_qsa_select_observe(true,0,40,200000,1,4,2051,128);
        q4r_qsa_select_observe(true,2,40,200000,1,4,2051,128);
        q4r_qsa_select_observe(false,0,3,300000,1,4,2051,0);
        q4r_qsa_select_observe(false,1,3,1000,2,4,2051,0);
        q4r_qsa_select_observe(true,5,40,0,2,0,0,0);
        q4r_qsa_select_observe(false,3,3,0,0,0,0,0);
        q4r_qsa_select_observe(false,6,3,100,1,4,2051,0);
        q4r_qsa_select_observe(false,0,3,-1,1,4,2051,0);
    }
    ggml_tensor n{},q{};
    n.ne[0]=50000; n.ne[1]=50000; q.ne[1]=8; n.src[1]=&q;
    strcpy(n.name,"q4r_qsa_gather_target");
    strcpy(q.name,"q4r_qsa_query_target");
    for(int i=0;i<5;++i){
        q4r_qsa_match_observe(&n,true,0,8);
        q4r_qsa_match_observe(&n,true,4,0);
        q4r_qsa_match_observe(&n,false,3,8);
        q4r_qsa_match_observe(&n,false,4,8);
    }
    strcpy(n.name,"q4r_qsa_gather_mtp");
    strcpy(q.name,"q4r_qsa_query_mtp");
    q4r_qsa_match_observe(&n,true,0,8);
    q4r_qsa_match_observe(&n,false,3,8);
    strcpy(n.name,"private-not-a-tag");
    strcpy(q.name,"private-not-a-tag");
    q4r_qsa_match_observe(&n,true,0,8);
    q4r_qsa_match_observe(&n,false,3,8);
}
'''
with tempfile.TemporaryDirectory() as d:
    p,exe=Path(d)/"test.cpp",Path(d)/"test"
    p.write_text(harness,encoding="utf-8")
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    logs=subprocess.run([str(exe)],capture_output=True,text=True,check=True).stderr
    sys.path.insert(0,str(root/"benchmarks"))
    from support_report import summarize
    r=summarize(logs.splitlines())
    counts=r["marker_counts"]
    want={"qsa.select.target.selected.band2.single","qsa.select.mtp.selected.band2.single",
          "qsa.select.mtp.dense.band2.single","qsa.select.target.selected.band3.single",
          "qsa.select.target.dense_shortcut.band0.multi","qsa.select.mtp.store_only_no_index.band0.multi",
          "qsa.match.target.gather.decode.band3.qrows32","qsa.match.target.gather.declined.band3.unknown",
          "qsa.match.target.matmul.idx_score.band3.qrows32","qsa.match.target.matmul.declined.band3.qrows32",
          "qsa.match.mtp.gather.decode.band3.qrows32","qsa.match.mtp.matmul.idx_score.band3.qrows32"}
    assert counts==dict.fromkeys(want,1),counts
    assert "private-not-a-tag" not in logs
    print("QSA selection/matcher actual host helpers: 12 independent bounded route samples PASS")
