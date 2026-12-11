"""Exercise the actual post-restore predicates and block bound without a GPU."""
import json
import subprocess
import tempfile
from pathlib import Path


root = Path(__file__).resolve().parents[1]
spec = json.loads((root / "instrumentation/qsa_restore_layout.json").read_bytes())
injected = next(e["after"] for e in spec["edits"] if e["before"].startswith("void llama_memory_hybrid_idx::state_read("))
helpers = injected.split("void llama_memory_hybrid_idx::state_read(", 1)[0]
harness = r"""
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <set>
#include <utility>
#include <vector>

using llama_seq_id = int32_t;
using llama_pos = int32_t;

struct llama_kv_cells {
    struct Ext { llama_pos x; llama_pos y; };
    std::set<std::pair<llama_pos, uint32_t>> cells;
    std::vector<Ext> ext;

    const auto & seq_pos_cells(llama_seq_id seq_id) const {
        assert(seq_id == 0);
        return cells;
    }

    const Ext & ext_get(uint32_t cell) const { return ext.at(cell); }

    void add(llama_pos pos, llama_pos x, llama_pos y) {
        cells.emplace(pos, (uint32_t) ext.size());
        ext.push_back({x, y});
    }
};
""" + helpers + r"""
int main() {
    llama_kv_cells text;
    assert(!hybrid_idx_restored_needs_ranking(text, 0, true));
    // State restore may place otherwise contiguous text cells in a different
    // order in the physical cache. The position index restores the ordering.
    for (llama_pos pos = 7; pos >= 0; --pos) {
        text.add(pos, pos, pos);
    }
    assert(!hybrid_idx_restored_needs_ranking(text, 0, true));
    assert(!hybrid_idx_restored_needs_ranking(text, 0, false));
    assert(hybrid_idx_active_cell_bound(8, 0, 7) == 8);

    llama_kv_cells image;
    for (llama_pos pos = 0; pos < 130; ++pos) {
        for (llama_pos x = 0; x < 4; ++x) {
            image.add(pos, pos + x, pos);
        }
    }
    assert(hybrid_idx_restored_needs_ranking(image, 0, true));
    const auto bound = hybrid_idx_active_cell_bound((uint32_t) image.cells.size(), 0, 129);
    const int64_t old_blocks = ((130 + 3) / 4 + 63) / 64 * 64;
    const int64_t new_blocks = ((bound + 3) / 4 + 63) / 64 * 64;
    assert(old_blocks < int64_t(image.cells.size() / 4));
    assert(new_blocks >= int64_t(image.cells.size() / 4));

    llama_kv_cells extended_pos;
    extended_pos.add(0, 0, 1);
    assert(hybrid_idx_restored_needs_ranking(extended_pos, 0, true));
    assert(!hybrid_idx_restored_needs_ranking(extended_pos, 0, false));

    llama_kv_cells repeated_scalar;
    repeated_scalar.add(0, 0, 0);
    repeated_scalar.add(0, 0, 0);
    assert(hybrid_idx_restored_needs_ranking(repeated_scalar, 0, false));

    llama_kv_cells gap;
    gap.add(0, 0, 0);
    gap.add(8, 8, 8);
    assert(hybrid_idx_restored_needs_ranking(gap, 0, false));
    assert(hybrid_idx_active_cell_bound(2, 0, 8) == 9);
}
"""

with tempfile.TemporaryDirectory() as work:
    src = Path(work) / "fixture.cpp"
    exe = Path(work) / "fixture"
    src.write_text(harness, encoding="utf-8")
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(src), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)

print("Q4R QSA restore layout and physical block bound host fixtures PASS")
