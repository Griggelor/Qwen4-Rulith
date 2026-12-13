    if (inp->rank_rows) {
        auto * storage=mctx_hyb->get_kb(il);
        GGML_ASSERT(storage && storage->type==GGML_TYPE_F16 && storage->ne[1]>=n_blocks &&
                    std::find(inp->rank_keys.begin(),inp->rank_keys.end(),storage)==inp->rank_keys.end());
        inp->rank_keys.push_back(storage);
        auto * cache=ggml_view_2d(ctx0,storage,idx_dim,storage->ne[1],storage->nb[1],0);
        const auto count=inp->rank_full?n_blocks:inp->rank_dst->ne[0];
        auto * updated=build_block_keys(inp->rank_full?inp->blk_cells:inp->rank_cells,
                                       inp->rank_full?inp->blk_pos:inp->rank_pos,count);
        auto * scatter=ggml_set_rows(ctx0,cache,ggml_reshape_2d(ctx0,updated,idx_dim,count),
                                    inp->rank_full?inp->rank_rows:inp->rank_dst);
        ggml_build_forward_expand(gf,scatter);
        if (q4r_rank_cache::checking()) {
            auto * all=build_block_keys(inp->blk_cells,inp->blk_pos,n_blocks);
            auto * proof=ggml_cast(ctx0,all,GGML_TYPE_F16);
            ggml_set_output(proof);
            ggml_build_forward_expand(gf,proof);
            inp->rank_proof.push_back(proof);
        }
        // Explicit dependency on the current scatter, including on graph replay.
        pooled=ggml_get_rows(ctx0,scatter,inp->rank_rows);
        ggml_set_name(pooled,"q4r_qsa_gather_target");
        pooled=ggml_reshape_3d(ctx0,pooled,idx_dim,n_blocks,n_stream);
    } else if (kb && !inp->kb_full) {
