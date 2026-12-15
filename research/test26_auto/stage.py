"""Reproduce the 40 pinned Test25 files before staging Test26."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def read(name):
    return (HERE/name).read_text(encoding="utf-8").rstrip()

def once(s,a,b):
    if a==b or s.count(a)!=1: raise ValueError("anchor "+a[:80])
    t=s.replace(a,b)
    if t.count(b)!=1 or t.replace(b,a)!=s: raise ValueError("inverse "+a[:80])
    return t

def server(s):
    k='#include "q4r_vision_adapt.hpp"'
    s=once(s,k,k+'\n#include <algorithm>\n#include <cstring>\n'+read('policy.inc'))
    k='    bool q4r_vision_adapt = false;'
    s=once(s,k,k+'\n    bool q4r_auto_active26=false, q4r_clone26=false;')
    k='        const int master = q4r_env_state("Q4R_PROFILE");'
    s=once(s,k,k+'\n'+read('enable.inc'))
    s=once(s,'spec_adapt_on() && (q4r_profile_adapt || q4r_dflash_adapt || q4r_vision_adapt)',
           'spec_adapt_on() && (q4r_auto_active26 || q4r_profile_adapt || q4r_dflash_adapt || q4r_vision_adapt)')
    k='const int d_max = std::min({q4r_dflash_adapt ? 7 : 4, common_speculative_n_max(spec.get()), user_cap, slot.get_n_draft_max()});'
    s=once(s,k,'''const int d_max = q4r_auto_active26 ?
                            q4r_auto26::ceiling(common_speculative_n_max(spec.get()),user_cap,table_cap,slot.get_n_draft_max()) :
                            std::min({q4r_dflash_adapt ? 7 : 4, common_speculative_n_max(spec.get()), user_cap, slot.get_n_draft_max()});''')
    s=once(s,'        int probe = -1;\n        for (int d = d_min; d <= d_max && probe < 0; ++d) {',
            '''        const bool auto26=ng==1 && q4r_auto_active26;
        int probe = auto26 ? q4r_auto26::probe(d_max,sa.n[1]) : -1;
        for (int d = d_min; d <= d_max && probe < 0; ++d) {''')
    s=once(s,'        sa.left = sa.probing ? 3 : 15;',
           '        sa.left = sa.probing ? (auto26 ? 8 : 3) : (auto26 ? 31 : 15);')
    s=once(s,'        if (sa.untimed > 0) {','''        if (q4r_auto_active26 && sa.t_ng==1 && (sa.t_gen_rows!=sa.t_d+1 || sa.t_d<1 || sa.t_d>3)) return;
        if (sa.untimed > 0) {''')
    k='            sa.at[sa.t_ng][sa.t_d] = sa.step;'
    s=once(s,k,k+r'''
            if (q4r_auto_active26 && sa.t_ng==1 && (n==8 || (sa.step%64)==0)) {
                SRV_INF("Q4R_AUTO26_SAMPLE schema=1 depth=%d samples=%d tokens_s=%.3f ms=%.3f\n",sa.t_d,n,1000.0*t/m,m);
            }''')
    s=once(s,'q4r_need_sampler_clone(q4r_skip_clone,slot.spec_is_replay,','q4r_need_sampler_clone(q4r_skip_clone || q4r_clone26,slot.spec_is_replay,')
    return s

def model(s):
    s=once(s,'    std::vector<int32_t> fresh_identity;','    int flash26=0;\n    std::vector<int32_t> fresh_identity;')
    k='            if (q4r_fresh::eligible({int64_t(hparams.n_layer()), int64_t(hparams.n_expert),'
    s=once(s,k,'''            if (q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_AUTO26")) &&
                q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_POOL25")) && qsa->compact &&
                qsa->score_strip==n_tps && qsa->score_key_limits.empty() &&
                q4r_flash25::shape(hparams.n_layer(),hparams.n_embd,hparams.n_head(),hparams.n_head_kv(),
                                  hparams.n_expert,hparams.n_expert_used(),idx_dim,n_idx_h,r,hparams.indexer_top_k) &&
                q4r_flash25::decode(il,n_stream,ubatch.n_seqs_unq,n_tps,n_blocks,cparams.offload_kqv,
                                  qwen4exp_pos_scalar(ubatch),false)) {
                qsa->flash26=q4r_flash25::family(model.layers);
            }
            if (qsa->flash26 || q4r_fresh::eligible({int64_t(hparams.n_layer()), int64_t(hparams.n_expert),''')
    s=once(s,'        if (inp->fresh_rows && il>=0 && il<=40) {','''        if (inp->flash26 && il>=0 && il<48) {
            family25=inp->flash26;
        } else if (inp->fresh_rows && il>=0 && il<=40) {''')
    s=once(s,'                ggml_set_name(fresh, "q4r_fresh_f16");',
             '                ggml_set_name(fresh, inp->flash26 ? "q4r_flash_f16" : "q4r_fresh_f16");')
    k='                pooled = ggml_get_rows(ctx0, fresh, inp->fresh_rows);'
    s=once(s,k,k+'''
                if (inp->flash26) ggml_format_name(pooled,"q4r_fx26_%d_%02d",inp->flash26,int(il));
                else''')
    s=once(s,'                else\n                ggml_set_name(pooled,il','                else ggml_set_name(pooled,il')
    k='    // strixllama: the cache is read in place through the cell list'
    s=once(s,k,'''    static const bool mask26=q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_AUTO26"));
    if (mask26 && width==2051 && n_sel==2304 && n_query>=1 && n_query<=4 &&
        k->ne[2]>=4608 && k->ne[2]<=262144 && k->ne[3]==1 && k->ne[0]==256 && k->ne[1]==2 &&
        (q->ne[1]==16 || q->ne[1]==24) && k->type==v->type && idx->type==GGML_TYPE_I32) {
        ggml_set_name(shifted->src[0]->src[0],"q4r_mask26_cast");
        ggml_set_name(mask,"q4r_mask26_mask");
        ggml_set_name(rows->src[0],"q4r_mask26_rows");
    }

'''+k)
    return s

def backend(s):
    k='struct ggml_cuda_idx_dec_match {'
    s=once(s,k,k+'\n    int fx26=0, layer26=0;')
    k='    if (memcmp(want.data(), got.data(), n*sizeof(float)) != 0) {'
    s=once(s,k,r'''#ifdef GGML_USE_HIP
    if (m.fx26) {
        const int width=int(m.a.q->ne[1]/4);
        const bool equal=memcmp(want.data(),got.data(),n*sizeof(float))==0;
        ctx.q4r_score26[m.fx26-2][m.layer26][width-1]=equal?1:-1;
        fprintf(stderr,"Q4R_SCORE26_CHECK schema=1 family=%d layer=%d queries=%d blocks=%lld equal=%d\n",
                m.fx26,m.layer26,width,(long long)m.a.rows->ne[0],int(equal));
        return;
    }
#endif
'''+k)
    k='static int ggml_cuda_try_fuse(ggml_backend_cuda_context * cuda_ctx, ggml_cgraph * cgraph, int i) {'
    prep=read('../gather_prepare/prepare.hpp').split('#include <cstdint>')[1].replace('#ifdef __HIPCC__','#ifdef GGML_USE_HIP')
    s=once(s,k,prep+'\n'+read('mask.inc')+'\n'+read('mask_hip.inc')+'\n'+k)
    k='    if (node->op == GGML_OP_MUL_MAT && g_idx_dec_pending.mm == i && g_idx_dec_pending.a.out) {'
    s=once(s,k,'''#ifdef GGML_USE_HIP
    if (node->op==GGML_OP_CPY && !strcmp(node->name,"q4r_mask26_cast")) {
        const int skip26=q4r_mask26_try(*cuda_ctx,cgraph,i);
        if(skip26) return skip26;
    }
#endif
'''+k)
    k='            if (!m.direct_prefill && ggml_cuda_idx_dec_mode() == 2) {'
    s=once(s,k,read("score.inc")+'\n'+k)
    k='            q4r_fresh_observe(g_idx_dec_pending.a, false);'
    s=once(s,k,k+r'''
#ifdef GGML_USE_HIP
            if (g_idx_dec_pending.fx26) {
                const auto & m=g_idx_dec_pending;
                const int width=int(m.a.q->ne[1]/4);
                int & state=cuda_ctx->q4r_score26[m.fx26-2][m.layer26][width-1];
                if (state==1) {
                    fprintf(stderr,"Q4R_SCORE26_RUN schema=1 family=%d layer=%d queries=%d fused=1\n",
                            m.fx26,m.layer26,width);
                    state=2;
                }
            }
#endif''')
    k='if (m.direct_prefill || (m.a.kb->op == GGML_OP_CPY && strcmp(m.a.kb->name, "q4r_fresh_f16") == 0)) {'
    s=once(s,k,'''if (m.direct_prefill || (m.a.kb->op == GGML_OP_CPY &&
                    (!strcmp(m.a.kb->name,"q4r_fresh_f16") || !strcmp(m.a.kb->name,"q4r_flash_f16")))) {''')
    k='            if (cgraph->nodes[i]->op != GGML_OP_GET_ROWS) continue;\n            ggml_cuda_idx_dec_match m;'
    s=once(s,k,'''            if (cgraph->nodes[i]->op==GGML_OP_CPY && q4r_mask26_match(cgraph,i)) {
                auto * input=root(cgraph->nodes[i]->src[0]);
                params->add_alloc_dep(params->user_data,input,cgraph->nodes[i+7]);
                params->add_alloc_dep(params->user_data,input,cgraph->nodes[i+10]);
            }
'''+k)
    return s

def score(s):
    s=once(s,'    const bool wave32_enabled = q4r_idxd_wave32_enabled();','''    static const bool default26=getenv("Q4R_EXPERIMENTAL_AUTO26") &&
            !strcmp(getenv("Q4R_EXPERIMENTAL_AUTO26"),"1");
    static const bool auto_wave26=!getenv("Q4R_QSA_WAVE32_DECODE");
    static const bool auto_pair26=!getenv("Q4R_QSA_PAIR_DECODE");
    static const bool auto_dpp26=!getenv("Q4R_QSA_DPP");
    const bool flash26=default26 && a.kb->op==GGML_OP_CPY && !strcmp(a.kb->name,"q4r_flash_f16");
    const bool wave32_enabled = q4r_idxd_wave32_enabled() || (flash26 && auto_wave26);''')
    s=once(s,'const bool pair=q4r_idxd_pair_shape(nb,nq,pair_enabled) ||',
           'const bool pair=q4r_idxd_pair_shape(nb,nq,pair_enabled || (flash26 && auto_pair26)) ||')
    s=once(s,'        const bool dpp=dpp_enabled;','        const bool dpp=dpp_enabled || (flash26 && auto_dpp26);')
    return s

def header(s):
    k='    int q4r_state25[3][48][4] = {};'
    return once(s,k,k+'\n    int q4r_score26[2][48][4] = {};\n    int q4r_mask26[4] = {};')

def patch(tree):
    pins=json.loads(read("parent.json"))
    if len(pins)!=40: raise ValueError("Test25 inventory")
    for rel,expected in pins.items():
        if hashlib.sha256((tree/rel).read_bytes()).hexdigest()!=expected: raise ValueError("Test25 drift "+rel)
    cuda="ggml/src/ggml-cuda/"
    for path,fn in [("tools/server/server-context.cpp",server),("src/models/qwen4exp.cpp",model),
                    (cuda+"common.cuh",header),(cuda+"ggml-cuda.cu",backend),(cuda+"idx-relu-sum.cu",score)]:
        file=tree/path
        content=fn(file.read_bytes().decode())
        file.write_bytes(content.encode())
        if fn==model:
            a=content.index("    ggml_tensor * idx = ggml_view_2d(ctx0, top_k, width, n_query, top_k->nb[1], 0);")
            b=content.index("    // strixllama: the cache is read in place through the cell list",a)
            (tree.parent/"mask_graph26.inc").write_bytes(content[a:b].encode())

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--engine",type=Path,required=True)
    tree=p.parse_args().engine.resolve()
    subprocess.run([sys.executable,str(HERE.parent/"test25_flash/stage.py"),"--engine",str(tree)],check=True)
    patch(tree)
