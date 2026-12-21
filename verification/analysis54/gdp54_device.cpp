// Link against the patched HIP backend and ggml-base. Run in a fresh
// process with Q4R_NANO54_GDP=1 and Q4R_NANO54_GDP_PREFILL=1.
#include "ggml-cuda.h"
#include "ggml-alloc.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

static bool check(ggml_backend_t backend, int rows) {
    auto * c = ggml_init({2u << 20, nullptr, true});
    auto * g = ggml_new_graph_custom(c, 32, false);
    auto * x = ggml_new_tensor_2d(c, GGML_TYPE_F32, 1536, rows);
    auto * z = ggml_dup_tensor(c, x);
    auto * w = ggml_new_tensor_1d(c, GGML_TYPE_F32, 64);
    ggml_tensor * v[2], * out[2];
    for (int k = 0; k < 2; ++k) {
        auto * gate = ggml_silu(c, z);
        if (k) ggml_set_name(gate, "q4r_nano_gdp54_gate");
        v[k] = ggml_mul(c, x, gate);
        auto * norm = ggml_rms_norm(c, ggml_reshape_3d(c, v[k], 64, 24, rows), 1e-6f);
        out[k] = ggml_mul(c, ggml_reshape_2d(c, norm, 1536, rows), w);
        ggml_set_output(out[k]);
        ggml_build_forward_expand(g, out[k]);
    }
    // Allocate all tensors separately so the skipped intermediate is observable.
    auto * buffer = ggml_backend_alloc_ctx_tensors(c, backend);
    if (!buffer) { ggml_free(c); return false; }
    const size_t count = 1536u * rows, bytes = count * sizeof(float);
    std::vector<float> a(count), b(count), poison(count, std::numeric_limits<float>::quiet_NaN());
    for (size_t j = 0; j < count; ++j) {
        a[j] = (int(j * 101 % 331) - 165) / 37.0f;
        b[j] = (int(j * 97 % 193) - 96) / 5.0f;
    }
    ggml_backend_tensor_set(x, a.data(), 0, bytes);
    ggml_backend_tensor_set(z, b.data(), 0, bytes);
    ggml_backend_tensor_set(w, a.data(), 0, 64 * sizeof(float));
    for (auto * t : {v[0], v[1], out[0], out[1]}) ggml_backend_tensor_set(t, poison.data(), 0, bytes);
    bool ok = ggml_backend_graph_compute(backend, g) == GGML_STATUS_SUCCESS;
    ggml_backend_synchronize(backend);
    if (ok) {
        ggml_backend_tensor_get(v[0], a.data(), 0, bytes);
        ggml_backend_tensor_get(v[1], b.data(), 0, bytes);
        ok = std::memcmp(b.data(), poison.data(), bytes) == 0;
        for (float val : a) ok &= std::isfinite(val);
        ggml_backend_tensor_get(out[0], a.data(), 0, bytes);
        ggml_backend_tensor_get(out[1], b.data(), 0, bytes);
        ok &= std::memcmp(a.data(), b.data(), bytes) == 0;
        for (float val : a) ok &= std::isfinite(val);
    }
    ggml_backend_buffer_free(buffer);
    ggml_free(c);
    return ok;
}

int main() {
    auto * backend = ggml_backend_cuda_init(0);
    if (!backend) return 2;
    bool ok = true;
    for (int rows : {1, 2, 3, 4, 5, 64, 7359}) {
        const bool passed = check(backend, rows);
        printf("GDP54 device rows=%d dispatch and bit parity %s\n", rows, passed ? "PASS" : "FAIL");
        ok &= passed;
    }
    ggml_backend_free(backend);
    return ok ? 0 : 1;
}
