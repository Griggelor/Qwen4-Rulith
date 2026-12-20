#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#if defined(_WIN32)
#include <psapi.h>
#endif

namespace q4r_host43 {
constexpr uint64_t mib = 1024ull * 1024;

inline int cache_mib(int requested, bool explicit_ram, bool enabled) {
    return enabled && !explicit_ram && requested > 2048 ? 2048 : requested;
}

// The original eviction policy protects the first checkpoint and edit anchors.
// Estimate a soft count from the largest resident state. Restored slots can
// remain above this amount until the next ordinary insertion.
inline int budget(uint64_t bytes, bool enabled, const char * override_count) {
    if (override_count) return std::atoi(override_count);
    if (!enabled || !bytes) return 24;
    return int(std::max<uint64_t>(4, std::min<uint64_t>(24, (768*mib)/bytes)));
}

struct sample {
    uint64_t available = 0, working = 0, committed = 0, faults = 0, read = 0, written = 0;
    unsigned valid = 0;
};

inline sample capture() {
    sample s;
#ifdef _WIN32
    MEMORYSTATUSEX ms{};
    ms.dwLength = sizeof(ms);
    if (GlobalMemoryStatusEx(&ms)) {
        s.available = ms.ullAvailPhys;
        s.valid |= 1;
    }
    const HANDLE proc = GetCurrentProcess();
    using query_fn = BOOL (WINAPI *)(HANDLE, PPROCESS_MEMORY_COUNTERS, DWORD);
    static const auto query = reinterpret_cast<query_fn>(
        GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "K32GetProcessMemoryInfo"));
    PROCESS_MEMORY_COUNTERS_EX pm{};
    pm.cb = sizeof(pm);
    if (query && query(proc, reinterpret_cast<PPROCESS_MEMORY_COUNTERS>(&pm), sizeof(pm))) {
        s.working = pm.WorkingSetSize;
        s.committed = pm.PrivateUsage;
        s.faults = pm.PageFaultCount;
        s.valid |= 2;
    }
    IO_COUNTERS io{};
    if (GetProcessIoCounters(proc, &io)) {
        s.read = io.ReadTransferCount;
        s.written = io.WriteTransferCount;
        s.valid |= 4;
    }
#endif
    return s;
}

inline void emit(const char * phase, uint64_t ckpt_bytes, int count) {
    const auto s = capture();
    std::fprintf(stderr, "Q4R_HOST43 schema=1 phase=%s valid=%u available=%llu working=%llu private=%llu faults=%llu read=%llu written=%llu ckpt_bytes=%llu ckpts=%d\n",
        phase, s.valid, (unsigned long long)s.available, (unsigned long long)s.working,
        (unsigned long long)s.committed, (unsigned long long)s.faults,
        (unsigned long long)s.read, (unsigned long long)s.written,
        (unsigned long long)ckpt_bytes, count);
}
} // namespace q4r_host43
