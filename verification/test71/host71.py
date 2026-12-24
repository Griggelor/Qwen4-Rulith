"""Request-local Test71 extensions on the pinned server. No new sampling API."""
from pathlib import Path
import hashlib,json
import copy71,rank71
here=Path(__file__).resolve().parent

def transform(s,fixture=False):
    s=copy71.transform(s,fixture)
    def after(a,b,before=False):
        nonlocal s
        if s.count(a)!=1: raise ValueError('host71 drift '+a)
        s=s.replace(a,b+a if before else a+b)
    # First additional in-batch transition: use the target row AFTER one
    # accepted token. Never feed an unverified token back as a positive.
    after('struct q4r_shadow69 {','''
    bool pair71=false;
    int extra71=0,possible71=0;''')
    a='            // Only the first diverging proposal has a confirmed left context.'
    after(a,'''            if (pair71 && keep>0 && captured>=2) {
                const int t=answer[0];
                const auto *v=llama_model_get_vocab(m);
                if (t>=0 && t<llama_vocab_n_tokens(v) && !llama_vocab_is_eog(v,t) &&
                    !(llama_vocab_get_attr(v,t)&(LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_UNUSED |
                                     LLAMA_TOKEN_ATTR_USER_DEFINED | LLAMA_TOKEN_ATTR_UNKNOWN))) {
                    ++possible71;
                    if (!embedding(m,t)) {abort_code=3;return;}
                    if (!fit.add(states.data(),emb.data(),values.data()+n,true)) {abort_code=4;return;}
                    ++extra71;
                }
            }
''',True)
    after('            req,n,steps,added,rejected,miss,tests,covered,hit,base,both,only,(long long)us,abort_code);',r'''
        if (enabled && pair71) std::fprintf(stderr,
            "Q4R_PAIR71 req=%d rounds=%d eligible=%d added=%d fitted=%d budget=%d stop=%d\n",
            req,steps,possible71,extra71,int(fit.ready()),int(us>=35000),abort_code);''')
    a='                        slot.dict66.index.enabled68=!lk.shadow && q4r63::flag("Q4R_TEST68",true) &&'
    after(a,'''                        const bool trial71=q4r63::flag("Q4R_TEST71",true) && q4r63::flag("Q4R_TEST70",true);
                        slot.jit69.pair71=trial71 && slot.jit69.enabled && q4r63::flag("Q4R_PAIR71");
                        slot.timings68.track71=trial71 && q4r63::flag("Q4R_TRACK71");
''',True)
    # The enclosing decode already synchronizes its output. Record only complete
    # single-view rounds. A retry or partial view invalidates the breakdown.
    after('struct q4r_rounds68 {','''
    bool track71=false;
    int64_t call71=0,done71=0;
    int rows71=0;
    void reset71() { call71=done71=0; rows71=0; }''')
    after('        unsigned long long rounds=0,accepted=0,zero=0,full=0,us=0;','''
        unsigned long long bins71[6]{},mapped71=0,pre71=0,target71=0,post71=0;''')
    after('            slots.front().timings68.start=0;','\n            slots.front().timings68.reset71();')
    after('            ret = llama_process(ctx_tgt, LLAMA_PROCESS_TYPE_DECODE, batch.view.get());','''            auto *clock71=slots.size()==1 && slots.front().timings68.track71 &&
                slots.front().timings68.start>0 && slots.front().state==SLOT_STATE_GENERATING &&
                !slots.front().spec_is_replay ? &slots.front().timings68 : nullptr;
            if (clock71) {
                if (off || !has_output || clock71->rows71) clock71->rows71=-1;
                else {
                    clock71->rows71=int(batch.view.size());
                    clock71->call71=ggml_time_us();
                }
            }
''',True)
    after('            span63r6("target",target6,batch.view.size(),ret);','''            if (clock71 && !ret && has_output) clock71->done71=ggml_time_us();
''',True)
    after('        m.full+=(kept==width);\n        m.us+=now-begin;','''
        if (track71) {
            ++m.bins71[kept];
            if (rows71==width+1 && begin<=call71 && call71<=done71 && done71<=now) {
                ++m.mapped71;
                m.pre71+=call71-begin;
                m.target71+=done71-call71;
                m.post71+=now-done71;
            }
        }''')
    after('                req,names[r],w,m.rounds,m.accepted,m.zero,m.full,m.us);',r'''
            if (track71 && m.rounds) std::fprintf(stderr,
                "Q4R_TRACK71 req=%d route=%s width=%d rounds=%llu mapped=%llu pre_us=%llu target_us=%llu post_us=%llu n0=%llu n1=%llu n2=%llu n3=%llu n4=%llu n5=%llu\n",
                req,names[r],w,m.rounds,m.mapped71,m.pre71,m.target71,m.post71,
                m.bins71[0],m.bins71[1],m.bins71[2],m.bins71[3],m.bins71[4],m.bins71[5]);''')
    return s

def install(src,fixture=False):
    pins=json.loads((here.parent/'test70/server.json').read_bytes())['server']
    records={}
    for k,fn in [('tools/server/server-context.cpp',transform),('common/speculative.cpp',rank71.transform)]:
        path=src/k
        data=path.read_bytes()
        if not fixture and pins[k]!=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()):
            raise ValueError('Test70 server drift '+k)
        s=fn(data.decode().replace('\r\n','\n'),fixture)
        data=(s.replace('\n','\r\n') if b'\r\n' in data else s).encode()
        path.write_bytes(data)
        records[k]=dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
    return records
