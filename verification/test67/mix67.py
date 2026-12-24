"""Inject Test67 mixed tails into the attested Test66 server and R2 common sources."""
from pathlib import Path
import hashlib

here=Path(__file__).resolve().parent


def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError('mix67 source anchor '+a[:90])
    return s.replace(a,b)


def header(name):
    return (here/name).read_text(encoding='utf-8').replace('#pragma once','')+'\n'


def dictionary(s):
    # Reuse the bounded Test66 search and all its tie breaks. In virtual mode
    # only the query is extended. Never append prefix tokens to the index.
    a=s.index('    int predict(int32_t * out, int limit) {')
    b=s.index('private:',a)
    old=s[a:b]
    body=old[old.index('        if (span < 4'):old.index('        ++hits;')]
    body=one(body,'if (span < 4','if (span67 < 4')
    body=one(body,'make_keys(keys)','make_keys(keys,extra,len)')
    body=one(body,'n < span &&','n < span67 &&')
    body=one(body,'at(end - n - 1).id','peek67(n,extra,len)')
    body=one(body,'match == span &&','match == span67 &&')
    body=body.replace('match','best_len').replace('++collisions','++skips')
    part=old[:old.index('        if (span < 4')]+'''        const int width=query67(nullptr,0,out,limit,match,collisions);
        if (!width) return 0;
'''+old[old.index('        ++hits;'):]
    part+='''    int32_t back67(int i) const {
        return i>=0 && i<span ? at(end-1-uint32_t(i)).id : -1;
    }

    int32_t peek67(int i,const int32_t * extra,int len) const {
        return i<len ? extra[len-1-i] : back67(i-len);
    }

    int query67(const int32_t * extra,int len,int32_t * out,int limit,
                int & best_len,uint64_t & skips) const {
        best_len=0;
        if (len<0 || len>2 || (len && !extra) || !out || limit<=0) return 0;
        for (int i=0;i<len;++i) if (extra[i]<0) return 0;
        const int span67=span+len>32 ? 32 : span+len;
'''+body+'''        return width;
    }

'''
    s=one(s,old,part)
    s=one(s,'int make_keys(uint32_t * keys) const {',
          'int make_keys(uint32_t * keys,const int32_t * extra=nullptr,int len=0) const {')
    s=one(s,'(4 << level) <= span;','(4 << level) <= span+len;')
    return one(s,'uint32_t(at(end - ++n).id)','uint32_t(peek67(n++,extra,len))')


def common(s):
    anchor='struct common_speculative_impl_draft_mtp : public common_speculative_impl {'
    s=one(s,anchor,header('mix67_draft.h')+anchor+'\n    q4r67_draft::hook mixed67;')
    a='                // Q4R_MIX63 shadow only: caller attests this response\'s text suffix'
    s=one(s,a,'''                // The selected prefix is sampled exactly once and owns its q.
                // On a miss continue with the normal MTP decoder and hidden row.
                // On a hit no later MTP row has been submitted. process() catches
                // the draft up from target verification as in pure Test66 lookup.
                if (mixed67.propose && guard63r2 && !paused63r2 &&
                        llama_get_model(ctx_dft)!=llama_get_model(params.ctx_tgt) &&
                        !even && seq_id==0 && dp.sample && dp.sample->q && !dp.result_q &&
                        !dp.sample->width32 && dp.seed==LLAMA_DEFAULT_SEED &&
                        dp.n_max>0 && params.n_min<=1 && params.n_max<=3) {
                    const auto * vocab67=llama_model_get_vocab(llama_get_model(params.ctx_tgt));
                    if (q4r67_draft::append(mixed67,result,*dp.sample->q,std::min(dp.n_max,params.n_max),
                            [&](int32_t t) {
                                return t>=0 && t<llama_vocab_n_tokens(vocab67) &&
                                    !llama_vocab_is_eog(vocab67,t) &&
                                    !(llama_vocab_get_attr(vocab67,t)&(LLAMA_TOKEN_ATTR_CONTROL |
                                      LLAMA_TOKEN_ATTR_UNKNOWN | LLAMA_TOKEN_ATTR_USER_DEFINED |
                                      LLAMA_TOKEN_ATTR_UNUSED));
                            })) {
                        drafting[seq_id]=false;
                        --n_drafting;
                        continue;
                    }
                }
'''+a)
    anchor='void common_speculative_draft(common_speculative * spec) {'
    return one(s,anchor,r'''// Q4R_MIX67 never leaves a callback or pointer in a checkpoint.
extern "C" void common_speculative_draft67(common_speculative * spec,void * user,
                                          q4r67_draft::continuation next) {
    if (!user || !next || !common_speculative_q4r_pure_mtp(spec) ||
            spec->dparams.size()!=1 || !spec->synth_probs.empty()) {
        common_speculative_draft(spec);
        return;
    }
    auto & impl=*static_cast<common_speculative_impl_draft_mtp *>(spec->impls.front().get());
    struct reset67 {
        q4r67_draft::hook & active;
        ~reset67() { active={}; }
    } scope67{impl.mixed67};
    GGML_ASSERT(!impl.mixed67.propose);
    impl.mixed67={user,next};
    common_speculative_draft(spec);
}

'''+anchor)


