"""Test42 exact text proposals, sampled MTP and DFlash use distinct handoffs."""
from pathlib import Path

SERVER='tools/server/server-context.cpp'
HEADER='tools/server/copy42.h'
SPEC='common/speculative.cpp'
SPEC_H='common/speculative.h'
FLASH='tools/server/flash41.h'
ENTRY='tools/server/server.cpp'

def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError('copy42 anchor drift: '+a[:96])
    return s.replace(a,b)

def lookup(s):
    left=s.index('struct q4r_lookup32 {')
    right=s.index('struct server_slot {',left)
    body=s[left:right]
    for a,b in [
        ('    struct cell {','    q4r42::state copy42;\n    struct cell {'),
        ('reached[3]{}, accepted[3]{}','reached[7]{}, accepted[7]{}'),
        ('d<1 || d>3 || tokens','d<1 || d>7 || tokens'),
        ('cell by_match[2][4]','cell by_match[2][8]'),
        ('int candidate[3]','int candidate[7]'),
        ('by_depth[4]{}, reach[3]{}, hit[3]{}','by_depth[8]{}, reach[7]{}, hit[7]{}'),
        ('        previous36.clear();','        previous36.clear();\n        copy42.clear();'),
        ('limit<1 || limit>3 || last<0','limit<1 || limit>(copy42.limit ? 7 : 3) || last<0'),
        ('        indexed=n;','        copy42.extend(token,indexed,n);\n        indexed=n;'),
        ('if(k<0 || index[k]<6) return 0;', 'if(k<0 || (index[k]<6 && !copy42.limit)) return 0;'),
        ('while(m<16 && m<at','while(m<(copy42.limit ? 32 : 16) && m<at'),
        ('if (second36 && len<16 && previous36[k]>=6)', 'if (second36 && len<(copy42.limit ? 32 : 16) && previous36[k]>=6)'),
        ('        if(len<6) return 0; // hash collision',
         '''        const bool chain42=copy42.select(token,suffix,n,end,len);
        if(len<6) return 0; // hash collision
        limit=copy42.budget(limit,len,chain42);'''),
        ('if(available<1 || available>3) return 0;',
         'if(available<1 || available>(copy42.limit ? std::min(copy42.limit,7) : 3)) return 0;'),
        ('            if(rate>best) {best=rate;d_best=d;}',
         '''            if(rate>best) {best=rate;d_best=d;}
            if(copy42.limit && cls && d_best==d && c.emitted>=1.0+0.85*d && d>=3) break;'''),
        ('if(width<1 || width>3 || accepted<0 || accepted>width) return;',
         '''if(width<1 || width>(copy42.limit ? std::min(copy42.limit,7) : 3) || accepted<0 || accepted>width) return;
        copy42.commit(width,accepted);''')]:
        body=one(body,a,b)
    return s[:left]+body+s[right:]

