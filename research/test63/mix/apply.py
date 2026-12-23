"""Install guarded, opt-in shadow instrumentation in a Test62 engine tree."""
from pathlib import Path


_CPP_INCLUDE = '#include "speculative.h"\n'
_CPP_MARK = '#include "q4r_mix63.h" // Q4R_MIX63'
_HEADER_ANCHOR = '    bool q4r_copy47 = false;\n};'
_HEADER_MARK = '    const llama_tokens * q4r_segment63 = nullptr; // Q4R_MIX63'
_CALL_ANCHOR = '''                result.push_back(id);
                if (confident[seq_id]) {
                    conf_len[seq_id] = (int) result.size();
                }
'''
_CALL_MARK = '// Q4R_MIX63 shadow only'
_CALL = '''                result.push_back(id);
                // Q4R_MIX63 shadow only: caller attests this response's text suffix
                // and id_last. The original draft remains the only proposal.
                if (nano34_head && dp.q4r_segment63 && !dp.q4r_segment63->empty() &&
                    dp.q4r_segment63->back() == dp.id_last &&
                    (result.size() == 2 || result.size() == 3) &&
                    q4r_mix63::enabled()) {
                    try {
                        const auto * vocab = llama_model_get_vocab(llama_get_model(ctx_dft));
                        bool text_only = true;
                        for (const auto token : result) {
                            const auto attr = llama_vocab_get_attr(vocab, token);
                            if ((attr & (LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_UNKNOWN |
                                         LLAMA_TOKEN_ATTR_USER_DEFINED)) || llama_vocab_is_eog(vocab, token)) {
                                text_only = false;
                                break;
                            }
                        }
                        if (text_only) {
                            const size_t count = std::min<size_t>(dp.q4r_segment63->size(), 16384);
                            std::vector<int32_t> history(dp.q4r_segment63->end() - count, dp.q4r_segment63->end());
                            const auto obs = q4r_mix63::compare(history, result, result.size() - 1, true);
                            q4r_mix63::record(result.size() - 1, obs);
                        }
                    } catch (...) {
                        // Observation must never interrupt the real draft.
                    }
                }
                if (confident[seq_id]) {
                    conf_len[seq_id] = (int) result.size();
                }
'''


def apply(root: Path) -> None:
    root = Path(root)
    source = root / 'common' / 'speculative.cpp'
    hdr = root / 'common' / 'speculative.h'
    target = root / 'common' / 'q4r_mix63.h'
    cpp = source.read_text(encoding='utf-8')
    h = hdr.read_text(encoding='utf-8')
    contents = Path(__file__).with_name('mix63.h').read_bytes()
    if target.exists() and target.read_bytes() != contents:
        raise ValueError('existing q4r_mix63.h differs')
    done = _CPP_MARK in cpp or _CALL_MARK in cpp or _HEADER_MARK in h
    if done:
        if not (cpp.count(_CPP_MARK) == cpp.count(_CALL_MARK) == h.count(_HEADER_MARK) == 1 and target.exists()):
            raise ValueError('partial or ambiguous mix63 install')
        return
    if (cpp.count(_CPP_INCLUDE) != 1 or cpp.count(_CALL_ANCHOR) != 1 or
            h.count(_HEADER_ANCHOR) != 1 or
            'struct common_speculative_impl_draft_mtp' not in cpp or
            'nano34_head=nano34::enabled()' not in cpp):
        raise ValueError('unexpected engine anchors')
    cpp = cpp.replace(_CPP_INCLUDE, _CPP_INCLUDE + _CPP_MARK + '\n', 1)
    cpp = cpp.replace(_CALL_ANCHOR, _CALL, 1)
    h = h.replace(_HEADER_ANCHOR, '    bool q4r_copy47 = false;\n\n' + _HEADER_MARK + '\n};', 1)
    # All checks are completed before writes.
    if not target.exists():
        target.write_bytes(contents)
    hdr.write_bytes(h.encode('utf-8'))
    source.write_bytes(cpp.encode('utf-8'))
