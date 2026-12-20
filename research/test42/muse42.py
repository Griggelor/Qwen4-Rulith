"""Stage Muse verification and prefill-tail reuse over the verified Test41 inputs."""
from pathlib import Path

BASE = Path("ggml/src/ggml-cuda")
BACKEND, MMVQ, HEADER = (BASE / name for name in ("ggml-cuda.cu", "mmvq.cu", "muse42.cuh"))
START = "    // Muse40: two adjacent Q4_K projections, one private activation buffer."
END = "    // strixllama: two narrow F32 products of the same activations next to each other"
DECL = """
bool ggml_cuda_muse42_pair(ggml_backend_cuda_context &, const ggml_tensor *, const ggml_tensor *,
                           const ggml_tensor *, ggml_tensor *, ggml_tensor *, int);
"""
POLICY = r"""
        static const int verify42 = [] {
            const char * v = std::getenv("Q4R_MUSE42_VERIFY");
            return v && (v[0] == '1' || v[0] == '2' || v[0] == '3') && !v[1] ? v[0]-'0' : 0;
        }();
        static const bool tail42 = [] {
            const char * v = std::getenv("Q4R_MUSE42_TAIL");
            return v && v[0] == '1' && !v[1] &&
                !std::getenv("STRIX_Q_VEC_CHUNK_MAX") && !std::getenv("STRIX_Q_VEC_CHUNK_ROWS");
        }();
        const auto rows42 = node->ne[1];
        const bool verify_pair42 = verify42 && rows42 >= 2 && rows42 <= 8;
        const bool regular40 = rows42 == 512 || rows42 == 1024 || rows42 == 2048;
        const bool prefill42 = pair40 && (regular40 || (tail42 && rows42 >= 128 && rows42 <= 2048));
"""
DISPATCH = r"""                !ggml_cuda_should_use_mmf(w0->type, cc40, warp40, w0->ne, w0->nb, input->ne[1], false)) {
                const bool vector42 = ggml_cuda_should_use_mmvq(w0->type, cc40, rows42);
                if (verify_pair42 && vector42 && warp40 == 32 &&
                    !(((std::uintptr_t) w0->data | (std::uintptr_t) w1->data | (std::uintptr_t) input->data |
                       (std::uintptr_t) node->data | (std::uintptr_t) b->data) & 3) &&
                    ggml_cuda_muse42_pair(*cuda_ctx, w0, w1, input, node, b, verify42)) {
                    return 1;
                }
                if (prefill42 && !vector42 &&
                    !ggml_cuda_mmb_supported_mm(w0, input, node) && !ggml_cuda_mmb_supported_mm(w1, input, b) &&
                    ggml_cuda_should_use_mmq(w0->type, cc40, rows42, 0)) {
                    ggml_cuda_mul_mat_q_pair(*cuda_ctx, w0, w1, input, node, b);
                    if (!regular40) {
                        static std::atomic<unsigned long long> calls42{0};
                        const auto n42 = ++calls42;
                        if (muse40::report_at(n42)) {
                            std::fprintf(stderr, "Q4R_MUSE42_TAIL_LAUNCH rows=%lld launches=%llu\n", (long long)rows42, n42);
                        }
                    }
                    return 1;
                }
            }"""


def once(src: str, old: str, new: str) -> str:
    if src.count(old) != 1:
        raise ValueError(f"Muse42 unexpected anchor {old[:70]}")
    return src.replace(old, new)


def stage(root: Path) -> list[str]:
    root = Path(root)
    backend, mmvq = ((root / name).read_text(encoding="utf-8") for name in (BACKEND, MMVQ))
    if (root / HEADER).exists() or "muse42" in backend or "muse42" in mmvq:
        raise ValueError("Muse42 stage collision")
    if backend.count(START) != 1 or backend.count(END) != 1:
        raise ValueError("Muse42 pair guard drift")
    original = backend[backend.index(START):backend.index(END)]
    gate = "        ggml_tensor * b = cgraph->nodes[i + 1];"
    body = once(original, gate, POLICY + gate)
    body = once(body, "if (pair40 && cuda_ctx->device", "if ((prefill42 || verify_pair42) && cuda_ctx->device")
    body = once(body, "            (node->src[1]->ne[1] == 512 || node->src[1]->ne[1] == 1024 || node->src[1]->ne[1] == 2048) &&\n", "")
    body = once(body, """                !ggml_cuda_should_use_mmf(w0->type, cc40, warp40, w0->ne, w0->nb, input->ne[1], false) &&
                !ggml_cuda_should_use_mmvq(w0->type, cc40, input->ne[1]) &&
                !ggml_cuda_mmb_supported_mm(w0, input, node) && !ggml_cuda_mmb_supported_mm(w1, input, b) &&
                ggml_cuda_should_use_mmq(w0->type, cc40, input->ne[1], 0)) {
                ggml_cuda_mul_mat_q_pair(*cuda_ctx, w0, w1, input, node, b);
                return 1;
            }""", DISPATCH)
    backend = once(backend, original, body)
    include = '#include "ggml-cuda/mmvq.cuh"'
    backend = once(backend, include, include + DECL)
    for token in ("static __global__ void quantize_q8_1_q4_K_i8(", "static __global__ void mul_mat_vec_q4_K_i8(",
                  "static int strix_mmvq_i8_q4k_min_cols()", "template<> struct q4r_lowbit_fragment<GGML_TYPE_Q4_K>"):
        if mmvq.count(token) != 1:
            raise ValueError(f"Muse42 MMVQ dependency drift {token}")
    anchor = "static int q4r_lowbit_kind(ggml_type type) {"
    mmvq = once(mmvq, anchor, '#include "muse42.cuh"\n\n' + anchor)
    header = Path(__file__).with_name(HEADER.name).read_text(encoding="utf-8")
    # Keep the original rounding, layout and FP16 scale conversion. Only the
    # private Muse variant appends two signed sums per lane and input column.
    first = mmvq.index('static __global__ void quantize_q8_1_q4_K_i8(')
    q = mmvq[first:mmvq.index('\n}',first)+2]
    q = once(q, 'quantize_q8_1_q4_K_i8(', 'muse42_quant_sums(')
    q = once(q, '    if (iq > 0) {', '''    // Groups of four consecutive bytes plus their partners 16 bytes away.
    int sum = (int)q;
    sum += __shfl_xor_sync(0xffffffff, sum, 1, 32);
    sum += __shfl_xor_sync(0xffffffff, sum, 2, 32);
    sum += __shfl_xor_sync(0xffffffff, sum, 16, 32);
    if (iq < 16 && (iq & 3) == 0) {
        auto * sums = (muse42_sums *)(vy + (int64_t)(ne00 / QK_K)*nq*288);
        sums[(kb*16+pos)*nq+c].part[qb%2] = (int16_t)sum;
    }
    if (iq > 0) {''')
    header = once(header, '// PRIVATE_QUANTIZER', q)
    outputs = {BACKEND: backend, MMVQ: mmvq, HEADER: header}
    for path, data in outputs.items():
        (root / path).write_bytes(data.encode("utf-8"))
    return [path.as_posix() for path in outputs]
