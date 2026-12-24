"""Install a request-private, one-step projected kernel regression probe."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('host69 drift '+a[:65])
    return s.replace(a,b)

def transform(s,fixture=False):
    s=(here/'jit/kernel69.h').read_text()+'\n'+s
    a='    int32_t back67(int i) const {'
    s=once(s,a,'''    int list69(int *ids) const {
        // Only IDs already checked by the dictionary. No cross-request state.
        int n=0;
        for (uint32_t i=0;i<end && i<1024 && n<64;++i) {
            const int id=at(end-1-i).id;
            if (id>=0 && std::find(ids,ids+n,id)==ids+n) ids[n++]=id;
        }
        return n;
    }

'''+a)
    shadow=(here/'shadow69.inc').read_text()
    if fixture: shadow=once(shadow,'dim!=3072','dim!=128')
    a='struct q4r_rounds68 {'
    s=once(s,a,shadow+'\n'+a)
    s=once(s,'    q4r_rounds68 timings68;', '    q4r_shadow69 jit69;\n    q4r_rounds68 timings68;')
    s=once(s,'        timings68={};','        jit69={};\n        timings68={};')
    a='                timings68.report(int(task->id));'
    s=once(s,a,a+'\n                jit69.report(int(task->id));')
    a='                        slot.dict66.index.enabled68='
    s=once(s,a,'''                        slot.jit69.enabled=!lk.shadow && !media66 && q4r63::trace() &&
                            q4r63::flag("Q4R_TEST69",true) && q4r63::flag("Q4R_TEST68",true) &&
                            q4r63::flag("Q4R_EMBED69") && q4r63::flag("Q4R_JIT69");
'''+a)
    a='                const int limit=copy_limit42(slot,user_cap,n_draft_cap_sampled,slot.get_n_draft_max());'
    s=once(s,a,a+'''
                if (slot.jit69.running())
                    slot.jit69.begin(model_tgt,slot.dict66.index,int(slot.sampled),int(slot.prompt.tokens.pos_next()));''')
    a='\n        // TODO: avoid restoring the draft context and re-evaluating the drafted tokens when not needed [TAG_SPEC_AVOID_DRAFT_REEVAL]'
    s=once(s,a,'''        if (nano64 && split_dict66 && slots.size()==1 && slots.front().jit69.enabled) {
            auto & obs69=slots.front();
            if (obs69.spec_is_replay || obs69.truncated || obs69.state!=SLOT_STATE_GENERATING ||
                    obs69.audio_stream || !obs69.task || !obs69.dict66.on || obs69.repeat61_tainted ||
                    obs69.task->tokens.has_mtmd || obs69.prompt.tokens.has_mtmd) obs69.jit69.cut();
            else obs69.jit69.capture(ctx_tgt,batch,obs69.id,off,obs69.spec_draft);
        }

'''+a)
    a='                        slot.mix67.invalidate();\n                        slot.q4r_segment63.clear(); slot.bank64.cut();'
    s=once(s,a,'                        slot.jit69.cut();\n'+a)
    a='                if (slot.dict66.index.pending68) {'
    s=once(s,a,'''                if (slot.jit69.enabled && !slot.spec_is_replay)
                    slot.jit69.finish(model_tgt,slot.spec_draft,accepted);
'''+a)
    return s

def install(src,fixture=False):
    k='tools/server/server-context.cpp'
    p=src/k
    b=p.read_bytes()
    if not fixture and hashlib.sha256(b).hexdigest()!=json.loads((here.parent/'test68/server.json').read_bytes())['server'][k]['sha256']:
        raise ValueError('Test68 server drift')
    s=transform(b.decode().replace('\r\n','\n'),fixture)
    b=(s.replace('\n','\r\n') if b'\r\n' in b else s).encode()
    p.write_bytes(b)
    return {k:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())}
