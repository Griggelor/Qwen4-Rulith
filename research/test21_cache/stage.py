"""Reproduce the exact Test20 parent, then apply independent opt-in Test21 edits."""
from pathlib import Path
import argparse, hashlib, json, subprocess, sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(name):return (HERE/name).read_text().rstrip("\n")
def sha(data):return hashlib.sha256(data).hexdigest()

def changes():
    shadow=json.loads((HERE.parent/"ranked_cache_shadow/patch.json").read_bytes())
    # Reuse the audited entry-point inventory, never enable the hypothetical map.
    hooks=[e["before"] for e in shadow["files"][0]["edits"] if "q4r_shadow_update();" in e["after"] and
           e["before"].startswith("void llama_memory_hybrid_idx::") or
           ("q4r_shadow_update();" in e["after"] and e["before"].startswith("bool llama_memory_hybrid_idx::"))]
    if len(hooks)<12:raise ValueError("invalidation inventory")
    mem=[(a,a+"    q4r_plan.invalidate();\n") for a in hooks]
    a="bool llama_memory_hybrid_idx::seq_rm(llama_seq_id seq_id, llama_pos p0, llama_pos p1) {\n"
    mem.append((a,a+"    if (q4r_plan.active || seq_id!=0 || p0<=0 || p1>=0) q4r_plan.invalidate();\n"))
    a='bool llama_memory_hybrid_idx_context::kpool_track() const {'
    b="    return res;\n}\n\n"+a
    mem.append((b,"""    if (mem && q4r_rank_cache::enabled()) {
        if (res && !full_cache && !ns_ubatch.empty()) mem->q4r_begin(get_ubatch());
        else mem->q4r_plan.invalidate();
    }
"""+b))
    a="llama_memory_hybrid_idx_context::~llama_memory_hybrid_idx_context() = default;"
    mem.append((a,"""llama_memory_hybrid_idx_context::~llama_memory_hybrid_idx_context() {
    if (mem && mem->q4r_plan.active) mem->q4r_plan.invalidate();
}

"""+read("memory.inc")))
    a='#include "llama-memory-hybrid-idx.h"'
    mem.append((a,a+"\n#include <atomic>\n#include <cstring>"))
    header=[]
    a='#include "ggml-cpp.h"'
    header.append((a,a+'\n#include "q4r_rank_cache.hpp"'))
    a="    bool          kb_pos_dup() const;\n\n    // strixllama: IndexShare for a QSA MTP draft context"
    header.append((a,"""    mutable q4r_rank_cache::Plan q4r_plan;
    void q4r_begin(const llama_ubatch & u);
    void q4r_stale_normal() const {kb_stale.set();}
    void q4r_complete() const;
"""+a))
    a="    bool          kb_pos_dup() const;\n\n    // strixllama: IndexShare pass-throughs"
    header.append((a,"    bool q4r_prepare(const llama_ubatch & u,int64_t n,bool only) const;\n"+a))
    a="    const auto status = graph_compute(res->get_gf(), ubatch.n_tokens > 1);"
    context=[(a,a+"""
    if (q4r_rank_cache::enabled()) {
        const auto * idx=dynamic_cast<const llama_memory_hybrid_idx_context *>(mctx);
        const auto * owner=idx ? idx->get_mem() : nullptr;
        if (owner && owner->q4r_plan.active) {
            if (status==GGML_STATUS_SUCCESS && owner->q4r_plan.submitted) {
                ggml_backend_sched_synchronize(sched.get());
                owner->q4r_complete();
            } else {
                owner->q4r_plan.invalidate();
            }
        }
    }""")]
    model=[]
    a="    ggml_tensor * fresh_rows = nullptr;"
    model.append((a,"""    bool rank_full=false;
    ggml_tensor * rank_rows=nullptr;
    ggml_tensor * rank_cells=nullptr;
    ggml_tensor * rank_pos=nullptr;
    ggml_tensor * rank_dst=nullptr;
    std::vector<ggml_tensor *> rank_keys, rank_proof;
"""+a))
    a="        if (fresh_rows) {\n            q4r_fresh::identity"
    model.append((a,read("inputs.inc")+"\n"+a))
    a="        res &= kb_dup == mctx->kb_pos_dup();"
    model.append((a,a+"""
        if (rank_rows) {
            if (!res || !qwen4exp_pos_scalar(params.ubatch) || !mctx->q4r_prepare(params.ubatch,n_blocks,active_only)) return false;
            res &= rank_full==mctx->get_mem()->q4r_plan.full;
            res &= rank_rows->ne[0]==n_blocks;
        } else if (fresh_rows && q4r_rank_cache::enabled() && mctx->get_mem() &&
                   mctx->get_mem()->q4r_plan.active) {
            return false;
        }"""))
    a="""                qsa->fresh_rows = ggml_new_tensor_1d(ctx0, GGML_TYPE_I32, n_blocks);
                ggml_set_input(qsa->fresh_rows);"""
    model.append((a,read("build.inc")))
    model.append(("    if (kb && !inp->kb_full) {",read("graph.inc")))
    # Studio can request NONE plus MTP or other unused types. Its historical
    # mtp_only flag describes the request. Require exactly one actual MTP implementation.
    requested="""                                if (params_base.speculative.types.size()==1 &&
                                    params_base.speculative.types.front()==COMMON_SPECULATIVE_TYPE_DRAFT_MTP &&
                                    n_draft_max==2) {
                                    q4r_presence_snapshot(slot.smpl.get(),model_tgt,slot.spec_sample.q4r_recent);
                                }"""
    initialized="""                                const bool pure=common_speculative_q4r_pure_mtp(spec.get());
                                if (pure && n_draft_max==2 && params_base.n_parallel==1) {
                                    q4r_presence_snapshot(slot.smpl.get(),model_tgt,slot.spec_sample.q4r_recent);
                                }
                                const bool ready=slot.spec_sample.q4r_recent.size()==64;
                                static std::atomic<bool> reported[2]{};
                                if (!reported[ready].exchange(true,std::memory_order_relaxed)) {
                                    SRV_INF("Q4R_MTP_ADMISSION schema=1 initialized_mtp=%d depth2=%d snapshot=%d\\n",
                                            int(pure),int(n_draft_max==2),int(ready));
                                }"""
    return {"tools/server/server-context.cpp":[(requested,initialized)],"src/llama-memory-hybrid-idx.cpp":mem,"src/llama-memory-hybrid-idx.h":header,
            "src/llama-context.cpp":context,"src/models/qwen4exp.cpp":model}