def server(s):
    s=lookup(s)
    def edit(a,b):
        nonlocal s
        s=one(s,a,b)
    edit('#include "flash41.h"','#include "flash41.h"\n#include "copy42.h"')
    # Reuse the validated token view for long Nano and Muse histories too.
    # This avoids calling back into the vocabulary DLL for every rolling key.
    edit('    q4r41::history flash41;', '    q4r41::history flash41, checked42;')
    edit('        flash41={};', '        flash41={};\n        checked42={};')
    edit('                slot.flash41={};', '                slot.flash41={};\n                slot.checked42={};')
    if s.count('slot.flash41.invalidate();')!=2: raise ValueError('history edits')
    s=s.replace('slot.flash41.invalidate();','slot.flash41.invalidate(); slot.checked42.invalidate();')
    # Model proposals keep the previous rate/fit and width gates. A wider
    # configured MTP may still make verified copies with no fit or q rows.
    edit('                    slot.lookup32.enabled=test32 && slot.enabled30 && (mode==-1 || mode==1);',
         '''                    const bool allow42=q4r42::setting(std::getenv("Q4R_COPY42"),std::getenv("Q4R_COPY42_MAX"))>0 &&
                            q4r_feature_on(true,q4r_env_state("Q4R_PROFILE"),q4r_env_state("Q4R_MTP29")) &&
                            !std::getenv("STRIX_SPEC_QSCALE") &&
                            (!std::getenv("Q4R_ADAPT30") || q4r_env_state("Q4R_ADAPT30")==1) &&
                            (q4r_nano36_active || (q4r_flash41 && q4r_feature_on(true,-1,q4r_env_state("Q4R_FLASH_CHAT41")))) &&
                            (q4r_auto_active26 || wide34) && common_speculative_q4r_pure_mtp(spec.get()) &&
                            common_speculative_n_max(spec.get())>=4 && spec_adapt_on() &&
                            slots.size()==1 && task.type==SERVER_TASK_TYPE_COMPLETION &&
                            !task.is_parent() && !task.is_child() && task.params.n_cmpl==1 && !slot.audio_stream &&
                            !sp.backend_sampling && sp.seed==LLAMA_DEFAULT_SEED && sp.temp>0.f;
                    slot.lookup32.enabled=test32 && (slot.enabled30 || allow42) && (mode==-1 || mode==1);''')
    edit('const bool allow37=q4r_nano36_active && q4r_auto_active26 && slot.lookup32.enabled &&',
         'const bool allow37=q4r_nano36_active && (q4r_auto_active26 || allow42) && slot.lookup32.enabled &&')
    edit('                    if (q4r_auto_active26) {\n                        SLT_INF(slot,"Q4R_RATE30',
         '''                    if (q4r_auto_active26 || allow42) {
                        SLT_INF(slot,"Q4R_RATE30''')
    edit('''            }
        } else {
            slot.smpl.reset();
        }

        // the per-request limit''',
         '''                if (slot.lookup32.enabled && (q4r_muse36 || slot.flash41.active ||
                            (q4r_nano36_active && !q4r_projector37 && !slot.prompt.tokens.has_mtmd && !task.tokens.has_mtmd)) &&
                        slots.size()==1 && !slot.audio_stream && task.type==SERVER_TASK_TYPE_COMPLETION &&
                        !task.is_parent() && !task.is_child() && task.params.n_cmpl==1 &&
                        task.params.sampling.seed==LLAMA_DEFAULT_SEED &&
                        q4r_feature_on(true,q4r_env_state("Q4R_PROFILE"),-1)) {
                    slot.lookup32.copy42.limit=q4r42::setting(std::getenv("Q4R_COPY42"),std::getenv("Q4R_COPY42_MAX"));
                    slot.checked42.active=slot.lookup32.copy42.limit && !slot.flash41.active;
                }
            }
        } else {
            slot.smpl.reset();
        }

        // the per-request limit''')
    # Never increase configured model depth or override a manager/runtime cap.
    edit('        int n_draft_cap         = INT_MAX;',
         '''        const auto copy_limit42=[&](server_slot & slot,int runtime,int table,int remaining) {
            if (!slot.lookup32.copy42.limit || !ctx_tgt || !ctx_dft || !spec) return 0;
            const auto context=[](common_context_seq_rm_type mode,llama_context * ctx) {
                if (mode==COMMON_CONTEXT_SEQ_RM_TYPE_FULL) return 3;
                return q4r42::rollback(mode==COMMON_CONTEXT_SEQ_RM_TYPE_PART,
                        mode==COMMON_CONTEXT_SEQ_RM_TYPE_RS,llama_n_rs_seq(ctx),llama_n_ubatch(ctx));
            };
            const int allowed=q4r42::capacity(slot.lookup32.copy42.limit, params_base.speculative.draft.n_max,
                    common_speculative_n_max(spec.get()),runtime,table,remaining,
                    std::min<int>(llama_n_batch(ctx_tgt),llama_n_batch(ctx_dft)),
                    std::min<int>(llama_n_ubatch(ctx_tgt),llama_n_ubatch(ctx_dft)),
                    context(ctx_tgt_seq_rm_type,ctx_tgt),context(ctx_dft_seq_rm_type,ctx_dft),q4r_nano36_active?5:7);
            slot.lookup32.copy42.cap=std::max(slot.lookup32.copy42.cap,allowed);
            return allowed;
        };
        int n_draft_cap         = INT_MAX;''')
    edit('if(lk.enabled && slot.spec_sampling && d_max<=3 && !slot.spec_is_replay) {',
         'if(lk.enabled && slot.spec_sampling && (d_max<=3 || lk.copy42.limit) && !slot.spec_is_replay) {')
    edit('''                            const int vocab41 = flash.active ? llama_vocab_n_tokens(vocab) : 0;''',
         '''                            const int limit42=lk.copy42.limit ?
                                    copy_limit42(slot,user_cap,table_cap,slot.get_n_draft_max()) : std::min(3,d_max);
                            const int short42=std::min({d_max,3,limit42});
                            const int vocab41 = (flash.active || lk.copy42.limit) ? llama_vocab_n_tokens(vocab) : 0;''')
    edit('''                            int available=flash.active ?
                                    flash.find(slot.prompt.tokens,slot.sampled,d_max,valid41,lk,slot.chat37) :
                                    lk.find(slot.prompt.tokens,slot.sampled,d_max);''',
         '''                            int available=flash.active ?
                                    flash.find(slot.prompt.tokens,slot.sampled,limit42,valid41,lk,slot.chat37) :
                                    lk.copy42.limit ? slot.checked42.find(slot.prompt.tokens,slot.sampled,limit42,valid41,lk,slot.chat37) :
                                    lk.find(slot.prompt.tokens,slot.sampled,short42);''')
    edit('slot.chat37.fallback(flash.ids,slot.sampled,d_max,baseline,','slot.chat37.fallback(flash.ids,slot.sampled,short42,baseline,')
    edit('slot.chat37.fallback(slot.prompt.tokens,slot.sampled,d_max,baseline,','slot.chat37.fallback(slot.prompt.tokens,slot.sampled,short42,baseline,')
    edit('''                            if(lk.width<0 || lk.width>3 || lk.width!=n_draft_max || !q4r_single || slot.spec_is_replay) lk.width=0;''',
         '''                            if(lk.width<0 || lk.width>(lk.copy42.limit ? 7 : 3) || lk.width!=n_draft_max ||
                                    !q4r_single || slot.spec_is_replay) lk.width=0;''')
    # Muse copies pay no diffusion step. Grant the pre-choice ceiling if the
    # exact source is stronger than the model's current width, never more.
    edit('                // Keep greedy fixture paths unchanged. Train only on ordinary sampled Muse',
         '''                const int before42=n_draft_max;
                // Keep greedy fixture paths unchanged. Train only on ordinary sampled Muse''')
    edit('                            const int limit39 = std::min(n_draft_max,3);',
         '''                            const int limit39 = base39.copy42.limit ?
                                    std::min(before42,copy_limit42(slot,runtime_cap,table_cap,remaining)) :
                                    std::min(n_draft_max,3);''')
    edit('const int exact39 = valid39(slot.sampled) ? base39.find(seen39,slot.sampled,limit39) : 0;',
         '''const int exact39 = base39.copy42.limit ?
                                    slot.checked42.find(h39,slot.sampled,limit39,valid39,base39,chat39) :
                                    (valid39(slot.sampled) ? base39.find(seen39,slot.sampled,limit39) : 0);''')
    edit('chat39.fallback(h39,slot.sampled,limit39,rate39,',
         'chat39.fallback(h39,slot.sampled,std::min({3,n_draft_max,limit39}),rate39,')
    edit('if (!base39.indexed && h39.size()<=1048576)','if (!base39.copy42.limit && !base39.indexed && h39.size()<=1048576)')
    edit('if ((q4r_muse36 || slot.flash41.active) && slot.lookup32.enabled) {',
         'if ((q4r_muse36 || slot.flash41.active || slot.lookup32.copy42.limit) && slot.lookup32.enabled) {')
    edit('''            if (flash41.active) {
                SLT_INF(*this,"Q4R_FLASH_INDEX41''',
         '''            if (lk.copy42.limit) {
                const auto & e42=lk.copy42;
                SLT_INF(*this,"Q4R_COPY42 schema=1 active=1 cap=%d long_hits=%d chain_hits=%d wide=%d wide_draft=%d wide_keep=%d reach=%d,%d,%d,%d hit=%d,%d,%d,%d\\n",
                        e42.cap,e42.long_hits,e42.chain_hits,e42.wide,e42.wide_draft,e42.wide_keep,
                        lk.reach[3],lk.reach[4],lk.reach[5],lk.reach[6],lk.hit[3],lk.hit[4],lk.hit[5],lk.hit[6]);
            }
            if (flash41.active) {
                SLT_INF(*this,"Q4R_FLASH_INDEX41''')
    return s

