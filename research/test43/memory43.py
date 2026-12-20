"""Bound Muse/Nano causal text batches and expose actual host allocation sizes."""
from pathlib import Path

CONTEXT = 'src/llama-context.cpp'
SERVER = 'tools/server/server-context.cpp'


def stage(root: Path):
    root = Path(root)
    edits = {
        CONTEXT: [
            ('''    cparams.n_ubatch = std::min(cparams.n_batch, params.n_ubatch == 0 ? params.n_batch : params.n_ubatch);
''', '''    cparams.n_ubatch = std::min(cparams.n_batch, params.n_ubatch == 0 ? params.n_batch : params.n_ubatch);

    // Test43: a server consumes long prompts in multiple logical batches.  Bound
    // both sizes: layer-input and nextn host buffers are sized by n_batch, not
    // n_ubatch, and the Muse five-tap path retains one row per input token.
    // Preserve non-causal, embedding and multi-sequence API contracts.
    if (cparams.causal_attn && !cparams.embeddings && cparams.n_seq_max == 1 &&
            (model.arch == LLM_ARCH_MUSE_GLIMMER || model.arch == LLM_ARCH_NEMOCHONK)) {
        const char * memory43 = std::getenv("Q4R_MEMORY43");
        const char * profile43 = std::getenv("Q4R_PROFILE");
        const bool active43 = !(memory43 && std::strcmp(memory43, "0") == 0) &&
                              !(profile43 && std::strcmp(profile43, "0") == 0);
        uint32_t limit43 = 2048;
        if (memory43 && *memory43) {
            char * end43 = nullptr;
            const long n43 = std::strtol(memory43, &end43, 10);
            if (end43 && *end43 == '\\0' && n43 >= 8 && n43 <= 2048) limit43 = (uint32_t) n43;
        }
        // Keep enough rows for the configured speculative rollback width.
        limit43 = std::max<uint32_t>(limit43, cparams.n_rs_seq + 1);
        const uint32_t requested_batch = cparams.n_batch;
        const uint32_t requested_ubatch = cparams.n_ubatch;
        if (active43) {
            cparams.n_batch = std::min(cparams.n_batch, limit43);
            cparams.n_ubatch = std::min(cparams.n_ubatch, cparams.n_batch);
        }
        LLAMA_LOG_INFO("Q4R_MEMORY43 model=%s active=%d limit=%u requested_batch=%u requested_ubatch=%u batch=%u ubatch=%u ctx=%u\\n",
                model.arch == LLM_ARCH_MUSE_GLIMMER ? "muse" : "nano", int(active43), limit43, requested_batch,
                requested_ubatch, cparams.n_batch, cparams.n_ubatch, cparams.n_ctx);
    }
'''),
            ('''        ggml_backend_buffer_clear(buf_output.get(), 0);
''', '''        ggml_backend_buffer_clear(buf_output.get(), 0);
        if (model.arch == LLM_ARCH_MUSE_GLIMMER || model.arch == LLM_ARCH_NEMOCHONK) {
            LLAMA_LOG_INFO("Q4R_MEMORY43_HOST batch=%u outputs=%lld layer_bytes=%llu nextn_bytes=%llu requested_bytes=%llu allocated_bytes=%llu\\n",
                    n_batch, (long long) n_outputs_max,
                    (unsigned long long) (embd_layer_inp_float_count * sizeof(float)),
                    (unsigned long long) ((nextn_lead + embd_nextn.size) * sizeof(float)),
                    (unsigned long long) new_size,
                    (unsigned long long) ggml_backend_buffer_get_size(buf_output.get()));
        }
'''),
        ],
        SERVER: [
            ('''        vocab = llama_model_get_vocab(model_tgt);
        char arch36[32]{};''', '''        // Keep subsequent draft-context setup and server-side limits in sync
        // with the effective target context, including a resumed server.
        char memory43_arch[32]{};
        llama_model_meta_val_str(model_tgt, "general.architecture", memory43_arch, sizeof(memory43_arch));
        if (std::strcmp(memory43_arch, "muse-glimmer") == 0 ||
                std::strcmp(memory43_arch, "nemochonk") == 0) {
            params_base.n_batch = (int32_t) llama_n_batch(ctx_tgt);
            params_base.n_ubatch = (int32_t) llama_n_ubatch(ctx_tgt);
            const bool memory43_on = q4r_env_state("Q4R_PROFILE") != 0 &&
                                     q4r_env_state("Q4R_MEMORY43") != 0;
            if (memory43_on && params_base.n_parallel == 1 && !params_base.embedding &&
                    params_base.speculative.draft.n_ubatch > 2048) {
                params_base.speculative.draft.n_ubatch = 2048;
            }
            SRV_INF("Q4R_MEMORY43_SERVER batch=%d ubatch=%d draft_ubatch=%d\\n",
                    params_base.n_batch, params_base.n_ubatch, params_base.speculative.draft.n_ubatch);
        }
        vocab = llama_model_get_vocab(model_tgt);
        char arch36[32]{};'''),
        ],
    }
    updated = {}
    for name, changes in edits.items():
        source = (root / name).read_text(encoding='utf-8')
        if 'Q4R_MEMORY43' in source:
            raise ValueError(f'Test43 memory already staged: {name}')
        for old, new in changes:
            if source.count(old) != 1:
                raise ValueError(f'Test43 memory anchor drift in {name}: {old[:80]!r}')
            source = source.replace(old, new, 1)
        updated[name] = source
    for name, source in updated.items():
        (root / name).write_text(source, encoding='utf-8', newline='')
    return list(updated)
