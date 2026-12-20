"""Apply the opt-in Muse SwiGLU -> existing Q4_K DS4 MMQ quantizer experiment."""
from pathlib import Path

DIR = Path('ggml/src/ggml-cuda')
MMQ = DIR / 'mmq.cu'
MMQH = DIR / 'mmq.cuh'
QUANT = DIR / 'quantize.cu'
QUANTH = DIR / 'quantize.cuh'
BACKEND = DIR / 'ggml-cuda.cu'

# This body is also compiled against host stubs in down_host.cpp.
FUSE = r'''
    // Muse40 down: do not materialize an otherwise private GLU intermediate.
    if (node->op == GGML_OP_GLU && i + 1 < cgraph->n_nodes &&
        cuda_ctx->stream_context().concurrent_events.empty()) {
        static const bool enabled40 = [] { const char * p = std::getenv("Q4R_MUSE40_DOWN");
                                           return p && p[0] == '1' && p[1] == 0; }();
        ggml_tensor * down = cgraph->nodes[i + 1];
        const ggml_tensor * gate = node->src[0], * up = node->src[1];
        if (enabled40 && down->op == GGML_OP_MUL_MAT && down->src[1] == node && down->src[0] &&
            ggml_get_glu_op(node) == GGML_GLU_OP_SWIGLU && ggml_get_op_params_i32(node, 1) == 0 &&
            gate && up && gate != up && gate->op == GGML_OP_MUL_MAT && up->op == GGML_OP_MUL_MAT &&
            gate->src[0] && up->src[0] && gate->src[1] && gate->src[1] == up->src[1] &&
            gate->src[0]->type == GGML_TYPE_Q4_K && up->src[0]->type == GGML_TYPE_Q4_K &&
            gate->src[0]->ne[0] == 6656 && gate->src[0]->ne[1] == 19968 &&
            ggml_are_same_shape(gate->src[0], up->src[0]) &&
            down->src[0]->type == GGML_TYPE_Q4_K && down->src[0]->op == GGML_OP_NONE &&
            down->src[0]->ne[0] == 19968 && down->src[0]->ne[1] == 6656 &&
            down->src[0]->ne[2] == 1 && down->src[0]->ne[3] == 1 &&
            gate->type == GGML_TYPE_F32 && up->type == GGML_TYPE_F32 && node->type == GGML_TYPE_F32 && down->type == GGML_TYPE_F32 &&
            ggml_are_same_shape(gate, up) && ggml_are_same_shape(gate, node) &&
            node->ne[0] == 19968 && node->ne[2] == 1 && node->ne[3] == 1 &&
            (node->ne[1] == 512 || node->ne[1] == 1024 || node->ne[1] == 2048) &&
            down->ne[0] == 6656 && down->ne[1] == node->ne[1] && down->ne[2] == 1 && down->ne[3] == 1 &&
            ggml_is_contiguous(gate) && ggml_is_contiguous(up) && ggml_is_contiguous(node) &&
            ggml_is_contiguous(down->src[0]) && ggml_is_contiguous(down) &&
            !(node->flags & GGML_TENSOR_FLAG_OUTPUT) && (down->flags & GGML_TENSOR_FLAG_COMPUTE) &&
            ggml_get_op_params_i32(down, 1) != GGML_HINT_SRC0_IS_HADAMARD && ggml_get_op_params_i32(down, 0) != GGML_PREC_F32 &&
            !std::getenv("STRIX_SKIP_OPS") && !std::getenv("STRIX_SKIP_NODES") &&
            !std::getenv("STRIX_REPEAT") && !std::getenv("STRIX_REPEAT_FILE") &&
            !ggml_cuda_op_mul_mat_use_fwht(down) && g_hc_inject.node != down &&
            ggml_can_fuse_subgraph(cgraph, i, { GGML_OP_GLU, GGML_OP_MUL_MAT }, { i + 1 })) {
            bool closed40 = true;
            for (int j = 0; j < cgraph->n_nodes && closed40; ++j) {
                if (j == i || j == i + 1) continue;
                const ggml_tensor * t = cgraph->nodes[j];
                if (t->view_src == node) { closed40 = false; break; }
                for (int k = 0; k < GGML_MAX_SRC; ++k) if (t->src[k] == node) { closed40 = false; break; }
            }
            const int cc40 = ggml_cuda_info().devices[cuda_ctx->device].cc;
            const int warp40 = ggml_cuda_info().devices[cuda_ctx->device].warp_size;
            const auto local40 = [&](const ggml_tensor * t) {
                return t->buffer && t->data && ggml_backend_buffer_is_cuda(t->buffer) &&
                    ((ggml_backend_cuda_buffer_context *) t->buffer->context)->device == cuda_ctx->device;
            };
            const auto apart40 = [](const ggml_tensor * a, const ggml_tensor * b) {
                const std::uintptr_t x = (std::uintptr_t) a->data, y = (std::uintptr_t) b->data;
                const size_t xs = ggml_nbytes(a), ys = ggml_nbytes(b);
                return x <= UINTPTR_MAX - xs && y <= UINTPTR_MAX - ys && (x + xs <= y || y + ys <= x);
            };
            const ggml_tensor * w = down->src[0];
            const bool gate_alias40 = node->data == gate->data;
            const bool up_alias40 = node->data == up->data;
            bool aliased_live40 = (gate_alias40 && (gate->flags & GGML_TENSOR_FLAG_OUTPUT)) ||
                                  (up_alias40 && (up->flags & GGML_TENSOR_FLAG_OUTPUT));
            for (int j = i + 2; j < cgraph->n_nodes && !aliased_live40; ++j) {
                const ggml_tensor * t = cgraph->nodes[j];
                if ((gate_alias40 && t->view_src == gate) || (up_alias40 && t->view_src == up)) aliased_live40 = true;
                for (int k = 0; k < GGML_MAX_SRC; ++k) {
                    if ((gate_alias40 && t->src[k] == gate) || (up_alias40 && t->src[k] == up)) aliased_live40 = true;
                }
            }
            if (closed40 && !aliased_live40 && cuda_ctx->device == ggml_cuda_get_device() && GGML_CUDA_CC_IS_RDNA3_5(cc40) && local40(gate) && local40(up) && local40(node) && local40(w) && local40(down) &&
                ((std::uintptr_t) gate->data % 16 == 0) && ((std::uintptr_t) up->data % 16 == 0) &&
                apart40(gate, up) && (gate_alias40 || apart40(node, gate)) && (up_alias40 || apart40(node, up)) && apart40(node, w) && apart40(node, down) &&
                apart40(down, gate) && apart40(down, up) && apart40(down, w) &&
                ggml_backend_buffer_get_usage(w->buffer) != GGML_BACKEND_BUFFER_USAGE_COMPUTE &&
                !ggml_cuda_should_use_mmvf(w->type, cc40, warp40, w->ne, w->nb, node->ne[1]) &&
                !ggml_cuda_should_use_mmf(w->type, cc40, warp40, w->ne, w->nb, node->ne[1], false) &&
                !ggml_cuda_should_use_mmvq(w->type, cc40, node->ne[1]) &&
                !ggml_cuda_mmb_supported_mm(w, node, down) && ggml_cuda_should_use_mmq(w->type, cc40, node->ne[1], 0)) {
                ggml_cuda_mul_mat_q_down(*cuda_ctx, w, node, down, gate, up);
                CUDA_CHECK(cudaGetLastError());
                static std::atomic<unsigned long long> calls40{0};
                const auto n40 = ++calls40;
                if (muse40::report_at(n40)) std::fprintf(stderr, "Q4R_MUSE40_DOWN_LAUNCH rows=%lld launches=%llu\n", (long long) node->ne[1], n40);
                return 1;
            }
        }
    }
'''


