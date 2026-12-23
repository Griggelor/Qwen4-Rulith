"""Instrument existing host fences and batch raw Nano logits checks without changing the model."""


def _one(s, old, new):
    if s.count(old) != 1:
        raise ValueError(f'perf66 source drift: {old[:80]}')
    return s.replace(old, new)


def apply_health(s: str) -> str:
    """Time the original blocking NextN getter. The image call keeps the default."""
    s = _one(s, 'const common_batch & batch,const char * phase) {',
             'const common_batch & batch,const char * phase,int64_t * nextn_us66=nullptr) {')
    get = '    const float * rows=llama_get_embeddings_nextn(ctx);'
    return _one(s, get, '''    const int64_t start66=nextn_us66 ? ggml_time_us() : 0;
''' + get + '''
    if (nextn_us66) *nextn_us66=ggml_time_us()-start66;''')


STATS = r'''struct q4r_perf66 {
    unsigned long long batches=0,rows=0,outputs=0,dense=0,saved_getters=0,no_output=0;
    long long guard_us=0,nextn_us=0,hidden_us=0,logits_us=0;
    void report(int req, const char * phase) const {
        if (!batches) return;
        std::fprintf(stderr,"Q4R_PERF66 req=%d phase=%s batches=%llu rows=%llu outputs=%llu guard_us=%lld nextn_us=%lld hidden_us=%lld logits_us=%lld other_us=%lld dense=%llu saved_getters=%llu no_output=%llu\n",
            req,phase,batches,rows,outputs,guard_us,nextn_us,hidden_us,logits_us,
            guard_us-nextn_us-hidden_us-logits_us,dense,saved_getters,no_output);
    }
};
'''

GUARD = r'''        const auto guard64=q4r64::enabled() ? tick63r6() : -1;
        const bool nano64=q4r_guard63_nano(model_tgt);
        const bool timed66=guard64>=0 && perf_on66;
        int64_t nextn66=0,hidden66=0,logits66=0;
        int outputs66=0,saved66=0;
        if (nano64) {
            const int64_t begin66=timed66 ? ggml_time_us() : 0;
            if (spec && common_speculative_q4r_pure_mtp(spec.get()) &&
                    !q4r_hidden63r3(ctx_tgt, batch.view, "text",timed66 ? &nextn66 : nullptr)) {
                SRV_ERR("%s", "Q4R_TARGET63R3 invalid hidden state\n");
                throw std::runtime_error("invalid target hidden state");
            }
            const int64_t after66=timed66 ? ggml_time_us() : 0;
            hidden66=after66-begin66-nextn66;
            // has_output was computed for this exact rendered view before decode.
            // Every hidden row above remains mandatory on pure MTP, including PP.
            if (has_output || !guard_fast66) {
                const int n_vocab=llama_vocab_n_tokens(llama_model_get_vocab(model_tgt));
                const int n66=int(batch.view.size());
                const float * base66=nullptr;
                // The pinned context reorders raw logits to batch order. Only
                // address a dense block after checking ownership, every output
                // flag and both bounds through the ordinary synchronized API.
                if (guard_fast66 && n66>=3 && n66<=4 && n_vocab>0 && slots.size()==1 &&
                        slots.front().state==SLOT_STATE_GENERATING && slots.front().task &&
                        slots.front().task->type==SERVER_TASK_TYPE_COMPLETION &&
                        !slots.front().task->params.sampling.backend_sampling &&
                        !slots.front().need_embd() && !slots.front().spec_is_replay) {
                    bool all66=true;
                    for (int i=0;i<n66;++i) {
                        const auto & t=batch.tokens[off+i];
                        all66=all66 && t.output && t.id_slot==slots.front().id;
                    }
                    if (all66) {
                        const float * first=llama_get_logits_ith(ctx_tgt,0);
                        const float * last=llama_get_logits_ith(ctx_tgt,n66-1);
                        if (first && last && uintptr_t(last)-uintptr_t(first)==size_t(n66-1)*n_vocab*sizeof(float)) {
                            base66=first;
                            saved66=n66-2;
                        }
                    }
                }
                for (int i=0;i<n66;++i) {
                    const auto & item=batch.tokens[off+i];
                    if (!item.output) continue;
                    if (!base66) {
                        server_slot * owner=get_slot_by_id(item.id_slot);
                        if (!owner || !owner->task || owner->need_embd()) continue;
                    }
                    const float * z=base66 ? base66+size_t(i)*n_vocab : llama_get_logits_ith(ctx_tgt,i);
                    if (!q4r_guard63_finite(z,n_vocab)) {
                        SRV_ERR("Q4R_TARGET63R3 invalid logits slot=%d row=%d\n", item.id_slot, i);
                        throw std::runtime_error("invalid target logits");
                    }
                    ++outputs66;
                }
            }
            if (timed66) logits66=ggml_time_us()-after66;
        }
        const auto checked64=guard64>=0 ? ggml_time_us() : -1;
        if (guard64>=0) slots.front().guard_us64+=checked64-guard64;
        if (timed66) {
            auto & p66=slots.front().perf66[slots.front().state==SLOT_STATE_GENERATING ? 1 : 0];
            ++p66.batches;
            p66.rows+=batch.view.size();
            p66.outputs+=outputs66;
            p66.guard_us+=checked64-guard64;
            p66.nextn_us+=nextn66;
            p66.hidden_us+=hidden66;
            p66.logits_us+=logits66;
            p66.dense+=saved66>0;
            p66.saved_getters+=saved66;
            p66.no_output+=!has_output;
        }
'''


def apply(s: str) -> str:
    if 'struct q4r_perf66' in s:
        raise ValueError('perf66 already applied')
    for anchor, before in [
        ('// Identify the loaded architecture directly:', STATS + '\n'),
        ('    long long guard_us64=', '    q4r_perf66 perf66[2];\n'),
        ('        guard_us64=clone_us64=', '        perf66[0]={}; perf66[1]={};\n'),
        ('            SLT_INF(*this,"Q4R_END55', '''            perf66[0].report(int(task->id),"pp");
            perf66[1].report(int(task->id),"tg");
'''),
        ('    bool split_fast64=false;', '    bool perf_on66=false,guard_fast66=false;\n'),
        ('        if (nano33 && q4r63::trace()) SRV_INF("Q4R_TEST64', '''        perf_on66=nano33 && q4r64::enabled() && q4r63::flag("Q4R_TEST66",true);
        guard_fast66=perf_on66 && split_fast64 && q4r63::flag("Q4R_GUARD_FAST66",true);
'''),
    ]:
        s = _one(s, anchor, before + anchor)
    start = s.index('        const auto guard64=q4r64::enabled() ? tick63r6() : -1;')
    end = s.index('\n', s.index('slots.front().guard_us64+=checked64-guard64;', start)) + 1
    old = s[start:end]
    if old.count('q4r_guard63_finite(') != 1 or old.count('q4r_hidden63r3(') != 1:
        raise ValueError('perf66 unexpected original guard')
    return _one(s, old, GUARD)
