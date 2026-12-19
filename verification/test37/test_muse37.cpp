#include "muse37.h"
#include <cassert>
#include <cmath>
#include <cstddef>
#include <limits>
#include <vector>

int main() {
    assert(q4r_muse37_width_valid(6656, 16));
    assert(q4r_muse37_width_valid(64, 4));
    assert(!q4r_muse37_width_valid(20, 4));
    assert(!q4r_muse37_width_valid(19, 4));
    assert(!q4r_muse37_width_valid(6656, 0));
    assert(!q4r_muse37_width_valid(6656, -1));
    assert(!q4r_muse37_width_valid(6656, std::numeric_limits<int64_t>::max()));
    for (size_t rows : {size_t(1), size_t(2), size_t(3), size_t(4), size_t(8), size_t(15), size_t(16)}) {
        for (auto shape : {std::pair<size_t,size_t>{20,64}, {272,6656}}) {
            size_t width=shape.first, padded=shape.second;
            std::vector<float> memory(rows*padded+2, -13.f);
            float * data=memory.data()+1;
            for (size_t r=0; r<rows; ++r)
                for (size_t i=0; i<width; ++i) data[r*width+i]=float(r*width+i+1);
            q4r_muse37_expand(data,rows,width,padded);
            for (size_t r=0; r<rows; ++r) {
                for (size_t i=0; i<width; ++i) assert(data[r*padded+i]==float(r*width+i+1));
                for (size_t i=width; i<padded; ++i) assert(data[r*padded+i]==0.f);
            }
            assert(memory.front()==-13.f && memory.back()==-13.f);
        }
    }
}
