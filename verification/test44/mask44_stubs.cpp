#include "ggml.h"
#include <cstdlib>
extern "C" size_t ggml_type_size(enum ggml_type t) { return t == GGML_TYPE_F16 ? 2 : 4; }
extern "C" int64_t ggml_nrows(const struct ggml_tensor * t) { return t->ne[1]*t->ne[2]*t->ne[3]; }
extern "C" void ggml_abort(const char *, int, const char *, ...) { std::abort(); }