def apply(path,raw,edits):
    s=raw
    for a,b in edits:
        if s.count(a)!=1:raise ValueError("anchor "+path+" "+a[:80])
        s=s.replace(a,b)
    rev=s
    for a,b in reversed(edits):
        if rev.count(b)!=1:raise ValueError("inverse "+path)
        rev=rev.replace(b,a)
    if rev!=raw:raise ValueError("reconstruction "+path)
    return s

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--engine",type=Path,required=True)
    tree=parser.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(HERE.parent/"test20_fresh_score/stage.py"),"--engine",str(tree)],check=True)
    pin=json.loads((HERE/"parent.json").read_bytes())
    for p,want in pin.items():
        if sha((tree/p).read_bytes())!=want:raise ValueError("parent drift "+p)
    subprocess.run([sys.executable,str(HERE.parent/"mtp_presence/stage.py"),str(tree),str(tree.parent/"sampler.inc")],check=True)
    writes={p:apply(p,(tree/p).read_bytes().decode(),e) for p,e in changes().items()}
    name="src/q4r_rank_cache.hpp"
    if (tree/name).exists():raise ValueError("header collision")
    writes[name]=read("q4r_rank_cache.hpp")+"\n"
    for p,s in writes.items():
        (tree/p).write_bytes(s.encode())
        print("Q4R_TEST21_STAGE",p,sha(s.encode()))
if __name__=="__main__":main()
