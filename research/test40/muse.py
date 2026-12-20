"""Apply the opt-in Muse G5 MMQ planning experiment to a staged engine."""
from pathlib import Path
import re

HEADER = Path(__file__).with_name("muse40.h")
MMQ = Path("ggml/src/ggml-cuda/mmq.cu")
CONFIG = Path("ggml/src/ggml-cuda/mmq-config-rdna3-5.cuh")
ANCHOR = "    GGML_ASSERT(J_best > 0);"
BODY = r'''
    // Muse40 changes only the chosen existing MMQ tile, before padding.
    bool muse40_g5_accepted = false;
    if (muse40::shape(ids != nullptr, fallback, GGML_CUDA_CC_IS_RDNA3_5(cc),
                      src0->type == GGML_TYPE_Q4_K, ne00, ne01, ne11, ne1,
                      ne02, ne03, ne12, ne13)) {
        static const int up40 = muse40::tile(std::getenv("Q4R_G5_UP"));
        static const int down40 = muse40::tile(std::getenv("Q4R_G5_DOWN"));
        const bool up = ne00 == 6656;
        const int requested = up ? up40 : down40;
        if (requested) {
            const auto cfg40 = ggml_cuda_mmq_get_config(src0->type, requested, fallback, cc, prec_src1);
            const int prior = J_best;
            const bool accepted = cfg40.type == src0->type && cfg40.J == requested &&
                cfg40.nthreads > 0 && !cfg40.stream_k && mmq_get_nbytes_shared(cfg40, cc) <= smpbo;
            if (accepted) {
                muse40_g5_accepted = true;
                J_best = requested;
                nthreads_best = cfg40.nthreads;
            }
            muse40::report(up, (long long) ne11, prior, requested, J_best, accepted);
        }
    }
'''


