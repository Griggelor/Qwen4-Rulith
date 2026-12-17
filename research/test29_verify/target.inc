// Native spec verification only. The prefix is deliberately allowlisted.
// Neither the native penalty apply nor top-k consumes random numbers.
static int q4r_target29(common_sampler * s,llama_context * ctx,int idx) {
    static const bool enabled=[]{
        auto on=[](const char * k,bool absent){
            const auto v=std::getenv(k);
            return v ? !std::strcmp(v,"1") : absent;
        };
        return on("Q4R_EXPERIMENTAL_AUTO26",false) && on("Q4R_PROFILE",true) &&
               on("Q4R_VERIFY29",true) && on("STRIX_FAST_SAMPLE",true) &&
               !std::getenv("STRIX_FAST_SAMPLE_CHECK");
    }();
    const auto & p=s->params;
    if(!enabled || p.top_k!=20 || p.penalty_last_n!=64 || p.penalty_repeat!=1.0f ||
       p.penalty_freq!=0 || p.penalty_present!=1.5f || p.backend_sampling ||
       p.mirostat!=0 || p.temp<=0 || s->grmr ||
       (s->rbudget && common_reasoning_budget_get_state(s->rbudget)==REASONING_BUDGET_FORCING)) return 0;
    auto model=llama_get_model(ctx);
    if(!model || llama_vocab_n_tokens(llama_model_get_vocab(model))!=q4r_verify29::vocab) return 0;
    const int d=llama_model_n_embd(model),l=llama_model_n_layer(model);
    if(!((d==2048 && l==40 && llama_model_n_head(model)==16) ||
         (d==2560 && l==48 && llama_model_n_head(model)==24)) || llama_model_n_head_kv(model)!=2) return 0;
    char arch[32]={};
    if(llama_model_meta_val_str(model,"general.architecture",arch,sizeof(arch))!=8 ||
       std::strcmp(arch,"qwen4exp")) return 0;
    int after=0;
    llama_sampler * penalties=nullptr;
    for(int i=0;i+1<llama_sampler_chain_n(s->chain);++i){
        auto op=llama_sampler_chain_get(s->chain,i);
        const char * name=llama_sampler_name(op);
        if(!std::strcmp(name,"top-k")){ after=i+1; break; }
        if(!std::strcmp(name,"penalties") && !penalties){ penalties=op;continue; }
        if(std::strcmp(name,"?dry") && std::strcmp(name,"?top-n-sigma")) return 0;
    }
    if(!after || !penalties || llama_get_sampled_probs_ith(ctx,idx) || llama_get_sampled_logits_ith(ctx,idx)) return 0;
    llama_token_data result[20];
    const auto row=llama_get_logits_ith(ctx,idx);
    auto apply=[&](llama_token_data * data,int n){
        llama_token_data_array cp{data,(size_t)n,-1,false};
        llama_sampler_apply(penalties,&cp);
    };
    static std::atomic<bool> disabled{false},reported{false};
    static std::atomic<int> checked{0};
    if(disabled.load() || !q4r_verify29::select(row,q4r_verify29::vocab,apply,result)) return 0;
    if(checked.load()<8) {
        s->set_logits(ctx,idx);
        for(int i=0;i<after;++i) llama_sampler_apply(llama_sampler_chain_get(s->chain,i),&s->cur_p);
        bool match=s->cur_p.size==20 && s->cur_p.sorted;
        for(int i=0;match && i<20;++i){
            const auto & a=s->cur_p.data[i];
            match=a.id==result[i].id && !std::memcmp(&a.logit,&result[i].logit,sizeof(float))
                   && !std::memcmp(&a.p,&result[i].p,sizeof(float));
        }
        if(!match) disabled.store(true);
        const int n=++checked;
        std::fprintf(stderr,"Q4R_VERIFY29_CHECK row=%d match=%d\n",n,int(match));
        return after; // use native output on every check, including a failure
    }
    if(!reported.exchange(true)) std::fprintf(stderr,"Q4R_VERIFY29_RUN k=20 vocab=248320\n");
    s->cur.assign(result,result+20);
    s->cur_p={s->cur.data(),20,-1,true};
    return after;
}
