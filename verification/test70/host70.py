"""Install Test70 after the pinned Test69 server, preserving all other model paths."""
from pathlib import Path
import hashlib,json
import yield70
here=Path(__file__).resolve().parent

def transform(text,fixture=False):
    s=yield70.patch(text)
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('host70 anchor '+a[:85])
        s=s.replace(a,b)
    # Inspect the real tensor after the loader has resolved split GGUF files.
    # This project ships the same pinned llama runtime with both server builds.
    a='#include "../../src/llama-ext.h"'
    edit(a,a+'\n#include "../../src/llama-model.h"')
    a='// No sampling, cache mutation or speculative state is reachable through this object.'
    embed=r'''
static int q4r_emb70(const llama_model *m,int &kind) {
    if(!m || !m->tok_embd) return 1;
    const auto *t=m->tok_embd;
    kind=int(t->type);
    if(t->ne[0]!=3072 || t->ne[1]!=262144 || t->ne[2]!=1 || t->ne[3]!=1 ||
        t->ne[0]!=llama_model_n_embd(m) || t->ne[1]!=llama_vocab_n_tokens(llama_model_get_vocab(m))) return 2;
    if(kind<0 || kind>=GGML_TYPE_COUNT) return 3;
    const auto *traits=ggml_get_type_traits(t->type);
    if(!traits || !traits->type_size || traits->blck_size<=0 || t->ne[0]%traits->blck_size) return 3;
    if(t->type!=GGML_TYPE_F32 && t->type!=GGML_TYPE_F16 && t->type!=GGML_TYPE_BF16 &&
        !(traits->is_quantized && traits->to_float)) return 4;
    if(!t->buffer || !t->data || !ggml_is_contiguous(t) ||
       t->nb[1]!=ggml_row_size(t->type,t->ne[0])) return 5;
    return 0;
}
'''
    if fixture: embed=embed.replace('!=3072','!=128').replace('!=262144','!=272')
    edit(a,(here/'media70.inc').read_text()+embed+'\n'+a)
    a='    q4r_shadow69 jit69;'
    edit(a,'    q4r_media70 media70;\n'+a)
    a='        jit69={};'
    edit(a,'        media70={};\n'+a)
    a='                    const unsigned media66=input55 | media55.reused;\n                    auto & lk=slot.lookup32;'
    edit(a,a+'''
                    slot.media70.active=q4r63::flag("Q4R_MEDIA70") && q4r63::flag("Q4R_TEST70",true);
''')
    a='''                        slot.jit69.enabled=!lk.shadow && !media66 && q4r63::trace() &&
                            q4r63::flag("Q4R_TEST69",true) && q4r63::flag("Q4R_TEST68",true) &&
                            q4r63::flag("Q4R_EMBED69") && q4r63::flag("Q4R_JIT69");'''
    edit(a,a+'''
                        if (q4r63::flag("Q4R_OBSERVE70") && q4r63::flag("Q4R_TEST70",true)) {
                            int kind70=-1;
                            const int reason70=q4r_emb70(model_tgt,kind70);
                            slot.media70.supported=reason70==0;
                            slot.jit69.enabled=!lk.shadow && q4r63::trace() && slot.media70.supported &&
                                q4r63::flag("Q4R_TEST69",true) && q4r63::flag("Q4R_TEST68",true) &&
                                q4r63::flag("Q4R_EMBED69",true) && q4r63::flag("Q4R_JIT69",true) &&
                                (slot.media70.active || !media66);
                            if (q4r63::trace()) SLT_INF(slot,"Q4R_EMBED70 req=%d kind=%d reason=%d observer=%d header=%d\\n",
                                int(task.id),kind70,reason70,int(slot.jit69.enabled),int(q4r63::flag("Q4R_EMBED69")));
                        }''')
    a='                        const unsigned retained57=slot.prompt.tokens.media55(n_past);'
    edit(a,a+'''
                        if (slot.media70.active) {
                            auto &m70=slot.media70;
                            m70.bind(input_tokens,size_t(n_past),retained57);
                            if (slot.audio_stream || slot.truncated || !m70.observe()) slot.jit69.enabled=false;
                            if(q4r63::trace()) SLT_INF(slot,
                                "Q4R_MEDIA70 req=%d projector=%d input=%u reused=%u cached_rows=%zu new_rows=%zu last=%zu valid=%d observer=%d batch=%d ubatch=%d\\n",
                                int(slot.task->id),int(q4r_projector37),m70.mask,m70.prior,m70.prefix,m70.fresh,m70.last,
                                int(m70.ready),int(slot.jit69.enabled),int(n_batch),int(n_ubatch));
                        }''')
    a='int(task->tokens.has_mtmd || prompt.tokens.has_mtmd || audio_stream),(unsigned long long)stats.n_prompt_cached'
    edit(a,'''int(audio_stream || (media70.active && media70.ready ? media70.content() :
                        (task->tokens.has_mtmd || prompt.tokens.has_mtmd))),(unsigned long long)stats.n_prompt_cached''')
    a='''batch.size()==0 && slot.can_split() && !has_mtmd && !input_tokens.has_mtmd &&
                            !slot.prompt.tokens.has_mtmd && !slot.truncated'''
    edit(a,'''batch.size()==0 && slot.can_split() && !has_mtmd &&
                            (slot.media70.active ? slot.media70.tail(slot.prompt.tokens,size_t(batch_start)) :
                                (!input_tokens.has_mtmd && !slot.prompt.tokens.has_mtmd)) && !slot.truncated''')
    a='''slots.front().task && !slots.front().truncated && !slots.front().task->tokens.has_mtmd &&
            !slots.front().prompt.tokens.has_mtmd && !slots.front().audio_stream'''
    if s.count(a)!=2: raise ValueError('timing gates')
    s=s.replace(a,'''slots.front().task && !slots.front().truncated && !slots.front().audio_stream &&
            (slots.front().media70.active ? (slots.front().media70.ready &&
                (slots.front().media70.last==0 || (batch.view.size() &&
                 batch.view.tokens.front().pos[0]>=int64_t(slots.front().media70.last)))) :
                (!slots.front().task->tokens.has_mtmd && !slots.front().prompt.tokens.has_mtmd))''')
    a='obs69.task->tokens.has_mtmd || obs69.prompt.tokens.has_mtmd) obs69.jit69.cut();'
    edit(a,'''(obs69.media70.active ? !obs69.media70.observe() :
                        (obs69.task->tokens.has_mtmd || obs69.prompt.tokens.has_mtmd))) obs69.jit69.cut();''')
    a='''            std::fprintf(stderr,"Q4R_BLOCK64 req=%d'''
    edit(a,'''            if(s64.media70.active) std::fprintf(stderr,
                "Q4R_PP70 req=%d start=%d rows=%zu depth=%d full=%d output=%d wait_us=%lld after_us=%lld media_end=%zu\\n",
                int(s64.task->id),int(v64.front().pos[0]),size_t(batch.view.size()),int(v64.front().pos[0])/32768,
                int(batch.view.size()==2048 || batch.view.size()==4096),int(has_output),
                (long long)(checked64-guard64),(long long)(ggml_time_us()-checked64),s64.media70.last);
'''+a)
    return s

def install(src,fixture=False):
    k='tools/server/server-context.cpp'
    p=src/k
    b=p.read_bytes()
    if not fixture and hashlib.sha256(b).hexdigest()!=json.loads((here.parent/'test69/server.json').read_bytes())['server'][k]['sha256']:
        raise ValueError('Test69 server drift')
    s=transform(b.decode().replace('\r\n','\n'),fixture)
    b=(s.replace('\n','\r\n') if b'\r\n' in b else s).encode()
    p.write_bytes(b)
    return {k:dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())}
