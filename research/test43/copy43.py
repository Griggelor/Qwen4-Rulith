"""Independent exact-copy budget over the immutable Test42 stage."""
from pathlib import Path

SERVER = 'tools/server/server-context.cpp'
SPEC = 'common/speculative.cpp'
CTX = 'src/llama-context.cpp'
EXT = 'src/llama-ext.h'
HEADER = 'common/copy43.h'


def stage(root: Path):
    root = Path(root)
    files = {f: (root/f).read_text(encoding="utf-8") for f in (CTX, EXT, SPEC, SERVER)}

    def edit(f, old, new):
        if files[f].count(old) != 1:
            raise ValueError(f'copy43 anchor drift in {f}: {old[:90]}')
        files[f] = files[f].replace(old, new)

    # Fit and real context construction must see the same reservations.
    edit(CTX, '#include "q4r33.h"', '#include "q4r33.h"\n#include "../common/copy43.h"')
    edit(CTX, '    cparams.n_rs_seq = params.n_rs_seq;', '''    cparams.n_rs_seq = params.n_rs_seq;
    unsigned copy_rows43 = 0;
    if (params.ctx_type == LLAMA_CONTEXT_TYPE_DEFAULT && !params.ctx_other &&
            cparams.n_seq_max == 1 && params.n_rs_seq && !params.embeddings &&
            q4r_copy43::setting() && (model.arch == LLM_ARCH_QWEN4EXP ||
            model.arch == LLM_ARCH_NEMOCHONK || model.arch == LLM_ARCH_MUSE_GLIMMER)) {
        const int vocab43 = llama_vocab_n_tokens(llama_model_get_vocab(&model));
        const auto id43 = q4r33::identify(model.arch == LLM_ARCH_NEMOCHONK ? "nemochonk" : "qwen4exp",
                llama_model_n_layer(&model), llama_model_n_embd(&model), llama_model_n_head(&model),
                llama_model_n_head_kv(&model), hparams.n_expert, hparams.n_expert_used_max(), vocab43);
        const bool muse43 = model.arch == LLM_ARCH_MUSE_GLIMMER && llama_model_n_layer(&model)==52 &&
                llama_model_n_embd(&model)==6656 && llama_model_n_head(&model)==32 &&
                llama_model_n_head_kv(&model)==2 && vocab43==202048 && q4r_copy43::active("Q4R_MUSE_CHAT39");
        const bool nano43 = id43==q4r33::nano && nano34::enabled() && q4r_copy43::active("Q4R_NANO_ROLLBACK");
        const bool flash43 = model.arch==LLM_ARCH_QWEN4EXP && id43==q4r33::flash && q4r_copy43::active("Q4R_FLASH_CHAT41");
        const unsigned family43 = muse43 || flash43 ? 7u : nano43 ? 5u : 0u;
        copy_rows43 = q4r_copy43::reserve(q4r_copy43::setting(),family43,params.n_rs_seq,
                params.n_batch,params.n_ubatch);
        if (flash43 || nano43) cparams.n_rs_seq = std::max(cparams.n_rs_seq,copy_rows43);
    }''')
    edit(CTX, '    // Initialize backend samplers here so they are part of the sampling graph', r'''    if (copy_rows43) {
        const unsigned rows43 = std::min({copy_rows43+1,cparams.n_batch,cparams.n_ubatch});
        cparams.n_outputs_max = std::max(cparams.n_outputs_max,rows43);
        cparams.n_outputs_max_per_seq = std::max(cparams.n_outputs_max_per_seq,rows43);
        LLAMA_LOG_INFO("Q4R_COPY43 stage=reserve model=%u outputs=%u rollback=%u\n",
                params.n_rs_seq,cparams.n_outputs_max_per_seq,cparams.n_rs_seq);
    }

    // Initialize backend samplers here so they are part of the sampling graph''')
    edit(EXT, '#include "llama.h"', '''#include "llama.h"

LLAMA_API uint32_t llama_copy43_outputs(const llama_context * ctx);''')
    anchor = 'uint32_t llama_n_rs_seq(const llama_context * ctx) {'
    edit(CTX, anchor, '''uint32_t llama_copy43_outputs(const llama_context * ctx) {
    const auto & cp = ctx->get_cparams();
    return std::min(cp.n_outputs_max, cp.n_outputs_max_per_seq);
}

''' + anchor)
    edit(SERVER, '#include "copy42.h"', '''#include "copy42.h"
#include "../../common/copy43.h"
#include "../../src/llama-ext.h"''')
    # Only early returns copying a verified history slice may exceed params.n_max.
    edit(SPEC, 'dp.n_max >= params.n_min && dp.n_max <= params.n_max && !dp.result_q &&',
         'dp.n_max >= params.n_min && params.n_max > 0 && !dp.result_q &&')
    edit(SPEC, 'sp.width32<=7 && sp.width32<=params.n_max && sp.width32==dp.n_max',
         'sp.width32<=7 && params.n_max>0 && sp.width32==dp.n_max')
    edit(SERVER, '    q4r42::state copy42;', '''    q4r42::state copy42;
    int independent43=0;''')
    anchor = '                    slot.checked42.active=slot.lookup32.copy42.limit && !slot.flash41.active;'
    edit(SERVER, anchor, '''                    slot.lookup32.independent43=q4r_copy43::setting();
                    if (slot.lookup32.independent43)
                        slot.lookup32.copy42.limit=std::min(slot.lookup32.copy42.limit,slot.lookup32.independent43);
''' + anchor)
    anchor = '            const int allowed=q4r42::capacity(slot.lookup32.copy42.limit, params_base.speculative.draft.n_max,'
    edit(SERVER, anchor, r'''            if (slot.lookup32.independent43) {
                if (slot.spec_is_replay || !slot.has_budget() || slots.size()!=1) return 0;
                const auto room43=std::min(llama_n_ctx_seq(ctx_tgt),llama_n_ctx_seq(ctx_dft));
                const auto used43=slot.prompt.tokens.size();
                if (room43<=2 || used43>=room43-2) return 0;
                const int outputs43=int(llama_copy43_outputs(ctx_tgt));
                const int allowed43=q4r_copy43::capacity(slot.lookup32.copy42.limit,params_base.speculative.draft.n_max,
                        common_speculative_n_max(spec.get()),runtime,table,std::min(remaining,int(room43-used43-2)),
                        std::min<int>(llama_n_batch(ctx_tgt),llama_n_batch(ctx_dft)),
                        std::min<int>(llama_n_ubatch(ctx_tgt),llama_n_ubatch(ctx_dft)),
                        context(ctx_tgt_seq_rm_type,ctx_tgt),context(ctx_dft_seq_rm_type,ctx_dft),
                        q4r_nano36_active?5:7,outputs43);
                if (allowed43>slot.lookup32.copy42.cap) {
                    slot.lookup32.copy42.cap=allowed43;
                    SLT_INF(slot,"Q4R_COPY43 stage=limit max=%d configured=%d initialized=%d runtime=%d table=%d outputs=%d cap=%d\n",
                            slot.lookup32.independent43,int(params_base.speculative.draft.n_max),
                            common_speculative_n_max(spec.get()),runtime,table,outputs43,allowed43);
                }
                return allowed43;
            }
''' + anchor)
    edit(SERVER, '''                    if (d_max >= 2) {
                        q4r_single_reset(slot, d_max);''', '''                    if (d_max >= 2) {
                        q4r_single_reset(slot, d_max);''') # anchor check
    anchor = '                        auto & lk=slot.lookup32;\n                        if(lk.enabled'
    edit(SERVER, anchor, '''                    }
                    if (d_max >= 2 || (d_max==1 && slot.lookup32.independent43 && slot.spec_sampling)) {
''' + anchor)
    edit(SERVER, '''                                n_draft_cap=n_draft_cap_sampled=width;''',
         '''                                q4r_single=true;
                                n_draft_cap=n_draft_cap_sampled=width;''')
    edit(SERVER, '                                    std::min(before42,copy_limit42(slot,runtime_cap,table_cap,remaining)) :',
         '''                                    std::min(base39.independent43 ? 7 : before42,copy_limit42(slot,runtime_cap,table_cap,remaining)) :''')
    edit(SERVER, '                const int64_t need = 1 + std::max<int64_t>(n_spec_max, (int64_t) slot.spec_draft.size());',
         '''                int64_t need = 1 + std::max<int64_t>(n_spec_max, (int64_t) slot.spec_draft.size());
                if (slot.lookup32.independent43 && !slot.spec_is_replay) {
                    const int extra43=q4r_muse36 ? copy_limit42(slot,user_cap,
                            slot.spec_sampling ? muse_table_sampled : muse_table_greedy,slot.get_n_draft_max()) :
                            slot.lookup32.width;
                    need=std::max<int64_t>(need,1+extra43);
                }''')
    edit(SERVER, '''            for (size_t i = 0; i < n_accepted && i < n_accepted_per_pos.size(); ++i) {''',
         '''            if (slot.lookup32.independent43 && n_accepted_per_pos.size()<n_draft)
                n_accepted_per_pos.resize(n_draft,0);
            for (size_t i = 0; i < n_accepted && i < n_accepted_per_pos.size(); ++i) {''')
    if (root/HEADER).exists():
        raise ValueError('copy43 header exists')
    files[HEADER] = Path(__file__).with_name('copy43.h').read_text(encoding='utf-8')
    for f, source in files.items():
        (root/f).write_bytes(source.encode('utf-8'))
    return list(files)
