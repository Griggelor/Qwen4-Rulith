#include "muse35.h"
#include <cassert>
#include <limits>

int main() {
    assert(q4r_muse35_block_fits(15, 16, 16, 16));
    assert(!q4r_muse35_block_fits(15, 16, 15, 16));
    assert(!q4r_muse35_block_fits(15, 15, 16, 16));
    assert(!q4r_muse35_block_fits(15, 16, 16, 15));
    assert(!q4r_muse35_block_fits(0, 16, 16, 16));
    assert(!q4r_muse35_block_fits(16, 32, 32, 32));
    float row[] = {1, 2, 0.1f, 0.2f, 0.3f, 0.4f};
    assert(q4r_muse35_selector_row_valid(row, 2, 0, 4));
    assert(q4r_muse35_selector_row_valid(row, 2, 1, 4));
    assert(!q4r_muse35_selector_row_valid(row, 2, 2, 4));
    row[1] = 4;
    assert(!q4r_muse35_selector_row_valid(row, 2, 0, 4));
    row[1] = 1.5f;
    assert(!q4r_muse35_selector_row_valid(row, 2, 0, 4));
    row[1] = 2;
    row[3] = std::numeric_limits<float>::quiet_NaN();
    assert(!q4r_muse35_selector_row_valid(row, 2, 0, 4));
    assert(q4r_muse35_selector_row_valid(row, 2, 1, 4));
}