def replace_one(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f'Muse40 down {where} anchor drift: {text.count(old)}')
    return text.replace(old, new, 1)


def apply(src: Path) -> list[str]:
    src = Path(src)
    files = (MMQ, MMQH, QUANT, QUANTH, BACKEND)
    texts = {p: (src / p).read_text(encoding='utf-8') for p in files}
    q = texts[QUANT]
    q = replace_one(q, '#include "quantize.cuh"', '#include "quantize.cuh"\n#include "unary.cuh"', 'unary include')
    q = replace_one(q, 'template <mmq_q8_1_ds_layout ds_layout, bool scatter>\nstatic __global__ void quantize_mmq_q8_1(',
                    'template <mmq_q8_1_ds_layout ds_layout, bool scatter, bool swiglu = false>\nstatic __global__ void quantize_mmq_q8_1(', 'quant template')
    q = replace_one(q, 'const int64_t ne0, const int ne1, const int ne2, const int n_expert_used) {\n\n    constexpr int vals_per_scale',
                    'const int64_t ne0, const int ne1, const int ne2, const int n_expert_used, const float * __restrict__ up) {\n\n    constexpr int vals_per_scale', 'quant arguments')
    load = '    const float4 xi = i0 < ne00 ? x4[(base_idx + i00)/4] : make_float4(0.0f, 0.0f, 0.0f, 0.0f);'
    newload = r'''    float4 xi = i0 < ne00 ? x4[(base_idx + i00)/4] : make_float4(0.0f, 0.0f, 0.0f, 0.0f);
    if constexpr (swiglu) {
        // Force the same F32 materialization boundary as the separate GLU kernel.
        if (i0 < ne00) {
            const float4 gi = ((const float4 *) up)[(base_idx + i00)/4];
            volatile float a = ggml_cuda_op_silu_single(xi.x) * gi.x;
            volatile float b = ggml_cuda_op_silu_single(xi.y) * gi.y;
            volatile float c = ggml_cuda_op_silu_single(xi.z) * gi.z;
            volatile float d = ggml_cuda_op_silu_single(xi.w) * gi.w;
            xi = make_float4(a, b, c, d);
        }
    }'''
    q = replace_one(q, load, newload, 'float4 load')
    begin = q.index("void quantize_mmq_q8_1_cuda(")
    finish = q.index("void quantize_scatter_mmq_fp4_cuda(")
    section = q[begin:finish]
    old = 'ne0, ne1, ne2, /*n_expert_used=*/0);'
    if section.count(old) != 3: raise ValueError('Muse40 down dense launch drift')
    section = section.replace(old, 'ne0, ne1, ne2, /*n_expert_used=*/0, nullptr);')
    old = 'ne0, /*ne1=*/(int) nrows_dst, /*ne2=*/1, n_expert_used);'
    if section.count(old) != 3: raise ValueError('Muse40 down scatter launch drift')
    section = section.replace(old, 'ne0, /*ne1=*/(int) nrows_dst, /*ne2=*/1, n_expert_used, nullptr);')
    q = q[:begin] + section + q[finish:]
    launcher = r'''
void muse40_swiglu_quantize_cuda(const float * gate, const float * up, void * vy,
                                  int64_t ne00, int64_t s01, int64_t ne0, int64_t rows, cudaStream_t stream) {
    GGML_ASSERT(ne00 % 4 == 0 && ne0 % QK8_1_MMQ == 0);
    GGML_ASSERT(mmq_get_q8_1_ds_layout(GGML_TYPE_Q4_K) == MMQ_Q8_1_DS_LAYOUT_DS4);
    const int64_t by = (ne0 + 4*CUDA_QUANTIZE_BLOCK_SIZE_MMQ - 1) / (4*CUDA_QUANTIZE_BLOCK_SIZE_MMQ);
    const dim3 grid(rows, by, 1), block(CUDA_QUANTIZE_BLOCK_SIZE_MMQ, 1, 1);
    quantize_mmq_q8_1<MMQ_Q8_1_DS_LAYOUT_DS4, false, true><<<grid, block, 0, stream>>>(
        gate, nullptr, vy, ne00, s01, 0, 0, ne0, rows, 1, 0, up);
}
'''
    q = replace_one(q, '// scatter=true reuses the quant kernel:', launcher + '\n// scatter=true reuses the quant kernel:', 'launcher')
    texts[QUANT] = q
    texts[QUANTH] += '\nvoid muse40_swiglu_quantize_cuda(const float * gate, const float * up, void * vy, int64_t ne00, int64_t s01, int64_t ne0, int64_t rows, cudaStream_t stream);\n'

    m = texts[MMQ]
    signature = 'ggml_tensor * dst, const ggml_tensor * src0_b, ggml_tensor * dst_b) {'
    m = replace_one(m, signature, 'ggml_tensor * dst, const ggml_tensor * src0_b, ggml_tensor * dst_b, const ggml_tensor * gate40, const ggml_tensor * up40) {', 'mmq impl')
    call = '''                quantize_mmq_q8_1_cuda(src1_d, nullptr, src1_q8_1.get(), src0->type, ne10, s11, s12, s13, ne10_padded,
                                       ne11, ne12, ne13, stream);'''
    direct = '''                if (gate40 && up40) {
                    muse40_swiglu_quantize_cuda((const float *) gate40->data, (const float *) up40->data,
                                                 src1_q8_1.get(), ne10, s11, ne10_padded, ne11, stream);
                } else {
''' + call + '''
                }'''
    m = replace_one(m, call, direct, 'mmq quant')
    m = replace_one(m, 'ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr);', 'ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr, nullptr, nullptr);', 'normal wrapper')
    m = replace_one(m, 'ggml_cuda_mul_mat_q_impl(ctx, a, x, nullptr, y, b, z);', 'ggml_cuda_mul_mat_q_impl(ctx, a, x, nullptr, y, b, z, nullptr, nullptr);', 'pair wrapper')
    wrapper = '''void ggml_cuda_mul_mat_q_down(ggml_backend_cuda_context & ctx, const ggml_tensor * w, const ggml_tensor * x, ggml_tensor * y, const ggml_tensor * gate, const ggml_tensor * up) {
    ggml_cuda_mul_mat_q_impl(ctx, w, x, nullptr, y, nullptr, nullptr, gate, up);
}
'''
    m = replace_one(m, 'bool ggml_cuda_should_use_mmq(enum ggml_type type, int cc, int64_t ne11, int64_t n_experts) {', wrapper + '\nbool ggml_cuda_should_use_mmq(enum ggml_type type, int cc, int64_t ne11, int64_t n_experts) {', 'down wrapper')
    texts[MMQ] = m
    texts[MMQH] += '\nvoid ggml_cuda_mul_mat_q_down(ggml_backend_cuda_context & ctx, const ggml_tensor * w, const ggml_tensor * x, ggml_tensor * y, const ggml_tensor * gate, const ggml_tensor * up);\n'
    anchor = '    if (g_mmh_moe.fold_mul && (node == g_mmh_moe.fold_gin || node == g_mmh_moe.fold_sig)) {'
    texts[BACKEND] = replace_one(texts[BACKEND], anchor, FUSE + '\n' + anchor, 'graph dispatch')
    for p in files:
        (src / p).write_bytes(texts[p].encode('utf-8'))
    return [p.as_posix() for p in files]
