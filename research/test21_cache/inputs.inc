        if (rank_rows) {
            auto & p=mctx->get_mem()->q4r_plan;
            GGML_ASSERT(p.active && p.prepared && !p.submitted && p.full==rank_full &&
                p.blocks==rank_rows->ne[0] && rank_keys.size()==10 &&
                k_idxs->type==GGML_TYPE_I64 && ggml_nbytes(k_idxs)==sizeof(int64_t)*3 &&
                ggml_backend_buffer_is_host(k_idxs->buffer) &&
                std::memcmp(k_idxs->data,p.writes.data(),sizeof(int64_t)*3)==0);
            auto put=[](ggml_tensor * t,const auto & v) {
                GGML_ASSERT(t && t->data && ggml_nbytes(t)==v.size()*sizeof(v[0]));
                ggml_backend_tensor_set(t,v.data(),0,ggml_nbytes(t));
            };
            put(bias,p.bias);put(tail_idxs,p.tail);put(rank_rows,p.rows);
            if (rank_full || q4r_rank_cache::checking()) {
                put(blk_cells,p.cells);put(blk_pos,p.pos);
            }
            if (!rank_full) {
                put(rank_cells,p.dc);put(rank_pos,p.dp);put(rank_dst,p.dest);
            }
            p.keys=rank_keys; p.proof=rank_proof; p.submitted=true;
            return;
        }
