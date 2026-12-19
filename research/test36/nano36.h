#pragma once

namespace q4r_nano36 {
// This extension is solely for the proven short-controller max-4 case.
inline bool eligible(bool nano, bool short_controller, int requested, int initialized) {
    return nano && short_controller && requested == 4 && initialized == 4;
}
inline bool bounded(bool eligible, bool single, bool replay, int width) {
    return eligible && single && !replay && width >= 1 && width <= 3;
}
}
