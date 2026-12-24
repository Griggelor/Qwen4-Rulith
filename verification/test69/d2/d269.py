"""Install the private D2 draft path in the pinned Test68 common translation unit."""
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('D269 source drift '+a[:65])
    return s.replace(a,b)

def transform(s,fixture=False):
    a='struct common_speculative_impl_draft_mtp : public common_speculative_impl {'
    inc=(here/'d269.inc').read_text(encoding='utf-8')
    if fixture: inc=once(inc,'n!=262144','n<11')
    s=once(s,a,inc+'\n'+a+'\n    int d269_mode=0;')
    a='        if (guard63r2) {\n            std::fprintf(stderr, "Q4R_MTP63R2 guard='
    admission='''        if (guard63r2 && !chain_heads && llama_get_model(ctx_dft)!=llama_get_model(ctx_tgt) &&
                !this->params.probabilistic && this->params.n_max>=1 && this->params.n_max<=3 &&
                llama_model_n_layer_nextn(llama_get_model(ctx_tgt))==0 && n_embd==3072) {
            char type69[16]={}, target69[64]={};
            if (llama_model_meta_val_str(llama_get_model(ctx_tgt),"general.architecture",target69,sizeof(target69))>0 &&
                    !std::strcmp(target69,"nemochonk") &&
                    llama_vocab_n_tokens(llama_model_get_vocab(llama_get_model(ctx_tgt)))==262144 &&
                    llama_vocab_n_tokens(llama_model_get_vocab(llama_get_model(ctx_dft)))==262144 &&
                    llama_model_meta_val_str(llama_get_model(ctx_dft),"general.file_type",type69,sizeof(type69))==1 &&
                    !std::strcmp(type69,"7")) d269_mode=q4r_d269::mode();
        }
'''
    if fixture:
        admission=admission[:admission.index('            char type69')].replace('n_embd==3072','n_embd==128')+'''            d269_mode=q4r_d269::mode();
        }
'''
    s=once(s,a,admission+a)
    a='                if (guard63r2) {\n                    const int row = i_last[seq_id];'
    s=once(s,a,'''                q4r_d269::row shortlist69;
'''+a)
    a='                    const char * problem = logits ? invalid63r2(count, [logits](size_t k) { return logits[k]; }, false) : "missing";'
    s=once(s,a,'''                    const auto & dp69=dparams[seq_id];
                    if (d269_mode && !even && smpls_cfg.empty() && dp69.sample && !dp69.result_q &&
                            !dp69.sample->width32 && dp69.n_max>0 && dp69.n_max<=3) {
                        shortlist69.prepare(smpl,ctx_dft,row,logits,count,backend);
                    }
                    // Only a certified finite dense row has already passed this guard.
                    const char * problem = d269_mode==1 && shortlist69.route==q4r_d269::raw ? nullptr :
                        logits ? invalid63r2(count, [logits](size_t k) { return logits[k]; }, false) : "missing";''')
    a='                const llama_token id_sampled = common_sampler_sample(smpl, ctx_dft, i_last[seq_id], true);'
    s=once(s,a,'''                const bool use69=d269_mode==1 && shortlist69.route!=q4r_d269::full;
                if (use69) {
                    shortlist69.apply(common_sampler_get(smpl));
                } else if (d269_mode==2 && shortlist69.route!=q4r_d269::full) {
                    // A clone owns the diagnostic draw. Only the original sampler advances.
                    llama_sampler * replica=llama_sampler_clone(common_sampler_get(smpl));
                    GGML_ASSERT(replica);
                    shortlist69.apply(replica);
                    llama_sampler_free(replica);
                }
                const llama_token id_sampled = use69 ? shortlist69.token :
                    common_sampler_sample(smpl, ctx_dft, i_last[seq_id], true);''')
    a='                const bool defer29=nano34_head || q4r_defer_hrow'
    s=once(s,a,'                const bool defer29=use69 || nano34_head || q4r_defer_hrow')
    a='                const auto * cur_p = common_sampler_get_candidates(smpl, true);\n                if (guard63r2) {'
    s=once(s,a,'''                const auto * cur_p = use69 ? &shortlist69.candidates : common_sampler_get_candidates(smpl, true);
                if (d269_mode) {
                    const bool equal=d269_mode!=2 || shortlist69.route==q4r_d269::full || shortlist69.matches(cur_p,id_sampled);
                    shortlist69.report(d269_mode,equal);
                    GGML_ASSERT(equal && "D269 sampler mismatch");
                }
                if (guard63r2) {''')
    return s

def install(src,fixture=False):
    k='common/speculative.cpp'
    p=src/k
    raw=p.read_bytes()
    pin=json.loads((here.parents[1]/'test68/server.json').read_bytes())['server'][k]
    if hashlib.sha256(raw).hexdigest()!=pin['sha256']: raise ValueError('D269 expected exact Test68 common')
    result=transform(raw.decode().replace('\r\n','\n'),fixture)
    data=(result.replace('\n','\r\n') if b'\r\n' in raw else result).encode()
    p.write_bytes(data)
    return {k:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())}
