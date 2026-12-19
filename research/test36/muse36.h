#pragma once
#include "llama.h"

// Internal to the pinned core/common pair. The caller retains the gathered
// rows and may not alter them until llama_process returns.
LLAMA_API bool llama_muse36_features(struct llama_batch_ext * batch, float * rows,
        size_t count, size_t width, llama_pos start);
