#include "ort52.h"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>

int main(int argc, char** argv) {
    const float w[] = {1, 2, 3, 4, 5, 6};
    const auto model = q4r52::ort52_detail::model(w, 3, 2, 2);
    // Golden wire encoding: IR 8, opset 13, X[2,3], W[3,2], Y[2,2].
    const std::string expected =
        "0808120571347235323a690a110a01580a015712015922064d61744d756c"
        "120571347235322a230803080210014201574a180000803f0000804000000040"
        "0000a040000040400000c0405a130a0158120e0a0c080112080a0208020a020803"
        "62130a0159120e0a0c080112080a0208020a0208024202100d";
    static constexpr char hex[] = "0123456789abcdef";
    std::string actual;
    for (auto b : model) { actual += hex[b >> 4]; actual += hex[b & 15]; }
    if (actual != expected) { std::fprintf(stderr, "serialization mismatch\n"); return 1; }
    if (q4r52::ort52_detail::dimensions(0, 2, 2) || q4r52::ort52_detail::dimensions(0x7fffffff, 0x7fffffff, 2) || !q4r52::ort52_detail::dimensions(3, 2, 2)) return 2;
    float out[] = {91, 92, 93, 94}; const float x[] = {1, 0, -1, 2, 1, 0};
    if (q4r52::ort_mm(x, w, out, -1, 2, 2) || out[0] != 91 || q4r52::ort_mm(nullptr, w, out, 3, 2, 2)) return 3;
    if (argc > 1 && std::strcmp(argv[1], "--npu") == 0) {
        if (!q4r52::ort_ready() || !q4r52::ort_mm(x, w, out, 3, 2, 2)) { std::fprintf(stderr, "NPU execution unavailable\n"); return 4; }
        const float ref[] = {-2, -2, 4, 13};
        for (int i = 0; i < 4; ++i) if (!std::isfinite(out[i]) || std::fabs(out[i] - ref[i]) > 0.1f) { std::fprintf(stderr, "result mismatch at %d: %g\n", i, out[i]); return 5; }
        std::puts("NPU result verified (within tolerance)");
    } else std::puts("serialization and failure checks passed; NPU test not requested");
}
