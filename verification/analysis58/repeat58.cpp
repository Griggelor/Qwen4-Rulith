#include "repeat58.h"

#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

using repeat58::detector;
using repeat58::event;

static std::vector<std::int32_t> paragraph(std::size_t n) {
    std::vector<std::int32_t> out;
    std::uint32_t x = 7;
    for (std::size_t i = 0; i < n; ++i) {
        x = x * 1664525u + 1013904223u;
        out.push_back(static_cast<std::int32_t>(x & 0x7fffffff));
    }
    return out;
}

static event feed(detector & d, const std::vector<std::int32_t> & p, bool thinking,
                  int & warns, int & pauses, int & stops) {
    event last;
    for (auto t : p) {
        last = d.observe(t, thinking);
        warns += last.warn;
        pauses += last.pause_lookup;
        stops += last.stop;
    }
    return last;
}

static void periodic(std::size_t n) {
    detector d;
    auto p = paragraph(n);
    int warns = 0, pauses = 0, stops = 0;
    for (int copy = 0; copy < 2; ++copy) feed(d, p, true, warns, pauses, stops);
    assert(warns == 0 && pauses == 0 && stops == 0);
    feed(d, p, true, warns, pauses, stops);
    // Index collisions can delay a seed; they cannot change its exact check.
    feed(d, p, true, warns, pauses, stops);
    assert(warns == 1 && pauses == 1 && stops == 0);
    feed(d, p, true, warns, pauses, stops);
    feed(d, p, true, warns, pauses, stops);
    assert(warns == 1 && pauses == 1 && stops == 1);
    feed(d, p, true, warns, pauses, stops);
    assert(warns == 1 && pauses == 1 && stops == 1);
    d.reset();
    warns = pauses = stops = 0;
    feed(d, p, true, warns, pauses, stops);
    assert(warns == 0 && pauses == 0 && stops == 0);
}

int main() {
    periodic(128);
    periodic(977);
    periodic(4096);
    detector d;
    auto p = paragraph(293);
    int w = 0, a = 0, s = 0;
    // Reproduced quotes and other visible text can be repeated without a stop.
    for (int i = 0; i < 9; ++i) feed(d, p, false, w, a, s);
    assert(w == 1 && a == 1 && s == 0);
    // Thinking must persist for two entire periods after warning.
    feed(d, p, true, w, a, s);
    feed(d, p, false, w, a, s);
    feed(d, p, true, w, a, s);
    assert(s == 0);
    feed(d, p, true, w, a, s);
    assert(s == 1);

    // Representative quotes, code, tables, and tool output copied twice.
    const std::vector<std::string> legitimate = {
        "> A quoted passage retains its original words and punctuation. "
        "The second copy is requested for comparison and should remain intact. "
        "Additional context makes this a longer block of ordinary quoted text.",
        "```cpp\nint total = 0;\nfor (int value : values) {\n    total += value;\n}\n"
        "return total;\n```\nThis example is intentionally reproduced in full. "
        "A second listing follows as part of the explanation for the reader.",
        "| Component | Status | Notes |\n| --- | --- | --- |\n"
        "| parser | pass | complete |\n| runtime | pass | complete |\n"
        "| storage | pending | review |\nA table copied for a later comparison.",
        "Tool output: build finished successfully. All tests passed. "
        "The command returned exit code zero; the following section reproduces "
        "the full output exactly so that the reader can compare both runs."
    };
    for (const auto & text : legitimate) {
        d.reset(); w = a = s = 0;
        std::vector<std::int32_t> block(text.begin(), text.end());
        feed(d, block, false, w, a, s);
        feed(d, block, false, w, a, s);
        assert(w == 0 && a == 0 && s == 0);
    }

    // Similar but edited passages, code/table rows and short repeated items.
    d.reset(); w = a = s = 0;
    for (int i = 0; i < 16; ++i) {
        auto edited = p;
        edited[100] = i;
        feed(d, edited, true, w, a, s);
    }
    assert(w == 0 && a == 0 && s == 0);
    d.reset(); w = a = s = 0;
    auto row = paragraph(23);
    for (int i = 0; i < 100; ++i) feed(d, row, true, w, a, s);
    assert(w == 0 && a == 0 && s == 0);

    // Distinct long output rotates the ring and index many times.
    d.reset(); w = a = s = 0;
    feed(d, paragraph(1000000), true, w, a, s);
    assert(w == 0 && a == 0 && s == 0);
    feed(d, p, true, w, a, s);
    feed(d, p, true, w, a, s);
    feed(d, p, true, w, a, s);
    feed(d, p, true, w, a, s);
    assert(w == 1 && a == 1 && s == 0);
    std::cout << "repeat58 PASS\n";
}