PAIR_FUSE = r'''
    // Muse40: two adjacent Q4_K projections, one private activation buffer.
    if (node->op == GGML_OP_MUL_MAT && i + 2 < cgraph->n_nodes &&
        cuda_ctx->stream_context().concurrent_events.empty()) {
        static const bool pair40 = [] { const char * v = std::getenv("Q4R_MUSE40_PAIR");
                                       return v && v[0] == '1' && v[1] == 0; }();
        ggml_tensor * b = cgraph->nodes[i + 1];
        ggml_tensor * glu = cgraph->nodes[i + 2];
        if (pair40 && cuda_ctx->device == ggml_cuda_get_device() &&
            !std::getenv("STRIX_SKIP_OPS") && !std::getenv("STRIX_SKIP_NODES") &&
            !std::getenv("STRIX_REPEAT") && !std::getenv("STRIX_REPEAT_FILE") &&
            ggml_get_op_params_i32(node, 0) != GGML_PREC_F32 && ggml_get_op_params_i32(b, 0) != GGML_PREC_F32 &&
            ggml_get_op_params_i32(node, 3) == ggml_get_op_params_i32(b, 3) &&
            b->op == GGML_OP_MUL_MAT && glu->op == GGML_OP_GLU &&
            ggml_get_glu_op(glu) == GGML_GLU_OP_SWIGLU &&
            ((glu->src[0] == node && glu->src[1] == b) || (glu->src[0] == b && glu->src[1] == node)) &&
            node->src[0] && node->src[1] && b->src[0] && b->src[1] == node->src[1] &&
            node->src[0]->type == GGML_TYPE_Q4_K && b->src[0]->type == GGML_TYPE_Q4_K &&
            node->src[0]->op == GGML_OP_NONE && b->src[0]->op == GGML_OP_NONE &&
            node->src[0]->ne[0] == 6656 && node->src[0]->ne[1] == 19968 &&
            ggml_are_same_shape(node->src[0], b->src[0]) && ggml_are_same_shape(node, b) &&
            node->ne[0] == 19968 && node->ne[1] == node->src[1]->ne[1] && node->ne[2] == 1 && node->ne[3] == 1 &&
            node->src[1]->type == GGML_TYPE_F32 && node->type == GGML_TYPE_F32 && b->type == GGML_TYPE_F32 &&
            node->src[1]->ne[0] == 6656 && node->src[1]->ne[2] == 1 && node->src[1]->ne[3] == 1 &&
            node->src[0]->ne[2] == 1 && node->src[0]->ne[3] == 1 &&
            (node->src[1]->ne[1] == 512 || node->src[1]->ne[1] == 1024 || node->src[1]->ne[1] == 2048) &&
            ggml_is_contiguous(node->src[0]) && ggml_is_contiguous(b->src[0]) &&
            ggml_is_contiguous(node->src[1]) && ggml_is_contiguous(node) && ggml_is_contiguous(b) &&
            !ggml_cuda_op_mul_mat_use_fwht(node) && !ggml_cuda_op_mul_mat_use_fwht(b) &&
            ggml_get_op_params_i32(node, 1) != GGML_HINT_SRC0_IS_HADAMARD &&
            ggml_get_op_params_i32(b, 1) != GGML_HINT_SRC0_IS_HADAMARD &&
            g_hc_inject.node != node && g_hc_inject.node != b &&
            (b->flags & GGML_TENSOR_FLAG_COMPUTE) &&
            ggml_cuda_can_fuse(cgraph, i, { GGML_OP_MUL_MAT, GGML_OP_MUL_MAT, GGML_OP_GLU }, {})) {
            const int cc40 = ggml_cuda_info().devices[cuda_ctx->device].cc;
            const int warp40 = ggml_cuda_info().devices[cuda_ctx->device].warp_size;
            const auto local40 = [&](const ggml_tensor * t) {
                return t->buffer && t->data && ggml_backend_buffer_is_cuda(t->buffer) &&
                    ((ggml_backend_cuda_buffer_context *) t->buffer->context)->device == cuda_ctx->device;
            };
            const auto separate40 = [](const ggml_tensor * a, const ggml_tensor * z) {
                const std::uintptr_t x = (std::uintptr_t) a->data, y = (std::uintptr_t) z->data;
                const size_t xs = ggml_nbytes(a), ys = ggml_nbytes(z);
                return x <= UINTPTR_MAX - xs && y <= UINTPTR_MAX - ys && (x + xs <= y || y + ys <= x);
            };
            const ggml_tensor * w0 = node->src[0], * w1 = b->src[0], * input = node->src[1];
            if (GGML_CUDA_CC_IS_RDNA3_5(cc40) && local40(w0) && local40(w1) && local40(input) && local40(node) && local40(b) &&
                separate40(node, b) && separate40(node, w0) && separate40(node, w1) && separate40(node, input) &&
                separate40(b, w0) && separate40(b, w1) && separate40(b, input) &&
                ggml_backend_buffer_get_usage(w0->buffer) != GGML_BACKEND_BUFFER_USAGE_COMPUTE &&
                ggml_backend_buffer_get_usage(w1->buffer) != GGML_BACKEND_BUFFER_USAGE_COMPUTE &&
                !ggml_cuda_should_use_mmvf(w0->type, cc40, warp40, w0->ne, w0->nb, input->ne[1]) &&
                !ggml_cuda_should_use_mmf(w0->type, cc40, warp40, w0->ne, w0->nb, input->ne[1], false) &&
                !ggml_cuda_should_use_mmvq(w0->type, cc40, input->ne[1]) &&
                !ggml_cuda_mmb_supported_mm(w0, input, node) && !ggml_cuda_mmb_supported_mm(w1, input, b) &&
                ggml_cuda_should_use_mmq(w0->type, cc40, input->ne[1], 0)) {
                ggml_cuda_mul_mat_q_pair(*cuda_ctx, w0, w1, input, node, b);
                return 1;
            }
        }
    }
'''


