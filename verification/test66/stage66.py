"""Install on the attested Test64 server used by Test65. Keep the existing verifier."""
from pathlib import Path
import hashlib, json
import width66, perf66

here=Path(__file__).resolve().parent

def apply(s):
    def edit(old,new):
        nonlocal s
        if s.count(old)!=1: raise ValueError('server anchor '+old[:90])
        s=s.replace(old,new)
    def before(anchor,extra):
        edit(anchor,extra+anchor)
    headers=''.join((here/name).read_text(encoding='utf-8').replace('#pragma once','').replace('#include "dictionary66.h"','')+'\n' for name in ('dictionary66.h','request66.h'))
    before('struct server_slot {',headers)
    before('    q4r64::bank bank64;', '    q4r66::request dict66;\n')
    before('        retry64={}; bank64={};','        dict66={};\n')
    before('    bool split_fast64=false;', '    bool split_dict66=false;\n')
    # Deliberately independent of STRIX_SPEC_ADAPT and the timed controller.
    before('        split_fast64=q4r64::enabled()',r'''        split_dict66=q4r64::enabled() && q4r63::flag("Q4R_TEST66",true) &&
                q4r63::flag("Q4R_DICT66",true) && q4r63::flag("Q4R_NANO_CHAT45",true) &&
                q4r63::flag("Q4R_CHAT37",true) && q4r63::flag("Q4R_PERF_AUTO",true) &&
                q4r_copy43::setting()>0 && pair6 && pure28 && mtp_only && owner35 &&
                !q4r_dual && ctx_dft && !params_base.speculative.has_synth() &&
                params_base.n_parallel==1 && params_base.n_gpu_layers!=0 &&
                nano61_bounds && max26<=3 && draft28.n_max<=3 && nano61_overrides &&
                q4r_nano62::table_opt_in() && q4r_env_state("Q4R_MTP29")!=0;
''')
    before('                if (flash55) SLT_INF(slot,"Q4R_MEDIA55',r'''                if (split_dict66) {
                    const unsigned media66=input55 | media55.reused;
                    auto & lk=slot.lookup32;
                    slot.dict66.on=!rt.enabled && !lk.enabled && !slot.truncated &&
                        !slot.media_suspend55 && !slot.audio_stream && lora_get_enabled_ids(slot.lora).empty() &&
                        !(media66 & ~unsigned(q4r55::image)) && (!media66 || q4r_projector37) &&
                        task.type==SERVER_TASK_TYPE_COMPLETION && !task.is_parent() && !task.is_child() &&
                        task.params.n_cmpl==1 && slot.spec_sampling && !cfg45.backend_sampling &&
                        cfg45.seed==LLAMA_DEFAULT_SEED && cfg45.temp>0.f && std::isfinite(cfg45.temp);
                    if (slot.dict66.on) {
                        lk.enabled=true;
                        lk.shadow=q4r_env_state("Q4R_SHADOW32")==1;
                        lk.independent43=lk.copy42.limit=q4r_copy43::setting();
                    }
                    SLT_INF(slot,"Q4R_ADMIT66 req=%d dict=%d shadow=%d media=%u sampled=%d seeded=%d\n",
                        int(task.id),int(slot.dict66.on),int(lk.shadow),media66,int(slot.spec_sampling),int(cfg45.seed!=LLAMA_DEFAULT_SEED));
                }
''')
    before('        slot.sampled = result.tok;',r'''        if (slot.dict66.on && slot.lookup32.enabled && !slot.truncated) {
            slot.dict66.commit(slot.prompt.tokens,result.tok,shadow_origin40==3,[&](int t) {
                return t>=0 && t<llama_vocab_n_tokens(vocab) && !llama_vocab_is_eog(vocab,t) &&
                    !(llama_vocab_get_attr(vocab,t)&(LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_UNKNOWN |
                        LLAMA_TOKEN_ATTR_USER_DEFINED | LLAMA_TOKEN_ATTR_UNUSED));
            },[](){return ggml_time_us();});
        }
''')
    # Choose before width, not inside the adaptive branch. Never train MTP on copies.
    a='            if(n_gen==1 && slots.size()==1 && slots.front().rt45.enabled && !slots.front().spec_is_replay &&'
    edit(a,r'''            const auto copy66=[&]() -> int {
                if (!split_dict66 || n_gen!=1 || slots.size()!=1 || changed39) return 0;
                auto & slot=slots.front();
                if (!slot.dict66.on || !slot.lookup32.enabled || !slot.task || !slot.can_speculate() ||
                        slot.truncated || slot.repeat61_tainted || slot.spec_is_replay ||
                        !slot.spec_draft.empty() || !slot.spec_sampling || slot.rt45.enabled) return 0;
                const int limit=copy_limit42(slot,user_cap,n_draft_cap_sampled,slot.get_n_draft_max());
                return slot.dict66.select(slot.lookup32,limit,[](){return ggml_time_us();});
            };
            if (const int width66=copy66()) {
                q4r_single=true;
                n_draft_cap=n_draft_cap_sampled=width66;
                spec_adapt.t_d=-1;
            } else '''+a.lstrip())
    edit('if(!split_width63r6 && lk.enabled && slot.spec_sampling','if(!slot.dict66.on && !split_width63r6 && lk.enabled && slot.spec_sampling')
    edit('const bool q4r_no_history_copy = fast64 ||','''const bool copy_only66=slot.dict66.on && slot.lookup32.width==n_draft_max &&
                                !slot.spec_is_replay && !std::getenv("Q4R_MTP_NO_HISTORY_COPY") &&
                                !std::getenv("Q4R_EXPERIMENTAL_MTP_VISION_HISTORY");
                        const bool q4r_no_history_copy = copy_only66 || fast64 ||''')
    before('                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);',r'''                if (slot.dict66.on && !slot.spec_is_replay && !slot.spec_sample.width32 && n_draft>=1 && n_draft<=3)
                    ++slot.dict66.mtp[n_draft];
''')
    before('            SLT_INF(*this,"Q4R_END55',r'''            if (dict66.on) {
                const auto & d=dict66.index;
                const auto & l=lookup32;
                SLT_INF(*this,"Q4R_DICT66 req=%d rows=%llu prompt=%llu text=%llu cuts=%llu probes=%llu matches=%llu short=%llu long=%llu collisions=%llu skipped=%llu verified=%d offered=%d kept=%d repairs=%d cap=%d shadow=%d seed_us=%lld search_us=%lld mtp=%d,%d,%d\n",
                    int(task->id),(unsigned long long)dict66.seed_rows,(unsigned long long)dict66.seed_text,
                    (unsigned long long)d.tokens,(unsigned long long)d.cuts,(unsigned long long)d.probes,
                    (unsigned long long)d.hits,(unsigned long long)d.short_hits,(unsigned long long)d.long_hits,
                    (unsigned long long)d.collisions,(unsigned long long)dict66.skipped,l.verified,l.proposed,l.kept,
                    l.repairs,l.copy42.cap,int(l.shadow),(long long)dict66.seed_us,(long long)dict66.search_us,
                    dict66.mtp[1],dict66.mtp[2],dict66.mtp[3]);
            }
''')
    return s

def install(src):
    pins=json.loads((here.parent/'test64/server.json').read_bytes())['server']
    records={}
    for name in ('server-context.cpp','health63r3.h'):
        key='tools/server/'+name
        p=src/key
        if hashlib.sha256(p.read_bytes()).hexdigest()!=pins[key]['sha256']:
            raise ValueError('Test65 drift '+key)
        s=p.read_text(encoding='utf-8')
        s=perf66.apply(apply(width66.apply(s))) if name.endswith('.cpp') else perf66.apply_health(s)
        data=s.replace('\n','\r\n').encode()
        p.write_bytes(data)
        records[key]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    return records
