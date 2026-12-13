// Called only for the isolated sampled MTP experiment. Copy newest first.
// Do not use prompt token storage, which may contain image placeholders.
void q4r_presence_snapshot(const common_sampler * smpl, const llama_model * model,
                           std::vector<llama_token> & recent) {
    recent.clear();
    if (!smpl || !model || smpl->prev.size()<64) return;
    const auto & p=smpl->params;
    if (p.penalty_present!=1.5f || p.penalty_last_n!=64 || p.penalty_repeat!=1.0f ||
        p.penalty_freq!=0.0f || p.temp<=0 || p.top_k!=20 || p.dry_multiplier!=0 ||
        p.mirostat!=0 || p.backend_sampling) return;
    bool penalty=false;
    for (int i=0;i<llama_sampler_chain_n(smpl->chain);++i) {
        const char * op=llama_sampler_name(llama_sampler_chain_get(smpl->chain,i));
        if (std::strcmp(op,"top-k")==0) break;
        if (std::strcmp(op,"penalties")==0) penalty=true;
    }
    if (!penalty) return;
    auto eq=[model](const char * k,const char * s){
        char b[32]={};
        return llama_model_meta_val_str(model,k,b,sizeof(b))==int(std::strlen(s)) && std::strcmp(b,s)==0;
    };
    if (!eq("general.architecture","qwen4exp") || !eq("general.file_type","7") ||
        !eq("qwen4exp.block_count","41") || !eq("qwen4exp.expert_count","256") ||
        !eq("qwen4exp.nextn_predict_layers","1")) return;
    for (int i=0;i<64;++i) recent.push_back(smpl->prev.rat(i));
}
