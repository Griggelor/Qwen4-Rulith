// Research-only host dispatch key; inserted verbatim into the actual MMVQ TU.
// Negative means retain original planner. No dependence on tensor contents.
static constexpr int Q4R_DIRECT_SCAN_KEYS = 115 * 2 * 7 * 3 * 3;
static inline int q4r_direct_scan_geometry(bool flash, long long k, long long m,
        long long experts, long long picks, long long channels, long long tokens,
        int capacity, bool fused, bool shared) {
    if (tokens < 2 || tokens > 8 || (shared && !fused)) return -1;
    const int narrow = tokens == 2 ? 2 : tokens <= 4 ? 4 : 8;
    if (capacity != narrow && capacity != 8) return -1;
    int geometry = -1;
    if (flash) {
        if (experts != 512 || picks != 10 || fused || shared || capacity != narrow) return -1;
        if (k == 2560 && m == 640) geometry = 113;
        else if (k == 640 && m == 2560) geometry = 114;
    } else {
        if (experts != 256 || picks != 8 || (fused && channels != 1)) return -1;
        if (k == 2048 && m >= 256 && m <= 2048 && m % 32 == 0)
            geometry = int((m - 256) / 32);
        else if (m == 2048 && k >= 256 && k < 2048 && k % 32 == 0)
            geometry = 57 + int((k - 256) / 32);
    }
    if (geometry < 0 || (channels != 1 && channels != picks)) return -1;
    const int channel = channels == 1 ? 0 : 1;
    const int cap = capacity == 2 ? 0 : capacity == 4 ? 1 : 2;
    const int mode = shared ? 2 : fused ? 1 : 0;
    return ((((geometry * 2 + channel) * 7 + int(tokens - 2)) * 3 + cap) * 3 + mode);
}