def server(s):
    s=dictionary(s)
    anchor='#include "speculative.h"'
    s=one(s,anchor,anchor+'''
extern "C" void common_speculative_draft67(common_speculative *,void *,
        int (*)(void *,const int32_t *,int,int32_t *,int));
''')
    anchor='struct server_slot {'
    s=one(s,anchor,header('mix67.h')+anchor)
    s=one(s,'    q4r66::request dict66;','    q4r67::state mix67;\n    q4r66::request dict66;')
    s=one(s,'        dict66={};','        mix67={};\n        dict66={};')
    anchor='                const auto & d=dict66.index;'
    s=one(s,anchor,'''                if (mix67.enabled || mix67.rounds) mix67.report(int(task->id));
'''+anchor)
    anchor='                        lk.independent43=lk.copy42.limit=q4r_copy43::setting();'
    s=one(s,anchor,anchor+r'''
                        auto & m=slot.mix67;
                        const char * after67=std::getenv("Q4R_MIX67_AFTER");
                        m.enabled=q4r63::flag("Q4R_TEST67",true) && q4r63::flag("Q4R_MIX67",true) &&
                            q4r63::flag("Q4R_NANO_MIX63",true) && !std::getenv("Q4R_NANO60_WIDTH") &&
                            (!after67 || !std::strcmp(after67,"1") || !std::strcmp(after67,"2"));
                        if (m.enabled) {
                            m.after=after67 ? after67[0]-'0' : 0;
                            m.shadow=lk.shadow || q4r63::flag("Q4R_MIX67_SHADOW");
                            m.recycle=q4r63::flag("Q4R_RECYCLE67",true);
                            m.rejected=m.recycle && q4r63::flag("Q4R_REJECTED67");
                            m.layout=q4r63::trace() && q4r63::flag("Q4R_LAYOUT67",true);
                            m.adaptive=slot.width_ok66 && spec_adapt_on() && q4r63::flag("Q4R_COST67");
                        }''')
    anchor='        slot.sampled = result.tok;'
    s=one(s,anchor,r'''        if (slot.mix67.enabled && slot.dict66.on && slot.lookup32.enabled && !slot.truncated) {
            const auto & h=slot.dict66.index;
            const char * raw=slot.mix67.layout && h.back67(0)>=0 ? llama_vocab_get_text(vocab,h.back67(0)) : nullptr;
            const bool layout67=raw && *raw && std::strspn(raw," \t\r\n-,.:;!?()[]{}<>*/|_#=~") == std::strlen(raw);
            slot.mix67.committed(h,layout67);
        }
'''+anchor)
    anchor='                SLT_WRN(slot, "slot context shift, n_keep = '
    s=one(s,anchor,'                slot.mix67.invalidate();\n'+anchor)
    anchor='            slots.front().lookup32.width=0;'
    s=one(s,anchor,'            slots.front().mix67.clear_round();\n'+anchor)
    anchor='                return slot.dict66.select(slot.lookup32,limit,[](){return ggml_time_us();});'
    s=one(s,anchor,'''                auto & m=slot.mix67;
                m.budget=limit;
                if (m.enabled) {
                    m.started=ggml_time_us();
                    m.context=q4r67::cost::band(slot.prompt.tokens.size());
                }
                const int direct=slot.dict66.select(slot.lookup32,limit,[](){return ggml_time_us();});
                if (direct>0 && direct<=5 && m.enabled && m.adaptive && !m.shadow) {
                    m.cls=slot.lookup32.cls;
                    if (!m.prices.use_direct(m.context,m.cls,direct,
                            std::min({n_draft_cap_sampled,req39,init39,slot.get_n_draft_max()}))) {
                        slot.lookup32.width=0;
                        slot.lookup32.muse_start39=0;
                        --slot.lookup32.offers;
                        ++slot.dict66.skipped;
                        return 0;
                    }
                    m.direct=direct;
                }
                return direct;''')
    anchor='                common_speculative_draft(spec.get());'
    s=one(s,anchor,r'''                auto & owner67=*drafting.front();
                auto & m67=owner67.mix67;
                // dp.n_max is a caller ceiling, sometimes the entire remaining response.
                // Match the native stop condition without changing that ceiling.
                const int raw67=common_speculative_get_draft_params(spec.get(),owner67.id).n_max;
                const int width67=m67.enabled ? std::min(raw67,common_speculative_n_max(spec.get())) : 0;
                if (m67.enabled && q4r63::trace() && !owner67.spec_sample.width32 && m67.probes[0]+m67.probes[1]==0) {
                    static std::atomic<unsigned> examples67{0};
                    if (examples67++<24) {
                        SLT_INF(owner67,"Q4R_BOUND67 raw=%d effective=%d room=%d paused=%d fit=%d anchor=%d\n",
                            raw67,width67,m67.budget,int(owner67.lookup32.cooldown),int(owner67.live30),
                            int(owner67.dict66.index.back67(0)==owner67.sampled));
                    }
                }
                if (m67.enabled && m67.budget>=width67 && width67>=1 && width67<=3 &&
                        !owner67.spec_is_replay && !owner67.live30 && !owner67.lookup32.cooldown &&
                        !owner67.spec_sample.width32 && !owner67.repeat61_tainted &&
                        !owner67.audio_stream && !owner67.truncated && !changed39 &&
                        slots.size()==1 && drafting.size()==1 && owner67.spec_sampling &&
                        owner67.dict66.on && owner67.lookup32.enabled && !owner67.rt45.enabled &&
                        owner67.dict66.index.back67(0)>=0 && owner67.dict66.index.back67(0)==owner67.sampled) {
                    m67.requested=width67;
                    common_speculative_draft67(spec.get(),&owner67,
                        +[](void * user,const int32_t * p,int n,int32_t * out,int room) -> int {
                            auto & active=*static_cast<server_slot *>(user);
                            return active.mix67.propose(active.dict66.index,p,n,out,room);
                        });
                    if (m67.prefix) {
                        GGML_ASSERT(int(owner67.spec_draft.size())==m67.prefix+m67.tail);
                        // Pure MTP tuning and pause statistics exclude mixed work.
                        spec_adapt.t_d=-1;
                        owner67.pause43_round=false;
                    }
                } else common_speculative_draft(spec.get());''')
    s=one(s,'!slot.rt45.copy() && !slot.spec_sample.width32 && !branch53.pending &&',
          '!slot.rt45.copy() && !slot.spec_sample.width32 && !slot.mix67.prefix && !branch53.pending &&')
    anchor='                        slot.q4r_segment63.clear(); slot.bank64.cut();'
    s=one(s,anchor,'                        slot.mix67.invalidate();\n'+anchor)
    anchor='                common_speculative_accept(spec.get(), slot.id, accepted.size() - 1);'
    s=one(s,anchor,anchor+r'''
                if (slot.mix67.direct && !slot.spec_is_replay && slot.mix67.direct==int(n_draft) &&
                        slot.spec_sample.width32==slot.mix67.direct && slot.mix67.enabled) {
                    auto & m=slot.mix67;
                    m.prices.direct[m.context][m.cls][m.direct].add(int(accepted.size())-1,ggml_time_us()-m.started);
                }
                if (slot.mix67.requested && !slot.spec_is_replay && slot.mix67.enabled) {
                    auto & m=slot.mix67;
                    const int keep67=int(accepted.size())-1;
                    const auto us=ggml_time_us()-m.started;
                    m.finish(int(n_draft),keep67,us);
                    if (m.prefix && q4r63::trace()) {
                        SLT_INF(slot,"Q4R_CHAIN67 req=%d round=%llu requested=%d prefix=%d tail=%d kept=%d origin=%d match=%d through_us=%lld\n",
                            int(slot.task->id),slot.round63+1,m.requested,m.prefix,m.tail,keep67,
                            m.source,m.match,(long long)us);
                    }
                    // Only the first actual rejected MTP candidate has a
                    // confirmed left context. Other abandoned IDs are ignored.
                    if (m.rejected && keep67>=0 && keep67<int(n_draft) &&
                            (!m.prefix || keep67<m.prefix)) {
                        bool valid67=true;
                        for (int i=0;i<=keep67;++i) {
                            const int t=slot.spec_draft[i];
                            if (t<0 || t>=llama_vocab_n_tokens(vocab) || llama_vocab_is_eog(vocab,t) ||
                                (llama_vocab_get_attr(vocab,t)&(LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_UNKNOWN |
                                  LLAMA_TOKEN_ATTR_USER_DEFINED | LLAMA_TOKEN_ATTR_UNUSED))) valid67=false;
                        }
                        if (valid67) m.candidates.add(slot.dict66.index,slot.spec_draft.data(),keep67,slot.spec_draft[keep67],false);
                    }
                }''')
    anchor='(slot.rt45.enabled ? slot.rt45.copy() : slot.chat37.active(slot.lookup32).width!=0) ? 2 : 1'
    s=one(s,anchor,'''(slot.rt45.enabled ? slot.rt45.copy() :
                        (slot.chat37.active(slot.lookup32).width!=0 || (slot.mix67.prefix && i>=size_t(slot.mix67.prefix)))) ? 2 : 1''')
    return s


def install(src):
    # This installer may run after independent PP overlays. The parent recipe
    # checks all original Test66 pins before it permits any transformation.
    outputs={}
    for path,fn in [('common/speculative.cpp',common),('tools/server/server-context.cpp',server)]:
        file=Path(src)/path
        data=file.read_bytes()
        s=fn(data.decode('utf-8').replace('\r\n','\n'))
        if b'\r\n' in data: s=s.replace('\n','\r\n')
        outputs[path]=s.encode('utf-8')
    for path,data in outputs.items():
        (Path(src)/path).write_bytes(data)
    return {path:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) for path,data in outputs.items()}
