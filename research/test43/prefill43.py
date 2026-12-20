"""Stage Muse DFlash prefill diagnostics and byte-identical row-major gather."""
from pathlib import Path

CONTEXT = Path('src/llama-context.cpp')
SPEC = Path('common/speculative.cpp')


def once(s, old, new):
    n = s.count(old)
    if n != 1:
        raise ValueError(f'prefill43 anchor count={n}: {old[:100]!r}')
    return s.replace(old, new, 1)


def stage(root: Path) -> list[str]:
    root = Path(root)
    context = (root / CONTEXT).read_text(encoding='utf-8')
    spec = (root / SPEC).read_text(encoding='utf-8')
    if 'Q4R_PREFILL43' in context or 'Q4R_PREFILL43' in spec:
        raise ValueError('prefill43 stage collision')
    context = once(context, '#include <atomic>', '#include <algorithm>\n#include <atomic>')
    context = once(context, '    const auto status = [&]() {\n        q4r_phase35::Scope scope', '''    // Diagnostic host-wall intervals, fenced on every participating backend.
    // Limit to large Muse graphs with five enabled DFlash taps.
    static const bool prefill43_sync = [] {
        const char * e = std::getenv("Q4R_PREFILL43_SYNC");
        return e && std::strcmp(e, "1") == 0;
    }();
    const bool prefill43_graph = model.arch == LLM_ARCH_MUSE_GLIMMER &&
        ubatch.n_tokens >= 128 && std::count(cparams.embeddings_layer_inp.begin(),
                                              cparams.embeddings_layer_inp.end(), true) == 5;
    if (prefill43_graph && prefill43_sync) ggml_backend_sched_synchronize(sched.get());
    const int64_t prefill43_start = prefill43_graph ? ggml_time_us() : 0;
    const auto status = [&]() {
        q4r_phase35::Scope scope''')
    context = once(context, '''    if (probe35 && status == GGML_STATUS_SUCCESS) {''', '''    if (prefill43_graph) {
        if (prefill43_sync) ggml_backend_sched_synchronize(sched.get());
        LLAMA_LOG_INFO("Q4R_PREFILL43 phase=target_graph mode=%s rows=%u us=%lld status=%d\\n",
            prefill43_sync ? "fenced_host" : "submit_host", unsigned(ubatch.n_tokens), (long long)(ggml_time_us() - prefill43_start), int(status));
    }
    if (probe35 && status == GGML_STATUS_SUCCESS) {''')
    context = once(context, '''        bool extract_all_idxs = extract_layer_inputs(res, n_tokens_prev, ubatch.n_tokens);''', '''        static const bool prefill43_transfer_sync = [] {
            const char * e = std::getenv("Q4R_PREFILL43_SYNC");
            return e && std::strcmp(e, "1") == 0;
        }();
        const bool prefill43_transfer = model.arch == LLM_ARCH_MUSE_GLIMMER &&
            ubatch.n_tokens >= 128 && std::count(cparams.embeddings_layer_inp.begin(),
                                                  cparams.embeddings_layer_inp.end(), true) == 5;
        // Exclude previously submitted logits and other output copies.
        if (prefill43_transfer && prefill43_transfer_sync) ggml_backend_sched_synchronize(sched.get());
        const int64_t transfer43_start = prefill43_transfer ? ggml_time_us() : 0;
        bool extract_all_idxs = extract_layer_inputs(res, n_tokens_prev, ubatch.n_tokens);
        if (prefill43_transfer) {
            if (prefill43_transfer_sync) ggml_backend_sched_synchronize(sched.get());
            LLAMA_LOG_INFO("Q4R_PREFILL43 phase=feature_transfer mode=%s rows=%u taps=5 bytes=%llu us=%lld\\n",
                prefill43_transfer_sync ? "fenced_host" : "submit_host", unsigned(ubatch.n_tokens), (unsigned long long)(size_t(5) * ubatch.n_tokens * model.hparams.n_embd * sizeof(float)),
                (long long)(ggml_time_us() - transfer43_start));
        }''')
    old = '''                for (uint32_t k = 0; k < target_layer_ids_n; ++k) {
                    const float * layer = q4r_feature_batch ? q4r_feature_rows[k] :
                            llama_get_embeddings_layer_inp(ctx_tgt, (uint32_t) target_layer_ids[k]);
                    if (!layer) {
                        GGML_ABORT("DFlash: target layer %d input not extracted.", target_layer_ids[k]);
                    }
                    for (int32_t i = 0; i < n_chunk; ++i) {
                        float       * dst = features_buf.data() + (size_t) i * n_embd_enc + k * (size_t) n_embd_tgt;
                        const float * src = layer + (size_t) (i_batch_beg[seq_id] + offset + i) * n_embd_tgt;
                        std::memcpy(dst, src, (size_t) n_embd_tgt * sizeof(float));
                    }
                }'''
    new = '''                if (q4r_muse35 && q4r_feature_batch) {
                    // Write each complete destination row consecutively. Byte order and
                    // all source offsets are identical to the layer-major loop below.
                    for (uint32_t k = 0; k < target_layer_ids_n; ++k) {
                        if (!q4r_feature_rows[k]) GGML_ABORT("DFlash: target layer %d input not extracted.", target_layer_ids[k]);
                    }
                    for (int32_t i = 0; i < n_chunk; ++i) {
                        for (uint32_t k = 0; k < target_layer_ids_n; ++k) {
                            float * dst = features_buf.data() + (size_t) i * n_embd_enc + k * (size_t) n_embd_tgt;
                            const float * src = q4r_feature_rows[k] + (size_t) (i_batch_beg[seq_id] + offset + i) * n_embd_tgt;
                            std::memcpy(dst, src, (size_t) n_embd_tgt * sizeof(float));
                        }
                    }
                } else {
''' + old + '''
                }'''
    new = new.replace('if (q4r_muse35 && q4r_feature_batch) {', '''static const bool prefill43_row_gather = [] {
                    const char * e = std::getenv("Q4R_PREFILL43_GATHER");
                    return !e || std::strcmp(e, "0") != 0;
                }();
                if (q4r_muse35 && q4r_feature_batch && prefill43_row_gather) {''')
    spec = once(spec, old, new)
    spec = once(spec, '''            for (int32_t offset = q4r_prefill_skip_rows; offset < n_rows; offset += n_ubatch) {''', '''            static const bool prefill43_sync = [] {
                const char * e = std::getenv("Q4R_PREFILL43_SYNC");
                return e && std::strcmp(e, "1") == 0;
            }();
            const bool prefill43 = q4r_muse35 && n_rows - q4r_prefill_skip_rows >= 128;
            if (prefill43 && prefill43_sync) llama_synchronize(ctx_dft);
            const int64_t prefill43_start = prefill43 ? llama_time_us() : 0;
            int64_t prefill43_gather_us = 0;
            for (int32_t offset = q4r_prefill_skip_rows; offset < n_rows; offset += n_ubatch) {''')
    spec = once(spec, '''                const int64_t gather_start = q4r_muse35_trace ? llama_time_us() : 0;''', '''                const int64_t gather_start = (q4r_muse35_trace || prefill43) ? llama_time_us() : 0;''')
    spec = once(spec, '''                if (q4r_muse35_trace) q4r_muse35_gather_us += llama_time_us() - gather_start;''', '''                if (q4r_muse35_trace || prefill43) {
                    const int64_t gather43 = llama_time_us() - gather_start;
                    if (q4r_muse35_trace) q4r_muse35_gather_us += gather43;
                    if (prefill43) prefill43_gather_us += gather43;
                }''')
    spec = once(spec, '''                            lilicorr_pos[slot] = pos;
                        }
                    }
                }
            }
        }

        return true;
    }

    void draft(common_speculative_draft_params_vec & dparams) override {''', '''                            lilicorr_pos[slot] = pos;
                        }
                    }
                }
            }
            if (prefill43) {
                if (prefill43_sync) llama_synchronize(ctx_dft);
                SPC_INF("Q4R_PREFILL43 phase=drafter_loop mode=%s rows=%d loop_us=%lld gather_us=%lld\\n",
                        prefill43_sync ? "fenced_host" : "submit_host", n_rows - q4r_prefill_skip_rows,
                        (long long)(llama_time_us() - prefill43_start), (long long)prefill43_gather_us);
            }
        }

        return true;
    }

    void draft(common_speculative_draft_params_vec & dparams) override {''')
    (root / CONTEXT).write_text(context, encoding='utf-8', newline='\n')
    (root / SPEC).write_text(spec, encoding='utf-8', newline='\n')
    return [CONTEXT.as_posix(), SPEC.as_posix()]
