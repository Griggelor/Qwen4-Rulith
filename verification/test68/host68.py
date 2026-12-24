"""Install Test68 request telemetry and exact, two-observation short suffix fallback."""
from pathlib import Path
import hashlib
here=Path(__file__).resolve().parent

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('host68 drift '+a[:70])
    return s.replace(a,b)

def dictionary(s):
    a='    uint64_t collisions = 0, short_hits = 0, long_hits = 0;'
    s=once(s,a,a+'\n'+(here/'consensus68.inc').read_text())
    a='        collisions = short_hits = long_hits = 0;'
    s=once(s,a,a+'''
        pairs68.clear(); stopped68=false; pending68=streak68=0;
        probes68=agree68=verified68=offered68=kept68=misses68=ambiguous68=collisions68=0;''')
    a='        entry e{id, {}};'
    s=once(s,a,'        remember68();\n'+a)
    a='        end -= shift;'
    s=once(s,a,'        pairs68.clear(); // cold restart at 32-bit rollover\n'+a)
    a='            seed_rows=prompt.size();'
    s=once(s,a,a+'\n            if (index.enabled68) index.reserve68(seed_rows);')
    a='    void remember68() {'
    s=once(s,a,'''    void reserve68(uint64_t n) {
        history.reserve(n>capacity-1024 ? capacity : size_t(n)+1024);
    }
'''+a)
    a='        const int n=index.predict(lk.candidate,cap);'
    s=once(s,a,'''        index.pending68=0;
        int n=index.predict(lk.candidate,cap);
        if (!n && lk.cooldown==0 && !lk.shadow) n=index.fallback68(lk.candidate,cap);''')
    a='        lk.width=n;'
    return once(s,a,a+'\n        if (index.match==3) index.pending68=n;')

def install(src):
    key='tools/server/server-context.cpp'
    path=src/key
    data=path.read_bytes()
    s=dictionary(data.decode().replace('\r\n','\n'))
    a='                        lk.independent43=lk.copy42.limit=q4r_copy43::setting();'
    s=once(s,a,a+'''
                        slot.dict66.index.enabled68=!lk.shadow && q4r63::flag("Q4R_TEST68",true) &&
                            q4r63::flag("Q4R_TEST67",true) && q4r63::flag("Q4R_DICT68");''')
    a='                const auto & d=dict66.index;'
    s=once(s,a,a+'\n                if (d.enabled68) d.report68(int(task->id));')
    a='                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);'
    s=once(s,a,a+'''
                if (slot.dict66.index.pending68) {
                    const int seen68=!slot.spec_is_replay && slot.spec_sample.width32==int(n_draft) ? int(n_draft) : 0;
                    slot.dict66.index.settle68(seen68,int(accepted.size())-1);
                }''')
    a='                        --slot.lookup32.offers;'
    s=once(s,a,a+'\n                        slot.dict66.index.pending68=0;')
    a='            SLT_INF(*this,"Q4R_END55 gen='
    s=once(s,a,r'''            if (q4r63::trace() && q4r63::flag("Q4R_LOG68") && q4r63::flag("Q4R_TEST68",true)) {
                SLT_INF(*this,"Q4R_END68 req=%d prompt=%llu gen=%llu draft=%llu accepted=%llu pp_us=%lld tg_us=%lld restores=%llu replay=%d cancelled=%d truncated=%d media=%d cached=%llu\n",
                    int(task->id),(unsigned long long)stats.n_prompt_processed,(unsigned long long)stats.n_gen,
                    (unsigned long long)stats.n_draft_tokens,(unsigned long long)stats.n_draft_accepted,
                    (long long)(stats.t_prompt_ms()*1000.0+0.5),(long long)stats.t_gen_us(),
                    (unsigned long long)q4r_restore_count,int(spec_is_replay),int(cancelled55),int(truncated),
                    int(task->tokens.has_mtmd || prompt.tokens.has_mtmd || audio_stream),(unsigned long long)stats.n_prompt_cached);
            }
'''+a)
    b=(s.replace('\n','\r\n') if b'\r\n' in data else s).encode()
    path.write_bytes(b)
    return {key:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())}
