"""Install D270 after the exact Test69 common/speculative.cpp generator."""
from pathlib import Path
import hashlib

here=Path(__file__).resolve().parent
pins={False:'2c0c21141be62da5ca99675793ed4fd4df776e5fce552b80f8362dd8ad105da3',
      True:'9c1a3bc46886c033acb8878c1dec1228aa37ad33c777b122b4df3fb9b699894d'}

def extend_row(s):
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('D270 row drift '+a[:65])
        s=s.replace(a,b)
    edit('size_t n,bool backend) {','size_t n,bool backend,bool tuned70=false,int vocab70=0) {')
    a=s.index('        // Only the original unretuned draft chain')
    b=s.index('        if (backend) {',a)
    s=s[:a]+'''        // A retuned chain is created only by spec_retune in this file:
        // [optional suppress list], top-k(10), temp-ext, dist. A unit
        // temperature leaves an empty operation in that exact position.
        const int len=llama_sampler_chain_n(sampler);
        const int extra70=tuned70 ? 1 : 0;
        why=chain;
        if ((len!=2+extra70 && len!=3+extra70) ||
                std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,len-1)),"dist") ||
                std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,len-2-extra70)),"top-k") ||
                (len==3+extra70 && std::strcmp(llama_sampler_name(llama_sampler_chain_get(sampler,0)),"logit-bias"))) return;
        if (tuned70) {
            const char * name=llama_sampler_name(llama_sampler_chain_get(sampler,len-2));
            if (std::strcmp(name,"temp-ext") && std::strcmp(name,"?temp-ext")) return;
        }
'''+s[b:]
    edit('            if (!ids) return;','''            if (!ids) return;
            if (vocab70>0) for (int j=0;j<10;++j) {
                if (ids[j]<0 || ids[j]>=vocab70) return;
                for (int k=0;k<j;++k) if (ids[j]==ids[k]) return;
            }''')
    edit('if (len!=2) return;', 'if (len!=2+extra70) return;')
    edit('''        // executed an exact top-k and has no bias, so only dist remains.
        llama_sampler_apply(route==raw ? llama_sampler_chain_get(sampler,1) : sampler,&candidates);''',
         '''        // executed an exact top-k and has no bias. Apply every remaining
        // operation in order, including temperature on a retuned draft.
        if (route==raw) {
            for (int j=1;j<llama_sampler_chain_n(sampler);++j)
                llama_sampler_apply(llama_sampler_chain_get(sampler,j),&candidates);
        } else {
            llama_sampler_apply(sampler,&candidates);
        }''')
    return s

def transform(s):
    def edit(a,b):
        nonlocal s
        if s.count(a)!=1: raise ValueError('D270 source drift '+a[:65])
        s=s.replace(a,b)
    a=s.index('namespace q4r_d269 {')
    b=s.index('struct common_speculative_impl_draft_mtp :',a)
    s=s[:a]+extend_row(s[a:b])+(here/'d270.inc').read_text(encoding='utf8')+'\n'+s[b:]
    edit('    int d269_mode=0;', '    int d269_mode=0;\n    q4r_d270::monitor d270;')
    edit('''                !this->params.probabilistic && this->params.n_max>=1 && this->params.n_max<=3 &&''',
         '''                this->params.n_max>=1 && this->params.n_max<=3 &&''')
    edit('d269_mode=q4r_d269::mode();','''d269_mode=this->params.probabilistic ? q4r_d270::mode() : q4r_d269::mode();''')
    a='        if (guard63r2) {\n            std::fprintf(stderr, "Q4R_MTP63R2 guard='
    edit(a,'''        if (this->params.probabilistic) d270.active=d269_mode;
        if (guard63r2 && std::getenv("Q4R_D270")) {
            std::fprintf(stderr,"Q4R_GATE70D active=%d probabilistic=%d backend=%d reason=%s\\n",
                d270.active,int(this->params.probabilistic),int(this->params.backend_sampling),
                !this->params.probabilistic ? "legacy" : !q4r_d270::mode() ? "profile" :
                !d270.active ? "model" : "ok");
        }
'''+a)
    for a in ('    ~common_speculative_impl_draft_mtp() override {','        paused63r2 = false;'):
        edit(a,a+'\n        d270.flush();')
    edit('                q4r_d269::row shortlist69;', '''                q4r_d269::row shortlist69;
                auto owner70=q4r_d270::other;''')
    edit('                    if (d269_mode && !even && smpls_cfg.empty() && dp69.sample && !dp69.result_q &&',
        '''                    if (d270.active) {
                        owner70=q4r_d270::select(dp69,even,!smpls_cfg.empty());
                        if (owner70!=q4r_d270::other) {
                            const int vocab70=llama_vocab_n_tokens(llama_model_get_vocab(llama_get_model(ctx_dft)));
                            shortlist69.prepare(smpl,ctx_dft,row,logits,count,backend,owner70==q4r_d270::retune,vocab70);
                        } else {
                            shortlist69.count=count;
                        }
                    } else if (d269_mode && !even && smpls_cfg.empty() && dp69.sample && !dp69.result_q &&''')
    edit('                    shortlist69.report(d269_mode,equal);','''                    if (d270.active) d270.report(owner70,shortlist69,equal);
                    else shortlist69.report(d269_mode,equal);''')
    draw='''                    id = common_sampler_spec_draw_q(proposal, sp.temp, sp.top_k, sp.top_p, sp.min_p, scale30, *sp.rng,
                            sp.q->emplace_back());'''
    edit(draw,'''                    if (d270.active==2 && owner70==q4r_d270::strix && shortlist69.route!=q4r_d269::full) {
                        auto rng70=*sp.rng;
                        std::vector<llama_token_data> q70;
                        const auto expected70=q4r_d270::verify_draw(shortlist69,sp,result,eligible30,scale30,rng70,q70);
                        id = common_sampler_spec_draw_q(proposal,sp.temp,sp.top_k,sp.top_p,sp.min_p,scale30,
                                *sp.rng,sp.q->emplace_back());
                        d270.drawn(owner70,shortlist69,true,id==expected70 && rng70==*sp.rng &&
                                q4r_d270::same(q70.data(),q70.size(),sp.q->back()));
                    } else {
                        id = common_sampler_spec_draw_q(proposal,sp.temp,sp.top_k,sp.top_p,sp.min_p,scale30,
                                *sp.rng,sp.q->emplace_back());
                        if (d270.active) d270.drawn(owner70,shortlist69,false,true);
                    }''')
    a='''                    dp.result_q->emplace_back(cur_p->data, cur_p->data + cur_p->size);
                }

                // strixllama: the caller's cap as well'''
    b=a.replace('                }\n\n','''                    if (d270.active && !dp.sample) {
                        const bool check70=d270.active==2 && owner70==q4r_d270::retune && shortlist69.route!=q4r_d269::full;
                        d270.drawn(owner70,shortlist69,check70,!check70 || (id==shortlist69.token &&
                            q4r_d270::same(shortlist69.candidates.data,shortlist69.candidates.size,dp.result_q->back())));
                    }
                }

''')
    edit(a,b)
    edit('                if (defer29) {\n                    h_row = llama_get_embeddings_nextn_ith',
         '''                if (defer29) {
                    if (d270.active && use69) d270.resume(owner70,shortlist69);
                    h_row = llama_get_embeddings_nextn_ith''')
    return s

def install(src,fixture=False):
    key='common/speculative.cpp'
    path=Path(src)/key
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pins[fixture]: raise ValueError('D270 expected Test69 common')
    data=transform(raw.decode('utf8')).encode('utf8')
    path.write_bytes(data)
    return {key:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())}
