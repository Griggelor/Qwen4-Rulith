"""Apply the rate experiment only to the attested Test29 engine."""
from pathlib import Path
import hashlib, sys, textwrap
root=Path(sys.argv[1])
here=Path(__file__).parent
hashes={
    "common/sampling.cpp":"6fcb7b15f29c3a9d233256611ae163f2d822f47378da4f3fa0f8a8dfbd7c8368",
    "common/speculative.cpp":"38bd96009878c22eb2ed795b45a96b9c65967fd75bb368de970f7b9b93f8d891",
    "common/sampling.h":"419f5b6cfd909bf045b3398a0baa46b6494dfe0ae05440e836e4840be64506a0",
    "common/speculative.h":"1de68b605e7eef53c8aef2abbc5a43d0eaf6b6832600f3af299923bcdf5d9830",
    "tools/server/server-context.cpp":"025167d77fc5cb62066dd8080afd0de28badd2938cccba3915fa1c024515f9b2",
}
src={}
for p,h in hashes.items():
    raw=(root/p).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=h: raise ValueError("Test29 drift: "+p)
    src[p]=raw.decode()
def change(old,new):
    if src[path].count(old)!=1: raise ValueError((path,old))
    src[path]=src[path].replace(old,new)
def include(name):
    return (here/name).read_text(encoding="utf-8").rstrip()
path="common/sampling.h"
change("#include <vector>","#include <vector>\n#include <algorithm>\n#include <cmath>\n#include <cstdio>")
fn="common_sampler_sample_and_accept_n_spec"
start=src[path].index("std::vector<llama_token> "+fn+"(")
sig=src[path][start:src[path].index(");",start)+1]
sig30=sig[:-1].replace(fn,fn+"30")+", q4r_fit30 * fit30)"
gate="bool q4r_can_fit30(const common_sampler * s)"
change(sig+";",sig+";\n\n"+include("fit.inc")+"\n"+gate+";\n"+sig30+";")
path="common/sampling.cpp"
change(sig+" {",gate+""" {
    return s && !s->grmr && s->params.temp>0.f && !s->params.backend_sampling;
}

"""+sig+""" {
    return common_sampler_sample_and_accept_n_spec30(gsmpl,ctx,idxs,draft,draft_q,rng,is_replay,nullptr);
}

"""+sig30+" {")
needle="            spec_target_probs(gsmpl, ctx, idxs[i]);"
change(needle,needle+"""
            if (fit30 && !is_replay && has_draft && i<3 && !gsmpl->grmr &&
                !(gsmpl->rbudget && common_reasoning_budget_get_state(gsmpl->rbudget)==REASONING_BUDGET_FORCING)) {
                fit30->observe(i,cur_p,draft_q[i],gsmpl->params.temp);
            }""")
path="common/speculative.h"
needle="    std::vector<std::vector<llama_token_data>> * q = nullptr;"
change(needle,needle+"\n    float q4r_scale30[3]={1.f,1.f,1.f};")
path="common/speculative.cpp"
change("if (!sp.q4r_recent.empty() && n_seq==1", "const bool eligible30=sp.q4r_recent.size()==64 && n_seq==1")
change("result.size()==sp.q->size() &&\n                        q4r_presence::adjust(", "result.size()==sp.q->size();\n                    if (eligible30 && q4r_presence::adjust(")
change("    id = common_sampler_spec_draw_q(proposal, sp.temp, sp.top_k, sp.top_p, sp.min_p, sp.qscale, *sp.rng,",
r"""    const float scale30=eligible30 && cur_p->size<=10 ? sp.q4r_scale30[result.size()] : sp.qscale;
                    if (scale30!=sp.qscale) {
                        static std::atomic<bool> used30[3]{};
                        if (!used30[result.size()].exchange(true,std::memory_order_relaxed))
                            std::fprintf(stderr,"Q4R_DRAW30 position=%d scale=%.2f\n",int(result.size())+1,double(scale30));
                    }
                    id = common_sampler_spec_draw_q(proposal, sp.temp, sp.top_k, sp.top_p, sp.min_p, scale30, *sp.rng,""")
path="tools/server/server-context.cpp"
needle="    common_speculative_sample_params spec_sample;"
change(needle,"""    q4r_fit30 fit30;
    bool enabled30=false, live30=false;
"""+needle)
needle="                slot.spec_sampling = on && spec"
change(needle,"""                slot.enabled30=slot.live30=false;
                slot.fit30=q4r_fit30{};
"""+needle)
needle="                    slot.spec_sample.qscale = qscale;"
change(needle,needle+r"""
                    slot.enabled30=q4r_auto_active26 && q4r_proposal29 && spec_adapt_on() &&
                        q4r_auto28::request(params_base.speculative.draft.probabilistic,true,sp.temp,sp.seed!=LLAMA_DEFAULT_SEED) &&
                        !std::getenv("STRIX_SPEC_QSCALE") && q4r_can_fit30(slot.smpl.get()) &&
                        common_speculative_q4r_pure_mtp(spec.get()) &&
                        (!std::getenv("Q4R_ADAPT30") || q4r_env_state("Q4R_ADAPT30")==1);
                    if (q4r_auto_active26) SLT_INF(slot,"Q4R_RATE30 enabled=%d\n",int(slot.enabled30));""")
needle="                            slot.spec_sample.rng = &slot.spec_draft_rng;"
change(needle,"""                            slot.live30=slot.enabled30 && q4r_single && !slot.spec_is_replay &&
                                slot.spec_sample.q4r_recent.size()==64;
                            for (int d=0;d<3;++d) {
                                slot.spec_sample.q4r_scale30[d]=slot.live30 ? slot.fit30.pos[d].scale : slot.spec_sample.qscale;
                            }
"""+needle)
change("accepted = "+fn+"(","accepted = "+fn+"30(")
change("slot.spec_draft_q, slot.spec_verify_rng, slot.spec_is_replay);",
"""slot.spec_draft_q, slot.spec_verify_rng, slot.spec_is_replay,
                            slot.live30 && !slot.spec_is_replay ? &slot.fit30 : nullptr);""")
needle="        int     held28 = 0;"
change(needle,needle+"\n"+textwrap.indent(include("rate.inc"),"        ")+"\n        q4r_rate30 rate30;")
change("        sa.held28 = 0;","        sa.held28 = 0;\n        sa.rate30={};")
needle="            sa.at[sa.t_ng][sa.t_d] = sa.step;"
change(needle,needle+"""
            if (q4r_auto_active26 && sa.t_ng==1 && slots[0].enabled30 && !slots[0].spec_is_replay)
                sa.rate30.add(sa.t_d,int(tok));""")
needle="            d_new=q4r_auto28::winner(tp,d_max,sa.held28);"
change(needle,r"""            if (slots[0].enabled30) {
                sa.rate30.score(d_max,sa.ms[1],tp);
                if (!sa.held28 || spec_adapt_dbg()) {
                    SRV_INF("Q4R_RATE30 reached=%d,%d,%d conditional=%.3f,%.3f,%.3f ms=%.2f,%.2f,%.2f\n",
                            sa.rate30.n[1],sa.rate30.n[2],sa.rate30.n[3],
                            sa.rate30.hit[1],sa.rate30.hit[2],sa.rate30.hit[3],
                            sa.ms[1][1],sa.ms[1][2],sa.ms[1][3]);
                }
            }
"""+needle)
for p,s in src.items(): (root/p).write_bytes(s.encode())
print("Test30 source scope PASS",sorted(src))
