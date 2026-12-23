"""Apply the Nano target-output and cache isolation overlay to server-context.cpp.

The caller supplies the pinned source tree and installs health63r3.h separately.
All anchors are checked before the only file is written.
"""
from pathlib import Path


def apply(src: Path):
    path = Path(src) / 'tools/server/server-context.cpp'
    data = path.read_bytes()
    newline = b'\r\n' if b'\r\n' in data else b'\n'
    text = data.decode('utf-8').replace('\r\n', '\n')
    before = text

    def replace(old, new):
        nonlocal text
        count = text.count(old)
        if count != 1:
            raise ValueError(f'expected one server anchor, got {count}: {old[:120]!r}')
        text = text.replace(old, new, 1)

    replace('#include "q4r33.h"\n', '#include "q4r33.h"\n#include "health63r3.h"\n')
    replace('static strixllama_spec_timing g_spec_timing;\n', '''static strixllama_spec_timing g_spec_timing;

// Identify the loaded architecture directly: family profiles can be inactive.
static bool q4r_guard63_nano(const llama_model * model) {
    if (!model) return false;
    char arch[64] = {};
    const int len = llama_model_meta_val_str(model, "general.architecture", arch, sizeof(arch));
    return len > 0 && len < (int) sizeof(arch) && std::string(arch) == "nemochonk";
}
static bool q4r_guard63_finite(const float * p, int n) {
    return p && n > 0 && q4r_values63r3(p, n);
}
''')
    replace('''                    common_speculative * spec;
                    llama_context * ctx;
                    int64_t spec_us = 0;''', '''                    common_speculative * spec;
                    llama_context * ctx;
                    bool nano;
                    int64_t spec_us = 0;''')
    replace('''                } cb_data = { slot.spec, slot.ctx_tgt };''', '''                } cb_data = { slot.spec, slot.ctx_tgt, q4r_guard63_nano(llama_get_model(slot.ctx_tgt)) };''')
    replace('''                    const bool ok = common_speculative_process(data->spec, batch);''', '''                    if (data->nano && b->n_tokens>0) {
                        for (int i=0;i<b->n_tokens;++i) {
                            if (!q4r_values63r3(b->embd+size_t(i)*b->n_embd,b->n_embd)) {
                                SRV_ERR("Q4R_TARGET63R3 invalid projector row=%d pos=%d\\n", i, int(b->pos[i]));
                                return 1;
                            }
                        }
                    }
                    const bool healthy = !data->nano || !data->spec || !common_speculative_q4r_pure_mtp(data->spec) ||
                        q4r_hidden63r3(data->ctx, batch, "image");
                    if (!healthy) SRV_ERR("%s", "Q4R_TARGET63R3 invalid image hidden state\\n");
                    const bool ok = healthy && common_speculative_process(data->spec, batch) &&
                        (!data->nano || q4r_carry63r3(data->ctx,data->spec,batch,"image"));''')
    replace('''                            send_error(slot, "failed to process mtmd chunk", ERROR_TYPE_SERVER);
                            slot.release();
                            return; // the slot is done, skip it entirely''', '''                            send_error(slot, "failed to process mtmd chunk", ERROR_TYPE_SERVER);
                            // A failed image decode may have partially modified the recurrent state.
                            const bool nano_guard = q4r_guard63_nano(model_tgt);
                            if (nano_guard) { discard63r3(slot); }
                            slot.release();
                            if (nano_guard) {
                                batch.drop_slot(slot.id);
                                if (batch.slot_batched == &slot) {
                                    batch.slot_batched = batch.size() ? get_slot_by_id(batch.tokens[0].id_slot) : nullptr;
                                }
                            }
                            return; // the slot is done, skip it entirely''')
    replace('''            use_backend_sampling &= task.type != SERVER_TASK_TYPE_TTS;''', '''            use_backend_sampling &= task.type != SERVER_TASK_TYPE_TTS;
            // Raw target logits must be checked before any sampler runs.
            use_backend_sampling &= !q4r_guard63_nano(model_tgt);''')
    replace('''            if (const char * dir = getenv("STRIX_PROMPT_CACHE_DIR"); dir && *dir) {''', '''            // Existing disk entries have no R3 health stamp. Keep RAM caching, but do
            // not read or overwrite a possibly tainted older persistent cache.
            if (const char * dir = getenv("STRIX_PROMPT_CACHE_DIR"); dir && *dir && !q4r_guard63_nano(model_tgt)) {''')
    replace('''        if (disk52_tried) return;
        disk52_tried = true;''', '''        if (disk52_tried) return;
        disk52_tried = true;
        if (q4r_guard63_nano(model_tgt)) return;''')
    replace('''        return disk52 && disk52->healthy() && slot.task && slot.task->type == SERVER_TASK_TYPE_COMPLETION &&''', '''        return !q4r_guard63_nano(model_tgt) && disk52 && disk52->healthy() && slot.task && slot.task->type == SERVER_TASK_TYPE_COMPLETION &&''')
    # Keep the existing serialized payload intact. Only Nano adds a version
    # marker and a byte count after the checkpoint and draft records.
    replace('''                    const double t_save_ms = (t_end - t_start) / 1000.0;''',r'''                    const double t_save_ms = (t_end - t_start) / 1000.0;
                    size_t stamp63=0;
                    if (q4r_guard63_nano(model_tgt)) {
                        const uint64_t footer[2]={0x5134523633523301ULL,uint64_t(nwrite+nwrite_ckpt+nwrite_dft)};
                        std::ofstream out(std::filesystem::u8path(filepath), std::ios::binary | std::ios::app);
                        out.write(reinterpret_cast<const char *>(footer),sizeof(footer));
                        out.close();
                        if (!out) {
                            send_error(task,"Incomplete Nano slot footer",ERROR_TYPE_SERVER);
                            break;
                        }
                        stamp63=sizeof(footer);
                        SRV_INF("%s","Q4R_CACHE63R3 saved=1 format=1\n");
                    }''')
    replace('res->n_bytes  = nwrite + nwrite_ckpt + nwrite_dft;', 'res->n_bytes  = nwrite + nwrite_ckpt + nwrite_dft + stamp63;')
    replace('''                    size_t nread = 0;
                    try {
                        size_t n_packed = 0;''', r'''                    size_t stamp63=0;
                    uint64_t body63=0;
                    if (q4r_guard63_nano(model_tgt)) {
                        uint64_t footer[2]={};
                        std::ifstream in(std::filesystem::u8path(filepath), std::ios::binary | std::ios::ate);
                        const std::streamoff length=in.tellg();
                        if (length>std::streamoff(sizeof(footer))) {
                            in.seekg(-std::streamoff(sizeof(footer)),std::ios::end);
                            in.read(reinterpret_cast<char *>(footer),sizeof(footer));
                        }
                        if (!in || footer[0]!=0x5134523633523301ULL ||
                                footer[1]!=uint64_t(std::streamoff(length))-sizeof(footer)) {
                            SRV_WRN("%s", "Q4R_CACHE63R3 restore=blocked reason=unverified_format\n");
                            send_error(task,"Nano slot requires a complete R3 snapshot",ERROR_TYPE_INVALID_REQUEST);
                            break;
                        }
                        stamp63=sizeof(footer);
                        body63=footer[1];
                    }
                    size_t nread = 0;
                    try {
                        size_t n_packed = 0;''')
    replace('''                    const double t_restore_ms = (t_end - t_start) / 1000.0;''',r'''                    const double t_restore_ms = (t_end - t_start) / 1000.0;
                    if (stamp63 && nread+nread_ckpt+nread_dft!=body63) {
                        slot->prompt_clear();
                        common_speculative_set_state(spec.get(),slot->id,{});
                        send_error(task,"Incomplete Nano snapshot payload",ERROR_TYPE_INVALID_REQUEST);
                        break;
                    }
                    if (stamp63) SRV_INF("%s","Q4R_CACHE63R3 restored=1 format=1\n");''')
    replace('res->n_bytes  = nread + nread_ckpt + nread_dft;', 'res->n_bytes  = nread + nread_ckpt + nread_dft + stamp63;')
    replace('''                    std::vector<char> packed;
                    try {
                        packed = slot->prompt.tokens.serialize();''','''                    if (q4r_guard63_nano(model_tgt) && slot->prompt.n_tokens()==0) {
                        send_error(task,"No healthy Nano state to save",ERROR_TYPE_INVALID_REQUEST);
                        break;
                    }
                    std::vector<char> packed;
                    try {
                        packed = slot->prompt.tokens.serialize();''')
    replace('''    void sample_regenerated(server_slot & slot, const std::vector<float> & logits) {
        slot.stats.n_gen = 0;''', '''    void sample_regenerated(server_slot & slot, const std::vector<float> & logits) {
        if (q4r_guard63_nano(model_tgt) && ((int) logits.size() != llama_vocab_n_tokens(llama_model_get_vocab(model_tgt)) ||
                !q4r_guard63_finite(logits.data(), (int) logits.size()))) {
            SRV_ERR("%s", "Q4R_TARGET63R3 invalid checkpoint logits\\n");
            throw std::runtime_error("invalid target checkpoint logits");
        }
        slot.stats.n_gen = 0;''')
    replace('''            metrics_post_decode(off, batch.view.size(), has_output);
        }

        // TODO: avoid restoring the draft context and re-evaluating the drafted tokens when not needed [TAG_SPEC_AVOID_DRAFT_REEVAL]''', '''            metrics_post_decode(off, batch.view.size(), has_output);
        }

        // Validate every target output before any speculative verifier or sampler
        // can consume it. Batch indices here are relative to the rendered view.
        if (q4r_guard63_nano(model_tgt)) {
            if (spec && common_speculative_q4r_pure_mtp(spec.get()) &&
                    !q4r_hidden63r3(ctx_tgt, batch.view, "text")) {
                SRV_ERR("%s", "Q4R_TARGET63R3 invalid hidden state\\n");
                throw std::runtime_error("invalid target hidden state");
            }
            const int n_vocab = llama_vocab_n_tokens(llama_model_get_vocab(model_tgt));
            for (int i = 0; i < (int) batch.view.size(); ++i) {
                const auto & item = batch.tokens[off + i];
                if (!item.output) continue;
                server_slot * owner = get_slot_by_id(item.id_slot);
                if (!owner || !owner->task || owner->need_embd()) continue;
                if (!q4r_guard63_finite(llama_get_logits_ith(ctx_tgt, i), n_vocab)) {
                    SRV_ERR("Q4R_TARGET63R3 invalid logits slot=%d row=%d\\n", item.id_slot, i);
                    throw std::runtime_error("invalid target logits");
                }
            }

        }

        // TODO: avoid restoring the draft context and re-evaluating the drafted tokens when not needed [TAG_SPEC_AVOID_DRAFT_REEVAL]''')
    replace('''                ok = common_speculative_process(spec.get(), batch.view);''','''                ok = common_speculative_process(spec.get(), batch.view);
                if (ok && batch.view.size()>4 && slots.size()==1 && q4r_guard63_nano(model_tgt)) {
                    ok = q4r_carry63r3(ctx_tgt,spec.get(),batch.view,"text");
                }''')
    # Clear before release, so callbacks and subsequent request handling cannot
    # retain or serialize any state reached by a failed batch.
    replace('''                send_error(slot, reason, ERROR_TYPE_SERVER);
                slot.release();
                slot.prompt_clear();''', '''                send_error(slot, reason, ERROR_TYPE_SERVER);
                const bool guarded = q4r_guard63_nano(model_tgt);
                if (guarded) {
                    discard63r3(slot);
                }
                slot.release();
                if (!guarded) slot.prompt_clear();''')
    replace('''        send_error(slot, std::string("got exception: ") + what, ERROR_TYPE_SERVER);
        slot.release();''', '''        send_error(slot, std::string("got exception: ") + what, ERROR_TYPE_SERVER);
        if (q4r_guard63_nano(model_tgt)) { discard63r3(slot); }
        slot.release();''')
    replace('''    void abort_all_slots(const std::string & reason) {''', r'''    void discard63r3(server_slot & slot) {
        // Removing the sequence only releases ownership. Stale NaNs can
        // survive zero-weight reads from unowned KV or recurrent cells.
        slot.prompt_clear();
        common_speculative_set_state(spec.get(),slot.id,{});
        const bool scrub = slots.size()==1;
        if (scrub) {
            for (auto * ctx : {slot.ctx_tgt,slot.ctx_dft}) {
                if (!ctx) continue;
                llama_synchronize(ctx);
                if (auto mem = llama_get_memory(ctx)) llama_memory_clear(mem,true);
            }
        }
        SRV_ERR("Q4R_CACHE63R3 slot=%d discarded=1 before_release=1 buffers_cleared=%d\n",slot.id,int(scrub));
    }

    void abort_all_slots(const std::string & reason) {''')
    if text == before:
        raise ValueError('server overlay did not change source')
    path.write_bytes(text.replace('\n', newline.decode()).encode('utf-8'))
    return {'path': 'tools/server/server-context.cpp'}
