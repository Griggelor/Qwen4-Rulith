void llama_memory_hybrid_idx::q4r_begin(const llama_ubatch & u) {
    bool ok=kb_dup && mem_idx && kb_map.size()==10 && kb_r==4 &&
        hparams_idx.n_layer()==40 && hparams_idx.n_expert==256 &&
        mem_idx->get_n_stream()==1 && u.n_tokens==3 && u.n_seqs_unq==1 &&
        u.seq_id && u.n_seq_id;
    for (uint32_t i=0;ok && i<u.n_tokens;i++)
        ok=u.n_seq_id[i]==1 && u.seq_id[i] && u.seq_id[i][0]==0;
    if (ok) {
        const auto & cells=mem_idx->get_cells(0);
        ok=cells.get_used()==cells.seq_cell_count(0);
        for (int s=1;ok && s<LLAMA_MAX_SEQ;s++) ok=cells.seq_pos_min(s)<0;
        for (const auto & item:kb_map) {
            const auto * t=item.second;
            if (!t || t->ne[0]!=128 || t->ne[1]<65536 || t->type!=GGML_TYPE_F16 ||
                !ggml_is_contiguous(t) || !t->buffer || ggml_backend_buffer_is_host(t->buffer)) ok=false;
        }
    }
    q4r_plan.begin(ok);
}

// Resolve the real ranked layout BEFORE deciding the graph shape. Use the same
// memory view and producer as the original input path, with no ordinary kb mapping.
bool llama_memory_hybrid_idx_context::q4r_prepare(const llama_ubatch & u,int64_t n,bool only) const {
    if (!mem || full_cache || !mem->q4r_plan.active || !get_idx() || !kb_pos_dup() ||
        u.n_tokens!=3 || n<8192 || n>65536 || get_idx()->get_kv_off()!=0) return false;
    auto & p=mem->q4r_plan;
    const auto kv=get_idx()->get_n_kv();
    if (p.prepared) return p.blocks==n && p.window==int(kv) && p.active_only==only;
    if (kv<4 || kv>262144) return false;
    ggml_context_ptr ctx(ggml_init({size_t(10*ggml_tensor_overhead()+4096),nullptr,true}));
    if (!ctx) return false;
    auto * idx=get_idx()->build_input_k_idxs(ctx.get(),u);
    auto * cell=ggml_new_tensor_2d(ctx.get(),GGML_TYPE_I32,kv,1);
    auto * members=ggml_new_tensor_2d(ctx.get(),GGML_TYPE_I32,4*n,1);
    auto * positions=ggml_new_tensor_1d(ctx.get(),GGML_TYPE_I32,4*n);
    auto * limits=ggml_new_tensor_1d(ctx.get(),GGML_TYPE_I32,n+3);
    auto * tail=ggml_new_tensor_3d(ctx.get(),GGML_TYPE_I32,3,3,1);
    ggml_backend_buffer_ptr buf(ggml_backend_alloc_ctx_tensors_from_buft(ctx.get(),ggml_backend_cpu_buffer_type()));
    if (!buf || idx->type!=GGML_TYPE_I64 || ggml_nelements(idx)!=3) return false;
    get_idx()->set_input_k_idxs(idx,&u);
    set_input_qsa_blocks(cell,members,positions,limits,tail,&u,4,nullptr,nullptr,only);
    p.cells.resize(4*n);p.pos.resize(4*n);p.bias.resize(n+3);p.active_only=only;
    auto copy=[](auto & v,const ggml_tensor * t) {
        GGML_ASSERT(t->data && v.size()*sizeof(v[0])==ggml_nbytes(t));
        std::memcpy(v.data(),t->data,ggml_nbytes(t));
    };
    copy(p.writes,idx);copy(p.cells,members);copy(p.pos,positions);copy(p.bias,limits);copy(p.tail,tail);
    if (!p.plan(int(n),int(kv))) {p.invalidate();return false;}
    // Our ordinal rows temporarily occupy storage normally addressed by residue.
    // Always force the ordinary layout to rebuild if it becomes eligible again.
    mem->q4r_stale_normal();
    return true;
}

void llama_memory_hybrid_idx::q4r_complete() const {
    auto & p=q4r_plan;
    GGML_ASSERT(p.active && p.prepared && p.submitted && p.keys.size()==10);
    const bool check=q4r_rank_cache::checking();
    if (check) {
        GGML_ASSERT(p.proof.size()==p.keys.size());
        const size_t size=size_t(p.blocks)*128*sizeof(uint16_t);
        std::vector<uint8_t> expected(size),actual(size);
        for (size_t i=0;i<p.keys.size();++i) {
            GGML_ASSERT(ggml_nbytes(p.proof[i])==size && ggml_nbytes(p.keys[i])>=size);
            ggml_backend_tensor_get(p.proof[i],expected.data(),0,size);
            ggml_backend_tensor_get(p.keys[i],actual.data(),0,size);
            if (std::memcmp(expected.data(),actual.data(),size)!=0) {
                GGML_ABORT("Q4R_RANK_CACHE_MISMATCH layer_index=%d blocks=%d",int(i),p.blocks);
            }
        }
    }
    const bool full=p.full;
    const int n=p.blocks,dirty=p.dirty;
    GGML_ASSERT(p.commit(true));
    static std::atomic<unsigned> samples[2]{};
    const auto count=1+samples[int(full)].fetch_add(1,std::memory_order_relaxed);
    if (count<=3 || count%64==0)
        LLAMA_LOG_INFO("Q4R_RANK_CACHE schema=1 role=target queries=3 layers=10 blocks=%d full=%d dirty=%d rebuilt=%d checked=%d count=%u\n",
                       n,int(full),dirty,full?n:8,int(check),count);
}
