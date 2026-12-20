"""Stage the opt-in Test40 Nano GDP kernel into the pinned engine tree."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _once(text: str, old: str, new: str, path: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"{path}: expected exactly one GDP anchor, found {text.count(old)}")
    return text.replace(old, new, 1)


def apply(src: Path) -> list[str]:
    src = Path(src)
    model = 'src/models/nemochonk.cpp'
    kernel = 'ggml/src/ggml-cuda/gated_delta_net.cu'
    header = 'ggml/src/ggml-cuda/gdp_nano40.cuh'
    m = (src / model).read_text(encoding='utf-8')
    c = (src / kernel).read_text(encoding='utf-8')
    if 'q4r_nano_gdp40_value' in m or 'gdp_nano40.cuh' in c:
        raise ValueError('GDP40 is already staged or source is incompatible')
    m = _once(m, '    value = ggml_pad(ctx0, value, d - v, 0, 0, 0);\n',
              '    value = ggml_pad(ctx0, value, d - v, 0, 0, 0);\n'
              '    if (d == 128 && v == 64 && r == 3) ggml_set_name(value, "q4r_nano_gdp40_value");\n', model)
    c = _once(c, '#include "gdn-wy.cuh"\n', '#include "gdn-wy.cuh"\n#include <atomic>\n#include "gdp_nano40.cuh"\n', kernel)
    anchor = '    // strixllama: upstream\'s chunked MMA kernel takes q, k and the states from the tensors - not when they come from\n'
    insert = r'''#if defined(GGML_USE_HIP)
    // Marker is placed only on Nano's 64 -> 128 value PAD, then followed
    // through layout-only operations. Unknown graph forms always fall back.
    const ggml_tensor * nano_value = src_v;
    for (int depth = 0; nano_value && depth < 8; ++depth) {
        if (strcmp(nano_value->name, "q4r_nano_gdp40_value") == 0) break;
        if (nano_value->op != GGML_OP_RESHAPE && nano_value->op != GGML_OP_VIEW &&
            nano_value->op != GGML_OP_CONT) { nano_value = nullptr; break; }
        nano_value = nano_value->src[0];
    }
    const char * nano_opt = getenv("Q4R_NANO_GDP40");
    const int cc = ggml_cuda_info().devices[ctx.device].cc;
    if (nano_opt && strcmp(nano_opt, "gfx1151") == 0 && cc == GGML_CUDA_CC_OFFSET_AMD + 0x1151 &&
        ggml_cuda_info().devices[ctx.device].warp_size == 32 && nano_value &&
        strcmp(nano_value->name, "q4r_nano_gdp40_value") == 0 &&
        nano_value->op == GGML_OP_PAD && nano_value->src[0] && nano_value->src[0]->ne[0] == 64 &&
        S_v == 128 && neq0 == 128 && neq1 == H && neq3 == 1 && n_seqs == 1 &&
        n_tokens >= 96 && n_tokens % 3 == 0 && !kda && K == 1 && !qk_redirected &&
        src_q->type == GGML_TYPE_F32 && src_k->type == GGML_TYPE_F32 && src_v->type == GGML_TYPE_F32 &&
        src_g->type == GGML_TYPE_F32 && src_beta->type == GGML_TYPE_F32 && src_state->type == GGML_TYPE_F32) {
        static std::atomic<bool> reported{false};
        if (!reported.exchange(true)) { fprintf(stderr, "Q4R_GDP40 dispatch=1 tokens=%lld heads=%lld (graph capture may replay)\n",
                                  (long long) n_tokens, (long long) H); }
        const ggml_cuda_kernel_launch_params params(dim3(H, 32, 1), dim3(32, 4, 1), 0, stream);
        ggml_cuda_kernel_launch(q4r_gdp40, params, q_d, k_d, v_d, g_d, b_d, s_d, dst_d, state_d,
            H, n_tokens, sq1, sq2, sv1, sv2, sb1, sb2, scale, state_rows,
            getenv("Q4R_GDP40_TRACE") && strcmp(getenv("Q4R_GDP40_TRACE"), "1") == 0 ? 1 : 0);
        return;
    }
#endif
'''
    c = _once(c, anchor, insert + anchor, kernel)
    # Validate all anchors before the first write.
    data = (HERE / 'gdp_nano.cuh').read_bytes().replace(b'\r\n',b'\n')
    (src / model).write_bytes(m.encode('utf-8'))
    (src / kernel).write_bytes(c.encode('utf-8'))
    (src / header).write_bytes(data)
    return [Path(p).as_posix() for p in (model, kernel, header)]
