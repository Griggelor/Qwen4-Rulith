// Test40: exact FP32 Nano GDP recurrence, 128 rows and 64 active value columns.
// A warp owns a column. Upper columns are skipped only while every operation
// is provably +0; otherwise that warp executes the full square recurrence.
#if defined(GGML_USE_HIP)
__global__ void q4r_gdp40(const float * q, const float * k, const float * v,
                           const float * g, const float * beta, const float * sin,
                           float * out, float * sout, int64_t H, int64_t T,
                           int64_t sq1, int64_t sq2, int64_t sv1, int64_t sv2,
                           int64_t sb1, int64_t sb2, float scale, const int32_t * state_rows, int trace) {
    if (trace && blockIdx.x == 0 && blockIdx.y == 0 && threadIdx.x == 0 && threadIdx.y == 0)
        printf("Q4R_GDP40 executed=1 tokens=%lld heads=%lld\n", (long long) T, (long long) H);
    const int h = blockIdx.x, col = blockIdx.y * 4 + threadIdx.y, lane = threadIdx.x;
    float s[4];
    const int64_t row = state_rows ? (int64_t) state_rows[0] : 0;
    const float * si = sin + (row * H * 128 + h * 128 + col) * 128;
    float * so = sout + (h * 128 + col) * 128;
    bool zero = col >= 64;
#pragma unroll
    for (int i = 0; i < 4; ++i) {
        s[i] = si[i * 32 + lane];
        zero = zero && __float_as_uint(s[i]) == 0;
    }
    zero = warp_reduce_sum<32>(zero ? 0.0f : 1.0f) == 0.0f;
    for (int64_t base = 0; base < T; base += 3) {
#pragma unroll
        for (int step = 0; step < 3; ++step) {
            const int64_t t = base + step;
            const float * qt = q + t * sq2 + h * sq1;
            const float * kt = k + t * sq2 + h * sq1;
            const float vv = v[t * sv2 + h * sv1 + col];
            const float b = beta[t * sb2 + h * sb1];
            const float gv = expf(g[t * sb2 + h * sb1]);
            float kr[4], qr[4];
            bool safe = zero && __float_as_uint(vv) == 0 && (__float_as_uint(b) & 0x80000000u) == 0 &&
                        (__float_as_uint(b) & 0x7f800000u) != 0x7f800000u &&
                        (__float_as_uint(gv) & 0x7f800000u) != 0x7f800000u;
#pragma unroll
            for (int i = 0; i < 4; ++i) {
                kr[i] = kt[i * 32 + lane]; qr[i] = qt[i * 32 + lane];
                safe = safe && (__float_as_uint(kr[i]) & 0x7f800000u) != 0x7f800000u &&
                       (__float_as_uint(qr[i]) & 0x7f800000u) != 0x7f800000u;
            }
            // Every lane reaches the same decision. Any exceptional value or
            // nonzero padding permanently switches this column to full math.
            if (zero) zero = warp_reduce_sum<32>(safe ? 0.0f : 1.0f) == 0.0f;
            if (!zero) {
                float kv = 0.0f;
#pragma unroll
                for (int i = 0; i < 4; ++i) kv += s[i] * kr[i];
                kv = warp_reduce_sum<32>(kv);
                const float delta = (vv - gv * kv) * b;
                float a = 0.0f;
#pragma unroll
                for (int i = 0; i < 4; ++i) {
                    s[i] = fmaf(gv, s[i], kr[i] * delta);
                    a += s[i] * qr[i];
                }
                a = warp_reduce_sum<32>(a);
                if (lane == 0) out[(t * H + h) * 128 + col] = a * scale;
            } else if (lane == 0) {
                out[(t * H + h) * 128 + col] = 0.0f;
            }
        }
    }
#pragma unroll
    for (int i = 0; i < 4; ++i) so[i * 32 + lane] = s[i];
}
#endif
