    // Keep the existing clean-text block cache, packed experts and sampler.
    // The Flash branch tags the native F16 intermediate of the double cast.
    static const bool pool25=q4r_fresh::one(getenv("Q4R_EXPERIMENTAL_POOL25"));
    int family25=0;
    if (pool25 && !inp->kb_bid_rows && n_stream==1 && n_tps>=1 && n_tps<=4 && r==4) {
        if (inp->fresh_rows && il>=0 && il<=40) {
            family25=1;
        } else if (q4r_flash25::shape(hparams.n_layer(),hparams.n_embd,hparams.n_head(),hparams.n_head_kv(),
                    hparams.n_expert,hparams.n_expert_used(),idx_dim,n_idx_h,r,hparams.indexer_top_k) &&
                   q4r_flash25::decode(il,n_stream,ubatch.n_seqs_unq,n_tps,n_blocks,cparams.offload_kqv,
                                       qwen4exp_pos_scalar(ubatch),inp->kb_bid_rows!=nullptr)) {
            family25=q4r_flash25::family(model.layers);
        }
    }
