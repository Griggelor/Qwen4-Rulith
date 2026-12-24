// No sampling, cache mutation or speculative state is reachable through this object.
// Inputs are the previous accepted NextN row and the new confirmed token.
// Targets are raw logits for one fixed set of recent text IDs, never filtered p/q.
struct q4r_shadow69 {
    q4rjit69::solver fit;
    std::vector<float> parent,emb,values,states;
    int ids[64]{},dim=0,n=0,steps=0,added=0,rejected=0,miss=0,abort_code=0;
    int tests=0,covered=0,hit=0,only=0,base=0,both=0;
    int next=-1,expected=-1,position=-1,token=-1,prediction=-1,captured=0;
    int64_t us=0;
    bool enabled=false,paired=false;
    bool running() const { return enabled && !abort_code && steps<48 && us<35000; }
    void cut() { next=expected=position=token=prediction=-1; captured=0; paired=false; }
    template<class Fn> void timed(Fn body) {
        const int64_t begin=ggml_time_us();
        try { body(); }
        catch (...) { abort_code=5; cut(); }
        us+=std::max<int64_t>(0,ggml_time_us()-begin);
    }
    bool embedding(const llama_model *m,llama_token id) {
        return llama_model_get_tok_embd_rows(m,&id,1,emb.data())==uint32_t(dim)
            && q4r_values63r3(emb.data(),dim);
    }
    void begin(const llama_model *m,const q4r66::dictionary &h,int t,int pos) {
        if (!running()) return;
        timed([&]{
            ++steps;
            if (h.back67(0)!=t || t<0 || pos<0 || pos>0x7ffffff0) { cut(); ++miss; return; }
            if (!dim) {
                dim=llama_model_n_embd(m);
                if (dim!=3072 || llama_model_n_embd_out(m)!=dim ||
                    uint64_t(llama_model_get_tok_embd(m,nullptr))!=uint64_t(dim)*llama_vocab_n_tokens(llama_model_get_vocab(m))) {
                    abort_code=1;return;
                }
                n=h.list69(ids);
                if (!n || !fit.init(dim,n)) {abort_code=2;return;}
                parent.resize(dim); emb.resize(dim);
                values.resize(6*n); states.resize(6*dim);
            }
            position=pos; token=t; prediction=-1; captured=0;
            paired=next==pos && expected==t;
            next=expected=-1;
            if (!paired) return;
            if (!embedding(m,t)) {abort_code=3;return;}
            if (fit.ready()) {
                double out[64]{};
                if (!fit.predict(parent.data(),emb.data(),out)) {abort_code=4;return;}
                prediction=ids[std::max_element(out,out+n)-out];
            }
        });
    }
    template<class Draft>
    void capture(llama_context *ctx,const server_batch &batch,int slot,int off,const Draft &draft) {
        if (!enabled || abort_code || position<0) return;
        timed([&]{
            const int rows=int(batch.view.size());
            if (off!=0 || rows<2 || rows>6 || size_t(rows)!=draft.size()+1 ||
                batch.tokens.size()!=size_t(rows)) { cut(); ++miss; return; }
            for (int i=0;i<rows;++i) {
                const auto &r=batch.tokens[i];
                if (r.id_slot!=slot || !r.output || r.i_embd>=0 || r.is_prompt ||
                    r.pos[0]!=position+i || r.token!=(i ? draft[i-1] : token)) { cut(); ++miss; return; }
            }
            const auto *hidden=llama_get_embeddings_nextn(ctx);
            if (!hidden || llama_get_embeddings_nextn_ith(ctx,rows-1)!=hidden+size_t(rows-1)*dim) {
                cut(); ++miss; return;
            }
            std::copy_n(hidden,rows*dim,states.data());
            for (int i=0;i<rows;++i) {
                const auto *raw=llama_get_logits_ith(ctx,i);
                if (!raw) { cut(); ++miss; return; }
                for (int j=0;j<n;++j) values[i*n+j]=raw[ids[j]];
            }
            captured=rows;
        });
    }
    template<class Draft,class Accepted>
    void finish(const llama_model *m,const Draft &draft,const Accepted &answer) {
        if (!enabled || abort_code || position<0) return;
        timed([&]{
            const int keep=int(answer.size())-1;
            if (!captured || size_t(captured)!=draft.size()+1 || keep<0 || keep>=captured ||
                !std::equal(answer.begin(),answer.end()-1,draft.begin())) { cut(); ++miss;return; }
            if (prediction>=0) {
                ++tests;
                const bool correct=prediction==answer[0], previous=draft[0]==answer[0];
                covered+=std::find(ids,ids+n,answer[0])!=ids+n;
                hit+=correct; base+=previous; both+=correct && previous; only+=correct && !previous;
            }
            if (paired) {
                if (!fit.add(parent.data(),emb.data(),values.data(),true)) {abort_code=4;return;}
                ++added;
            }
            // Only the first diverging proposal has a confirmed left context.
            // No rejected ID enters the chat dictionary or future prompt.
            if (keep+1<captured) {
                const int t=draft[keep];
                const auto *v=llama_model_get_vocab(m);
                if (t>=0 && t<llama_vocab_n_tokens(v) && !llama_vocab_is_eog(v,t) &&
                    !(llama_vocab_get_attr(v,t)&(LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_UNUSED |
                                     LLAMA_TOKEN_ATTR_USER_DEFINED | LLAMA_TOKEN_ATTR_UNKNOWN))) {
                    if (!embedding(m,t)) {abort_code=3;return;}
                    if (!fit.add(states.data()+keep*dim,emb.data(),values.data()+(keep+1)*n,false)) {
                        abort_code=4;return;
                    }
                    ++rejected;
                }
            }
            std::copy_n(states.data()+keep*dim,dim,parent.data());
            expected=answer.back(); next=position+keep+1; position=-1; captured=0;
        });
    }
    void report(int req) const {
        if (enabled) std::fprintf(stderr,
            "Q4R_JIT69 req=%d shadow=1 candidates=%d rounds=%d added=%d rejected=%d gaps=%d tested=%d covered=%d hits=%d existing=%d both=%d extra=%d us=%lld stop=%d\n",
            req,n,steps,added,rejected,miss,tests,covered,hit,base,both,only,(long long)us,abort_code);
    }
};
