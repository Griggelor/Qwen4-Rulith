#pragma once
#include "ggml.h"
#include "ggml-backend.h"
#include <cstdint>

// Diagnostic wall intervals only. This changes scheduling and fusion, so a
// run using the optional callback is excluded from throughput comparisons.
namespace q4r_phase35 {
enum Kind { other, gdp, moe, mm, index, attn, kinds };
inline Kind classify(ggml_op op) {
    switch (op) {
        case GGML_OP_GATED_DELTA_NET: return gdp;
        case GGML_OP_MUL_MAT_ID: return moe;
        case GGML_OP_MUL_MAT: return mm;
        case GGML_OP_TOP_K:
        case GGML_OP_TOP_K_MASK:
        case GGML_OP_LIGHTNING_INDEXER: return index;
        case GGML_OP_FLASH_ATTN_EXT: return attn;
        default: return other;
    }
}
struct Sample {
    int64_t us[kinds]{};
    int64_t previous = 0;
    int boundaries = 0;
    // Each segment includes all intervening cheap operations up to its
    // terminating marker. Never present these as isolated device kernel times.
    void finish(Kind k) {
        const auto now = ggml_time_us();
        if (now >= previous) us[k] += now - previous;
        previous = now;
        ++boundaries;
    }
    static bool observe(ggml_tensor * t, bool ask, void * context) {
        auto & self = *static_cast<Sample *>(context);
        const auto k = classify(t->op);
        if (ask) return k != other;
        self.finish(k);
        return true;
    }
};
struct Scope {
    ggml_backend_sched_t sched;
    Sample & sample;
    Scope(ggml_backend_sched_t active, Sample & s) : sched(active), sample(s) {
        if (!sched) return;
        ggml_backend_sched_synchronize(sched);
        ggml_backend_sched_set_eval_callback(sched, Sample::observe, &sample);
        sample.previous = ggml_time_us();
    }
    ~Scope() {
        if (!sched) return;
        ggml_backend_sched_set_eval_callback(sched, nullptr, nullptr);
        sample.finish(other);
    }
};
} // namespace q4r_phase35