def stage(root):
    files={p:(root/p).read_text(encoding='utf-8') for p in (SERVER,SPEC,SPEC_H,FLASH,ENTRY)}
    files[SERVER]=server(files[SERVER])
    files[ENTRY]=one(files[ENTRY],'if (!set_default("Q4R_MUSE40_PAIR",muse39)) {',
          '''if (!set_default("Q4R_MUSE40_PAIR",muse39) ||
            !set_default("Q4R_MUSE42_VERIFY",muse39) || !set_default("Q4R_MUSE42_TAIL",muse39)) {''')
    files[FLASH]=one(files[FLASH],'limit > 3','limit > 7')
    files[SPEC]=one(files[SPEC],'dp.drafting && dp.n_max >= 1 && dp.n_max <= 3 &&',
                                'dp.drafting && dp.n_max >= 1 && dp.n_max <= 7 &&')
    files[SPEC]=one(files[SPEC],'sp.width32<=3 && sp.width32==dp.n_max','sp.width32<=7 && sp.width32<=params.n_max && sp.width32==dp.n_max')
    files[SPEC_H]=one(files[SPEC_H],'llama_token lookup32[3]{}','llama_token lookup32[7]{}')
    if (root/HEADER).exists(): raise ValueError('header exists')
    files[HEADER]=Path(__file__).with_name('copy42.h').read_text(encoding='utf-8')
    for p,s in files.items():
        (root/p).write_bytes(s.encode())
    return list(files)
