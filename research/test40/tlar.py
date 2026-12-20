"""Install the response-only Test40 TLAR shadow in a staged Test39 engine."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = Path('tools/server/server-context.cpp')
HEADER = Path('tools/server/tlar40.h')


def _once(s, old, new, label):
    n = s.count(old)
    if n != 1:
        raise ValueError(f'TLAR {label}: expected one anchor, found {n}')
    return s.replace(old, new, 1)


def apply(src: Path) -> list[str]:
    src = Path(src)
    path, header = src / SERVER, src / HEADER
    s = path.read_text(encoding='utf-8')
    if header.exists() or 'tlar40.h' in s:
        raise ValueError('TLAR already installed or header collision')
    s = _once(s, '#include "chat37.h"\n', '#include "chat37.h"\n#include "tlar40.h"\n', 'include')
    s = _once(s, '    q4r37::session<q4r_lookup32> chat37;\n',
              '    q4r37::session<q4r_lookup32> chat37;\n    std::unique_ptr<tlar40::state> tlar40_shadow;\n', 'slot')
    s = _once(s, '        chat37={};\n        lookup32=q4r_lookup32{};\n',
              '        tlar40_shadow.reset();\n        chat37={};\n        lookup32=q4r_lookup32{};\n', 'release')
    s = _once(s, '    bool process_token(completion_token_output & result, server_slot & slot) {\n',
              '    bool process_token(completion_token_output & result, server_slot & slot, int shadow_origin40=0) {\n', 'token source')
    anchor = '        slot.sampled = result.tok;\n\n        slot.generated.append(token_str, result.tok);'
    replacement = '''        slot.sampled = result.tok;
        // process_token sees target-confirmed output, never the speculative rows.
        if (slot.stats.n_gen == 1) {
            const int opt40 = q4r_env_state("Q4R_TLAR40");
            if ((opt40 == -1 || opt40 == 1) && slots.size() == 1 && spec &&
                    (q4r_muse36 || (q4r_nano36_active && q4r_auto_active26)) &&
                    slot.lookup32.enabled && slot.task->type == SERVER_TASK_TYPE_COMPLETION &&
                    !slot.task->is_parent() && !slot.task->is_child() && slot.task->params.n_cmpl == 1 &&
                    !slot.task->tokens.has_mtmd && !slot.prompt.tokens.has_mtmd && !q4r_projector37 &&
                    !slot.audio_stream && slot.task->params.sampling.seed == LLAMA_DEFAULT_SEED) {
                slot.tlar40_shadow.reset(new tlar40::state());
            }
        }
        if (slot.tlar40_shadow) {
            const auto t40 = ggml_time_us();
            const int token40 = result.tok;
            const bool valid40 = token40 >= 0 && token40 < llama_vocab_n_tokens(vocab) &&
                    !llama_vocab_is_eog(vocab,token40) && !llama_vocab_is_control(vocab,token40);
            slot.tlar40_shadow->append(valid40 ? token40 : -1, shadow_origin40);
            slot.tlar40_shadow->s.ingest_us += ggml_time_us()-t40;
        }

        slot.generated.append(token_str, result.tok);'''
    s = _once(s, anchor, replacement, 'confirmed token')
    s = _once(s, '    void send_final_response(server_slot & slot) {\n', '''    void send_final_response(server_slot & slot) {
        if (slot.tlar40_shadow) {
            auto & sh40 = *slot.tlar40_shadow;
            sh40.finish();
            const auto & st40 = sh40.s;
            SLT_INF(slot, "Q4R_TLAR40 model=%s searches=%llu collisions=%llu search_us=%lld ingest_us=%lld\\n",
                    q4r_muse36 ? "muse" : "nano", (unsigned long long)st40.searches,
                    (unsigned long long)st40.collisions, (long long)st40.search_us, (long long)st40.ingest_us);
            for (int v40=0; v40<tlar40::variants; ++v40) {
                SLT_INF(slot, "Q4R_TLAR40 variant=%d offered=%llu first=%llu false_first=%llu prefix=%llu complete=%llu incomplete=%llu target=%llu draft=%llu text=%llu replay=%llu\\n",
                        v40, (unsigned long long)st40.offered[v40], (unsigned long long)st40.first[v40],
                        (unsigned long long)st40.false_first[v40], (unsigned long long)st40.prefix[v40],
                        (unsigned long long)st40.complete[v40], (unsigned long long)st40.incomplete[v40],
                        (unsigned long long)st40.first_source[0][v40], (unsigned long long)st40.first_source[1][v40],
                        (unsigned long long)st40.first_source[2][v40], (unsigned long long)st40.first_source[3][v40]);
            }
        }
''', 'final diagnostics')
    s = _once(s, '            const auto ids = std::move(slot.spec_draft);\n',
              '            const bool replay40 = slot.spec_is_replay;\n            const auto ids = std::move(slot.spec_draft);\n', 'replay source')
    s = _once(s, '                if (!process_token(result, slot)) {\n                    slot.print_timings();\n                    send_final_response(slot);\n                    slot.release();\n\n                    return;\n                }',
              '                const int origin40 = replay40 ? 3 : (i < n_accepted ? (slot.chat37.active(slot.lookup32).width ? 2 : 1) : 0);\n                if (!process_token(result, slot, origin40)) {\n                    slot.print_timings();\n                    send_final_response(slot);\n                    slot.release();\n\n                    return;\n                }', 'verified source')
    # Snapshot source match counters before policy/cooldown and fallback execute.
    s = _once(s, '                            const bool miss37=available==0;\n', '''                            const bool miss37=available==0;
                            const bool tlar_cool40 = lk.cooldown || slot.chat37.learned.cooldown || slot.chat37.phrase.cooldown;
                            const int lex_matches40 = slot.chat37.learned.matches, phrase_matches40 = slot.chat37.phrase.matches;
''', 'nano source snapshot')
    nano = '''                            if(width) {
                                n_draft_cap=n_draft_cap_sampled=width;'''
    s = _once(s, nano, '''                            if (slot.tlar40_shadow && miss37 && !width && !tlar_cool40 &&
                                    lex_matches40 == slot.chat37.learned.matches && phrase_matches40 == slot.chat37.phrase.matches) {
                                const auto t40 = ggml_time_us();
                                slot.tlar40_shadow->query();
                                slot.tlar40_shadow->s.search_us += ggml_time_us()-t40;
                            }
''' + nano, 'nano miss')
    s = _once(s, '                            const int exact39 = valid39(slot.sampled) ? base39.find(seen39,slot.sampled,limit39) : 0;\n', '''                            const bool tlar_cool40 = base39.cooldown || chat39.learned.cooldown || chat39.phrase.cooldown;
                            const int lex_matches40 = chat39.learned.matches, phrase_matches40 = chat39.phrase.matches;
                            const int exact39 = valid39(slot.sampled) ? base39.find(seen39,slot.sampled,limit39) : 0;
''', 'muse source snapshot')
    s = _once(s, '                            auto & src39 = chat39.active(base39);\n', '''                            if (slot.tlar40_shadow && !exact39 && !w39 && !tlar_cool40 &&
                                    lex_matches40 == chat39.learned.matches && phrase_matches40 == chat39.phrase.matches) {
                                const auto t40 = ggml_time_us();
                                slot.tlar40_shadow->query();
                                slot.tlar40_shadow->s.search_us += ggml_time_us()-t40;
                            }
                            auto & src39 = chat39.active(base39);
''', 'muse miss')
    # Perform every validation before either write.
    raw = (HERE / 'tlar.h').read_bytes().replace(b'\r\n', b'\n')
    header.write_bytes(raw)
    path.write_bytes(s.encode('utf-8'))
    return [SERVER.as_posix(), HEADER.as_posix()]
