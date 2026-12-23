"""Install opt-in, numeric-only request/context diagnostics in a staged source tree."""
from pathlib import Path


def _replace_once(text: str, old: str, new: str, name: str) -> str:
    count = text.count(old)
    if count != 1:
        raise ValueError(f"{name}: expected one anchor, found {count}")
    return text.replace(old, new, 1)


def apply(src: Path) -> None:
    src = Path(src)
    common = src / 'tools/server/server-common.cpp'
    context = src / 'tools/server/server-context.cpp'
    c = common.read_text(encoding='utf-8')
    s = context.read_text(encoding='utf-8')
    c = _replace_once(c, '#ifdef _WIN32\n// windows.h defines min and max as macros', r'''// Sum only string values: this is an input-size estimate, not serialized JSON or tokens.
static size_t q4r_ctx63r3_string_bytes(const json & value, unsigned depth=0) {
    if (depth>=48) return 0;
    if (value.is_string()) return value.get<std::string>().size();
    size_t result = 0;
    if (value.is_array() || value.is_object()) {
        for (const auto & child : value) result += q4r_ctx63r3_string_bytes(child,depth+1);
    }
    return result;
}

#ifdef _WIN32
// windows.h defines min and max as macros''', 'common helper')
    c = _replace_once(c, '''    {
        const std::string marker = get_media_marker();
        const std::string repl   = marker == "<__media__>" ? "<__media_text__>" : "<__media__>";''', r'''    const char * q4r_ctx_env = std::getenv("Q4R_TRACE63");
    const bool q4r_ctx_trace = q4r_ctx_env && std::strcmp(q4r_ctx_env, "1") == 0;
    size_t q4r_ctx_message_bytes = 0, q4r_ctx_tool_bytes = 0, q4r_ctx_media_parts = 0;
    const size_t q4r_ctx_messages = messages.size();
    const size_t q4r_ctx_tools = tools.is_array() ? tools.size() : 0;
    const size_t q4r_ctx_files_before = out_files.size();
    if (q4r_ctx_trace) {
        q4r_ctx_message_bytes = q4r_ctx63r3_string_bytes(messages);
        q4r_ctx_tool_bytes = q4r_ctx63r3_string_bytes(tools);
        for (const auto & msg : messages) {
            if (!msg.is_object() || !msg.contains("content") || !msg["content"].is_array()) continue;
            for (const auto & part : msg["content"]) {
                if (!part.is_object() || !part.contains("type") || !part["type"].is_string()) continue;
                const auto & type = part["type"].get<std::string>();
                if (type == "image_url" || type == "input_image" || type == "input_audio" || type == "audio") ++q4r_ctx_media_parts;
            }
        }
    }
    {
        const std::string marker = get_media_marker();
        const std::string repl   = marker == "<__media__>" ? "<__media_text__>" : "<__media__>";''', 'request counts')
    c = _replace_once(c, '''    llama_params["prompt"] = out_session.prompt().str();

    // Reasoning budget:''', r'''    llama_params["prompt"] = out_session.prompt().str();
    if (q4r_ctx_trace) {
        SRV_INF("Q4R_CTX63R3 messages=%zu tools=%zu media_parts=%zu media_files=%zu message_string_bytes_est=%zu tool_string_bytes_est=%zu rendered_bytes=%zu rendered_messages=%zu rendered_tools=%zu\n",
                q4r_ctx_messages, q4r_ctx_tools, q4r_ctx_media_parts, out_files.size() - q4r_ctx_files_before,
                q4r_ctx_message_bytes, q4r_ctx_tool_bytes, llama_params["prompt"].get<std::string>().size(),
                inputs.messages.size(), inputs.tools.size());
    }

    // Reasoning budget:''', 'rendered counts')
    s = _replace_once(s, '''                        // print prompt tokens (for debugging)
''', r'''                        const char * q4r_ctx_env = std::getenv("Q4R_TRACE63");
                        if (q4r_ctx_env && std::strcmp(q4r_ctx_env, "1") == 0) {
                            size_t q4r_ctx_media = 0;
                            for (size_t i = 0; i < input_tokens.size(); ++i) {
                                if (input_tokens[i] == LLAMA_TOKEN_NULL) ++q4r_ctx_media;
                            }
                            const int64_t q4r_ctx_entries = (int64_t) input_tokens.size();
                            const int64_t q4r_ctx_reserve = slot.n_predict_max;
                            const int64_t q4r_ctx_reserved_total = q4r_ctx_entries + (q4r_ctx_reserve > 0 ? q4r_ctx_reserve : 0);
                            const int q4r_ctx_overflow = slot.can_split() ? q4r_ctx_entries >= slot.n_ctx : q4r_ctx_entries > slot.n_ctx;
                            SRV_INF("Q4R_CTX63R3 prompt_entries=%lld text_entries=%zu media_entries=%zu prompt_positions=%d capacity=%d output_limit=%lld reserve_known=%d total_with_reserve=%lld reserve_over_capacity=%d prompt_overflow=%d batch_overflow=%d\n",
                                    (long long) q4r_ctx_entries, input_tokens.size() - q4r_ctx_media, q4r_ctx_media,
                                    (int) input_tokens.pos_next(), slot.n_ctx, (long long) q4r_ctx_reserve,
                                    q4r_ctx_reserve >= 0, (long long) q4r_ctx_reserved_total,
                                    q4r_ctx_reserve >= 0 && q4r_ctx_reserved_total > slot.n_ctx,
                                    q4r_ctx_overflow, !slot.can_split() && q4r_ctx_entries > n_ubatch);
                        }

                        // print prompt tokens (for debugging)
''', 'effective prompt')
    # Validate all anchors before writing either file.
    common.write_text(c, encoding='utf-8')
    context.write_text(s, encoding='utf-8')