def apply(src: Path) -> list[str]:
    src = Path(src)
    path = src / MMQ
    original = path.read_text(encoding="utf-8")
    table = (src / CONFIG).read_text(encoding="utf-8")
    mmqh = MMQ.with_suffix(".cuh")
    cuda = MMQ.with_name("ggml-cuda.cu")
    header = (src / mmqh).read_text(encoding="utf-8")
    backend = (src / cuda).read_text(encoding="utf-8")
    if original.count(ANCHOR) != 1 or original.count("const size_t src1_q8_1_padding") != 1:
        raise ValueError("Muse40 MMQ picker anchor drift")
    if original.index(ANCHOR) > original.index("const size_t src1_q8_1_padding"):
        raise ValueError("Muse40 MMQ picker follows padding")
    if "muse40.h" in original or (src / MMQ.parent / "muse40.h").exists():
        raise ValueError("Muse40 already applied or header collision")
    for j in (64, 96, 128):
        pattern = r'CASE\(GGML_TYPE_Q4_K,[^\n]*,\s*' + str(j) + r', GGML_CUDA_MMQ_SRAM_LAYOUT_Q8_1, MMQ_ITER_K, false, false\);'
        if len(re.findall(pattern, table)) != 1:
            raise ValueError(f"Muse40 unsupported Q4_K tile {j}")
    required = (
        "    int J_best        = 0;",
        "    int nthreads_best = 0;",
        "    const bool fallback = ggml_cuda_mmq_needs_fallback(ne01);",
        "    const ggml_prec prec_src1 = ggml_cuda_mmq_get_prec_src1(src0, dst, cc);",
        "    const size_t smpbo = ggml_cuda_info().devices[id].smpbo;",
        "    const size_t src1_load_chunk_size = nthreads_best * sizeof(int);",
    )
    picker = original[original.index("void ggml_cuda_mul_mat_q("):original.index("bool ggml_cuda_should_use_mmq(")]
    if any(picker.count(anchor) != 1 for anchor in required):
        raise ValueError("Muse40 MMQ configuration anchor drift")
    if original.count("ggml_cuda_mmq_get_config(") < 1:
        raise ValueError("Muse40 MMQ selector missing")
    signature = "void ggml_cuda_mul_mat_q(\n        ggml_backend_cuda_context & ctx, const ggml_tensor * src0, const ggml_tensor * src1, const ggml_tensor * ids, ggml_tensor * dst) {"
    decl = signature[:-2] + ";"
    launch = "        ggml_cuda_mul_mat_q_switch_type(ctx, args, stream, prec_src1);"
    end = "bool ggml_cuda_should_use_mmq(enum ggml_type type, int cc, int64_t ne11, int64_t n_experts) {"
    fuse_anchor = "    // strixllama: two narrow F32 products of the same activations next to each other"
    if original.count(signature) != 1 or original.count(launch) != 1 or original.count(end) != 1 or header.count(decl) != 1 or backend.count(fuse_anchor) != 1:
        raise ValueError("Muse40 pair anchor drift")
    impl = signature.replace("void ggml_cuda_mul_mat_q(", "static void ggml_cuda_mul_mat_q_impl(").replace("ggml_tensor * dst) {", "ggml_tensor * dst, const ggml_tensor * src0_b, ggml_tensor * dst_b) {")
    dual = launch + r'''
        if (muse40_g5_accepted) { muse40::g5_launched(ne00 == 6656, (long long) ne11, J_best); }
        if (src0_b && dst_b) {
            mmq_args second = args;
            second.x = (const char *) src0_b->data;
            second.dst = (float *) dst_b->data;
            ggml_cuda_mul_mat_q_switch_type(ctx, second, stream, prec_src1);
            if (muse40_g5_accepted) { muse40::g5_launched(true, (long long) ne11, J_best); }
            CUDA_CHECK(cudaGetLastError());
            muse40::pair_launched((long long) ne11, J_best);
        }
'''
    wrappers = r'''
void ggml_cuda_mul_mat_q(ggml_backend_cuda_context & ctx, const ggml_tensor * a, const ggml_tensor * x, const ggml_tensor * ids, ggml_tensor * y) {
    ggml_cuda_mul_mat_q_impl(ctx, a, x, ids, y, nullptr, nullptr);
}
void ggml_cuda_mul_mat_q_pair(ggml_backend_cuda_context & ctx, const ggml_tensor * a, const ggml_tensor * b, const ggml_tensor * x, ggml_tensor * y, ggml_tensor * z) {
    ggml_cuda_mul_mat_q_impl(ctx, a, x, nullptr, y, b, z);
}
'''
    updated = '#include "muse40.h"\n' + original.replace(ANCHOR, BODY + ANCHOR).replace(signature, impl).replace(launch, dual, 1).replace(end, wrappers + end)
    header_updated = header.replace(decl, decl + "\nvoid ggml_cuda_mul_mat_q_pair(ggml_backend_cuda_context & ctx, const ggml_tensor * a, const ggml_tensor * b, const ggml_tensor * x, ggml_tensor * y, ggml_tensor * z);")
    backend_updated = '#include "muse40.h"\n' + backend.replace(fuse_anchor, PAIR_FUSE + fuse_anchor)
    # All checks precede writes, so a failed staging attempt leaves input intact.
    (src / MMQ.parent / "muse40.h").write_bytes(HEADER.read_bytes().replace(b'\r\n',b'\n'))
    path.write_bytes(updated.encode("utf-8"))
    (src / mmqh).write_bytes(header_updated.encode("utf-8"))
    (src / cuda).write_bytes(backend_updated.encode("utf-8"))
    return [MMQ.as_posix(), (MMQ.parent / "muse40.h").as_posix(), mmqh.as_posix(), cuda.as_posix()]
