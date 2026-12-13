#pragma once
#include <cmath>
#include <cstddef>
// No extra logits retrieval. Invalid or unavailable confidence keeps fixed2.
template<class Candidate>
static bool q4r_mtp2_low_margin(const Candidate * data, std::size_t count) {
    if (!data || count < 2 || !std::isfinite(data[0].logit)) return false;
    float best_other = data[1].logit;
    if (!std::isfinite(best_other)) return false;
    for (std::size_t j = 2; j < count; ++j) {
        if (!std::isfinite(data[j].logit)) return false;
        if (data[j].logit > best_other) best_other = data[j].logit;
    }
    const float margin = data[0].logit - best_other;
    return std::isfinite(margin) && margin >= 0.0f && margin < 1.0f;
}
