#pragma once

// Nano N5: immutable process-wide controls, shared by planner and launcher.
// A matched control selects the same J but launches the rectangular kernel.
#include <cstdlib>
#include <cstring>

static int q4r_n5_mode40() {
    static const int mode = [] {
        const char * direction = std::getenv("Q4R_N5_MXFP4");
        const char * layout = std::getenv("Q4R_N5_LAYOUT");
        const char * scan = std::getenv("Q4R_MOE_DESCRIPTOR_SCAN");
        if (!direction || !layout || !direction[0] || direction[1] ||
            (direction[0] != '1' && direction[0] != '2') ||
            std::getenv("FORK_COMPACT_J") || (scan && std::strcmp(scan, "0"))) return 0;
        const int shape = direction[0] - '0';
        if (!std::strcmp(layout, "compact")) return shape;
        if (!std::strcmp(layout, "rect")) return -shape;
        return 0;
    }();
    return mode;
}

static bool q4r_n5_shape40(ggml_type type, bool fallback, int cc, bool routed, bool q8,
        int64_t nx, int64_t ny, int64_t sx, int64_t sy,
        int64_t n, int64_t dst, int64_t k, int64_t m) {
    if (type != GGML_TYPE_MXFP4 || fallback || !GGML_CUDA_CC_IS_RDNA3_5(cc) || !routed || !q8 ||
        nx != 512 || ny != 512 || sx != 1 || sy != 1 ||
        (n != 512 && n != 1024 && n != 2048) || dst != 10*n) return false;
    const int mode = q4r_n5_mode40();
    return ((mode == 1 || mode == -1) && k == 768 && m == 4096) ||
           ((mode == 2 || mode == -2) && k == 4096 && m == 768);
}

static bool q4r_n5_trace40() {
    static const bool enabled = [] { const char * e = std::getenv("Q4R_N5_TRACE");
        return e && e[0] == '1' && e[1] == '\0'; }();
    return enabled;
}
