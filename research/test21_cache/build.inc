                if (q4r_rank_cache::enabled() && il<40 && n_tps==3 && qsa->tail_idxs &&
                    mctx_hyb->q4r_prepare(ubatch,n_blocks,qsa->active_only)) {
                    qsa->rank_full=mctx_hyb->get_mem()->q4r_plan.full;
                    auto input=[&](int64_t n){
                        auto * t=ggml_new_tensor_1d(ctx0,GGML_TYPE_I32,n);
                        ggml_set_input(t);
                        return t;
                    };
                    qsa->rank_rows=input(n_blocks);
                    if (!qsa->rank_full) {
                        qsa->rank_cells=input(4*q4r_rank_cache::Plan::width);
                        qsa->rank_pos=input(4*q4r_rank_cache::Plan::width);
                        qsa->rank_dst=input(q4r_rank_cache::Plan::width);
                    }
                } else {
                    qsa->fresh_rows = ggml_new_tensor_1d(ctx0, GGML_TYPE_I32, n_blocks);
                    ggml_set_input(qsa->fresh_rows);
                }
