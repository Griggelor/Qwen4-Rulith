// Run against the actual tagged CPU operator; see mask44.md.
#include "ggml.h"
#include "ggml-cpu/ggml-cpu-impl.h"
#include "ggml-cpu/ops.h"
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>

int main() {
    // Cache order differs from position order; -1 models empty or foreign cells.
    std::vector<int32_t> pos = { 7, -1, 0, 3, 10, -1, 5, 0, 3, 6, 10 };
    constexpr int nk = 7, nq = 4;
    std::vector<ggml_fp16_t> out(nk*nq, 0xffff);
    ggml_tensor input = {}, dst = {};
    input.type = GGML_TYPE_I32; input.data = pos.data();
    dst.type = GGML_TYPE_F16; dst.data = out.data(); dst.ne[0] = nk; dst.ne[1] = nq;
    dst.ne[2] = dst.ne[3] = 1; dst.src[0] = &input;
    ((int32_t *) dst.op_params)[0] = 0x4d3434;
    for (int thread = 0; thread < 3; ++thread) {
        ggml_compute_params params = {}; params.ith = thread; params.nth = 3;
        ggml_compute_forward_top_k_mask(&params, &dst);
    }
    for (int q = 0; q < nq; ++q) for (int k = 0; k < nk; ++k) {
        const bool keep = pos[k] != -1 && pos[k] <= pos[nk+q];
        assert(out[q*nk+k] == (keep ? 0x0000 : 0xfc00));
    }
    std::puts("PASS: CPU mask44 F16 bits, holes, order, causal bounds, 3 workers");
}
