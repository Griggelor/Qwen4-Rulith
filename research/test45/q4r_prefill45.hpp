#pragma once

#include <cstddef>
#include <memory>
#include <utility>

// Storage is used only when every element is written by the feature gather.
// Keep the largest allocation across shorter trailing chunks and future calls.
class q4r_prefill45_buffer {
    std::unique_ptr<float[]> data_;
    std::size_t capacity_ = 0;
public:
    float * acquire(std::size_t count) {
        if (count > capacity_) {
            std::unique_ptr<float[]> next(new float[count]); // default initialization: no zero fill
            data_ = std::move(next);
            capacity_ = count;
        }
        return data_.get();
    }
};
